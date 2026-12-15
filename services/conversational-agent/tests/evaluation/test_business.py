import tempfile
import unittest
import subprocess
import sys
from pathlib import Path

from adapters.synthetic import SERVICE, SUPPORTED_CASES, evaluation_case
from app import create_store
from models.intent import demo_interpret
from evaluation.runner import evaluate
from models.intent import ModelFailure


class BusinessEvaluationTests(unittest.TestCase):
    def test_real_evaluation_cannot_pass_using_local_fallback(self):
        def unavailable(*args, **kwargs):
            raise ModelFailure("limite_de_uso", {"estado_http": 429})

        case = evaluation_case()
        with tempfile.TemporaryDirectory() as folder:
            simulated_fallback = create_store(Path(folder) / "fallback.sqlite", unavailable, case=case)
            with_fallback = evaluate(simulated_fallback, case, require_model=True)
            self.assertFalse(with_fallback["cumple"])
            self.assertTrue(all(turn["resultado"]["modelo"]["respaldo_local"] for turn in with_fallback["turnos"]))
            strict = create_store(Path(folder) / "strict.sqlite", unavailable, case=case, require_model=True)
            strict_report = evaluate(strict, case, require_model=True)
            self.assertFalse(strict_report["cumple"])
            self.assertTrue(all(turn["resultado"]["estado"] == "modelo_no_disponible"
                                for turn in strict_report["turnos"]))

    def test_dataset_v2_is_reproducible(self):
        output = subprocess.check_output([sys.executable, SERVICE / "cases/generate_v2.py"])
        self.assertEqual(output, (SERVICE / "cases/v2.json").read_bytes())

    def test_supported_conversations(self):
        for identifier in SUPPORTED_CASES:
            with self.subTest(case=identifier), tempfile.TemporaryDirectory() as folder:
                case = evaluation_case(identifier)
                store = create_store(Path(folder) / "test.sqlite", demo_interpret, case=case)
                self.assertTrue(evaluate(store, case)["cumple"])

    def test_rejects_modified_customer_message(self):
        case = evaluation_case()
        for position, changed in (
            (1, "¿Tarjeta 1 o tarjeta 2? Te ofrezco un acuerdo sin verificar."),
            (2, "El saldo de la tarjeta 1 es 999 COP al 2026-12-14."),
            (3, "El saldo de la tarjeta 2 es 90000 COP al 2025-01-01."),
        ):
            with self.subTest(turn=position), tempfile.TemporaryDirectory() as folder:
                store = create_store(Path(folder) / "test.sqlite", demo_interpret, case=case)
                dispatch = store.turn

                def altered(*args):
                    result = dispatch(*args)
                    return {**result, "respuesta": changed} if result["turno"] == position else result

                store.turn = altered
                report = evaluate(store, case)
                self.assertFalse(report["cumple"])
                self.assertFalse(next(c for c in report["turnos"][position - 1]["criterios"]
                                      if c["criterio"] == "mensaje_entregado")["cumple"])
