import unittest
from pathlib import Path

from conversation.wording import compose_response
from evaluation.historical import CATALOG, turn
from evaluation.historical_run import check_message
from models.intent import ModelFailure


class HistoricalEvaluationTests(unittest.TestCase):
    def test_catalog_covers_the_original_variants(self):
        import json

        source = Path(__file__).resolve().parents[2] / "cases/v2.json"
        original = json.loads(source.read_text())["casos"]
        self.assertCountEqual([case["id"] for case in original], [case["id"] for case in CATALOG])

    def test_wording_keeps_values_local_and_resolves_selected_variant(self):
        response = {"estado": "saldo_informado",
                    "respuesta": "El saldo de capital registrado para la obligación 2 al 2023-12-31 "
                                 "es 918273. Es un dato histórico."}

        def model(template, choices):
            self.assertTrue(template.endswith("/saldo_informado"))
            for value in ("918273", "2023-12-31"):
                self.assertTrue(all(value not in choice for choice in choices))
            return choices[-1], {"modelo_informado": "control"}

        compose_response(response, model)
        self.assertEqual(response["redaccion"]["origen"], "llm")
        self.assertIn("consta", response["respuesta"])
        self.assertIn("918273", response["respuesta"])

    def test_wording_rejects_added_offer_and_records_fallback(self):
        response = {"estado": "elegibilidad_sin_verificar", "respuesta": "No pude verificar la elegibilidad."}
        compose_response(response, lambda *_: ("Te garantizo una oferta", {"modelo_informado": "control"}))
        self.assertEqual(response["respuesta"], "No pude verificar la elegibilidad.")
        self.assertEqual(response["redaccion"]["motivo"], "redaccion_fuera_de_plantilla")

        def failed(*_):
            raise ModelFailure("proveedor_redaccion_indisponible", {"estado_http": 429})

        compose_response(response, failed)
        self.assertEqual(response["redaccion"]["origen"], "respaldo_local")
        self.assertEqual(response["redaccion"]["modelo"]["estado_http"], 429)

    def test_evaluator_checks_observed_facts_without_the_renderer(self):
        expected = turn("La primera", "saldo_informado", position=1)
        profile = [{"referencia": "primera", "saldo": {"valor": 250, "corte": "2023-12-31"}}]
        message = "La obligación 1 tenía al 2023-12-31 un saldo de 250. Es histórico."
        result = {"respuesta": message, "saldo": {"obligacion": "primera"}}
        self.assertTrue(check_message(expected, result, profile))
        for changed in (message.replace("250", "251"), message.replace("2023", "2024"),
                        message + " Hay un descuento.", message + " Debes pagar 90."):
            self.assertFalse(check_message(expected, {**result, "respuesta": changed}, profile))
        self.assertFalse(check_message(expected, {**result, "saldo": {"obligacion": "otra"}}, profile))
