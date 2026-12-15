import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from adapters.mcp_accounts import MCPAccounts
from app import create_store
from models.intent import demo_interpret
from conversation.proactive import assess_opening
from conversation.store import TurnConflict
from models.intent import ModelFailure


class Accounts:
    customer = "sintetico_control"

    def __init__(self, scores=(0.9, 0.7), blocked=("a",)):
        self.scores = scores
        self.blocked = blocked

    def overview(self, customer):
        return {"consulta": "contexto-control", "periodo": "2024-01", "version_modelo": "control",
                "obligaciones": [
                    {"obligacion_id": ref, "numero": ref, "score": score}
                    for ref, score in zip(("a", "b"), self.scores, strict=True)
                ]}

    def eligibility(self, customer, reference):
        return {"estado": "restringida" if reference in self.blocked else "sin_verificar",
                "evidencia": f"control:{reference}"}

    def list_accounts(self, customer):
        return {"a": None, "b": None}


class ProactiveTests(unittest.TestCase):
    def test_mcp_accepts_the_compose_endpoint_and_rejects_other_hosts(self):
        url = "http://collections-mcp:8011/mcp"
        self.assertEqual(MCPAccounts(url, "2024-01-15").url, url)
        with self.assertRaises(ValueError):
            MCPAccounts("http://otro-servicio:8011/mcp", "2024-01-15")

    def test_rate_limit_preserves_sondeo_without_confirming_or_closing(self):
        def rate_limited(*args, **kwargs):
            raise ModelFailure("limite_de_uso", {"estado_http": 429})

        with tempfile.TemporaryDirectory() as folder:
            store = create_store(Path(folder) / "demo.sqlite", rate_limited, accounts=Accounts())
            session = store.open_proactive("interes", 0.7)["conversacion"]
            interested = store.turn(session, "interes", "Si quiero saber más")
            self.assertEqual(interested["estado"], "modelo_no_disponible")
            self.assertNotIn("comprobante", interested)
            accepted = store.turn(session, "autorizacion", "Sí autorizo")
            self.assertEqual(accepted["estado"], "modelo_no_disponible")
            self.assertNotIn("comprobante", accepted)
            with store.connect() as db:
                self.assertEqual(db.execute("SELECT active FROM openings").fetchone()[0], 1)
            reactive = store.start()
            answered = store.turn(reactive, "consulta", "¿Cuánto debo?")
            self.assertEqual(answered["estado"], "espera_obligacion")
            self.assertEqual(answered["modelo"]["estado_http"], 429)
            self.assertTrue(answered["modelo"]["respaldo_local"])

    def test_no_confirmation_when_simulated_handoff_has_no_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            store = create_store(Path(folder) / "demo.sqlite", demo_interpret, accounts=Accounts())
            session = store.open_proactive("revision", 0.7)["conversacion"]
            with patch.object(store, "deliver_handoff", return_value=None):
                result = store.turn(session, "fallo", "Sí")
            self.assertEqual(result["estado"], "transferencia_indisponible")
            self.assertFalse(result["sesion_cerrada"])
            self.assertNotIn("comprobante", result)
            self.assertTrue(any(event["estado"] == "fallida" for event in store.events(session, "fallo")))
            retried = store.turn(session, "reintento", "Sí")
            self.assertIn("comprobante", retried)
            self.assertTrue(retried["sesion_cerrada"])

    def test_priority_ignores_restricted_and_includes_threshold(self):
        accounts = Accounts()
        result = assess_opening(accounts, accounts.customer, 0.7)
        self.assertEqual(result["seleccion"], "b")
        self.assertEqual([item["motivo"] for item in result["obligaciones"]], ["restriccion", "priorizada"])
        accounts.scores = (0.9, 0.69)
        self.assertEqual(assess_opening(accounts, accounts.customer, 0.7)["motivo"], "sin_candidatas")
        accounts.scores = (0.9, 0.71)
        self.assertEqual(assess_opening(accounts, accounts.customer, 0.7)["seleccion"], "b")
        accounts.scores = (None, 0.71)
        self.assertEqual(assess_opening(accounts, accounts.customer, 0.7)["seleccion"], "b")

    def test_tie_requests_review(self):
        accounts = Accounts((0.8, 0.8), ())
        self.assertEqual(assess_opening(accounts, accounts.customer, 0.7)["motivo"], "empate_sin_criterio")

    def test_unavailable_eligibility_has_its_own_abstention_reason(self):
        accounts = Accounts()
        with patch.object(accounts, "eligibility", return_value={"estado": "indisponible"}):
            result = assess_opening(accounts, accounts.customer, 0.7)
        self.assertEqual(result["motivo"], "elegibilidad_indisponible")
        self.assertEqual(result["respuesta"], "")

    def test_transfer_and_rejection_have_distinct_effects(self):
        with tempfile.TemporaryDirectory() as folder:
            store = create_store(Path(folder) / "demo.sqlite", demo_interpret, accounts=Accounts())
            first = store.open_proactive("interes", 0.7)
            self.assertEqual(store.open_proactive("interes", 0.7), first)
            accepted = store.turn(first["conversacion"], "respuesta", "Sí")
            self.assertEqual(accepted["estado"], "transferencia_recibida")
            self.assertTrue(accepted["sesion_cerrada"])
            self.assertEqual(store.events(first["conversacion"], "respuesta")[-1]["motivo"], "sesion_cerrada")
            reopened = create_store(store.path, demo_interpret, accounts=Accounts())
            with patch.object(reopened.flow, "invoke") as invoke:
                self.assertEqual(reopened.turn(first["conversacion"], "respuesta", "Sí"), accepted)
                with self.assertRaises(TurnConflict):
                    reopened.turn(first["conversacion"], "nuevo-mensaje", "¿Cuánto debo?")
                invoke.assert_not_called()
            second = store.open_proactive("rechazo", 0.7)
            self.assertEqual(store.turn(second["conversacion"], "respuesta", "No gracias")["estado"], "sondeo_rechazado")
            with self.assertRaises(TurnConflict):
                store.turn(second["conversacion"], "otro", "Sí")
            with store.connect() as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM handoffs").fetchone()[0], 1)
