import tempfile
import unittest
import subprocess
import sys
from pathlib import Path

from adapters.synthetic import SERVICE, SUPPORTED_CASES, evaluation_case
from app import create_store, demo_interpret
from evaluation.runner import evaluate


class BusinessEvaluationTests(unittest.TestCase):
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
