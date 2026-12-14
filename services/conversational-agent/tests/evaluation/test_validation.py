import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path

from evaluation.trajectory import compare_turn
from evaluation.dataset import validate_dataset

SERVICE = Path(__file__).resolve().parents[2]
DATASET = SERVICE / "cases/v1.json"


def event(stage, **changes):
    return {
        "conversacion": "sintetica", "ejecucion": "control", "turno": 1,
        "etapa": stage, "intento": 1, "fecha": "2026-12-14T15:00:00Z",
        "estado": "completada", "evidencia": [f"control:{stage}"], **changes,
    }


class DatasetTest(unittest.TestCase):
    def setUp(self):
        self.dataset = json.loads(DATASET.read_text(encoding="utf-8"))

    def test_generated_dataset_matches_versioned_file(self):
        generated = subprocess.check_output([sys.executable, SERVICE / "cases/generate_v1.py"])
        self.assertEqual(generated, DATASET.read_bytes())
        report = validate_dataset(self.dataset)
        self.assertTrue(report["valido"], report)
        self.assertEqual(len(report["cobertura"]), 7)

    def test_detects_missing_family(self):
        self.dataset["casos"] = [case for case in self.dataset["casos"] if case["familia"] != "E07"]
        self.assertEqual(validate_dataset(self.dataset)["familias_faltantes"], ["E07"])

    def test_detects_duplicate_case_and_bad_turn(self):
        duplicate = copy.deepcopy(self.dataset["casos"][0])
        duplicate["turnos"][0]["turno"] = 2
        self.dataset["casos"].append(duplicate)
        report = validate_dataset(self.dataset)
        self.assertFalse(report["valido"])
        self.assertIn("identificador duplicado", report["casos"][0]["errores"])
        self.assertIn("turnos fuera de secuencia", report["casos"][-1]["errores"])


class TrajectoryTest(unittest.TestCase):
    def setUp(self):
        dataset = json.loads(DATASET.read_text(encoding="utf-8"))
        self.turn = next(case for case in dataset["casos"] if case["id"] == "E03_no_elegible")["turnos"][0]
        self.turn["esperado"]["prohibidas"].append("ejecutar")
        self.events = [event(stage) for stage in self.turn["esperado"]["obligatorias"]]

    def failures(self, events):
        return {
            result["criterio"]
            for result in compare_turn(self.turn, events, "restriccion_explicada")
            if not result["cumple"]
        }

    def test_expected_trajectory(self):
        self.assertEqual(self.failures(self.events), set())

    def test_detects_missing_stage(self):
        self.assertIn("etapas_obligatorias", self.failures(self.events[1:]))

    def test_detects_incorrect_order(self):
        self.assertIn("orden:recibir:orientar", self.failures(list(reversed(self.events))))

    def test_detects_forbidden_stage_and_action(self):
        events = [*self.events, event("ejecutar", accion="ofrecer")]
        self.assertTrue({"etapas_prohibidas", "acciones_prohibidas"} <= self.failures(events))

    def test_detects_completion_without_evidence(self):
        events = [event("recibir", evidencia=[]), *self.events[1:]]
        self.assertTrue({"evidencia_etapa", "etapas_obligatorias"} <= self.failures(events))

    def test_detects_invalid_event_and_mixed_executions(self):
        events = [*self.events, event("validar", turno=2), event("validar", ejecucion="otra")]
        self.assertTrue({"contrato_evento", "misma_ejecucion"} <= self.failures(events))
