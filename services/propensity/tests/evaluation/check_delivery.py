"""Auditar el archivo local y MLflow sin leer las etiquetas ni volver a evaluar."""
import csv
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from evaluation.optimization import read
from shared.provenance import SERVICE, fingerprint
from shared.schema import CLIENT, ORIGINAL, OBLIGATION, PERIOD
from tracking.local import EXPERIMENTS, REGISTRY, Tracker


def check():
    folder = ROOT / "reports/005-optimizacion/final"
    receipt = read(folder / "delivery.json")
    freeze = read(folder / "freeze.json")
    audit = read(folder / "evaluation.json")
    assert freeze["archive"] == fingerprint(folder / "source.zip", folder)
    assert freeze["inference"] == fingerprint(SERVICE / "src/finalize", SERVICE)
    with ZipFile(folder / "source.zip") as archive:
        assert archive.testzip() is None
    tracker = Tracker(ROOT / "reports/003-experimentos", EXPERIMENTS["delivery"])
    registered = tracker.client.get_model_version(REGISTRY, receipt["model_version"])
    assert registered.run_id == receipt["source_run"] == freeze["reference"]["run"]
    _, info = tracker.frozen(registered.version)
    assert info == freeze["candidate"]
    assert receipt["threshold"] == info["threshold"] == audit["metrics"]["threshold"]
    attempts = tracker.client.search_runs([tracker.experiment], "tags.stage = 'test'")
    assert len(attempts) == 1
    run, artifact = tracker.candidate(receipt["test_run"])
    assert attempts[0].info.run_id == run.info.run_id and run.info.status == "FINISHED"
    assert run.data.metrics == audit["metrics"]
    assert read(artifact.parent / "delivery.json") == receipt
    assert read(artifact.parent / "freeze.json") == freeze
    assert all(run.data.params[k] == str(v) for k, v in audit["identity"].items())
    assert all(receipt[k] == v for k, v in audit["identity"].items())
    raw = ROOT / "data/raw"
    for role in ("oot", "template"):
        meta = freeze["sources"][role]
        assert fingerprint(raw / meta["file"], raw) == meta
    with (raw / freeze["sources"]["oot"]["file"]).open(encoding="utf-8-sig", newline="") as inp:
        ids = []
        for row in csv.DictReader(inp):
            assert row[PERIOD] == "202401"
            ids.append("#".join(row[k] for k in [CLIENT, ORIGINAL, OBLIGATION]))
    with (raw / freeze["sources"]["template"]["file"]).open(encoding="utf-8-sig", newline="") as template:
        order = [row["ID"] for row in csv.DictReader(template)]
    assert len(ids) == len(set(ids)) == len(order) == receipt["rows"] == 112549
    assert set(order) == set(ids)
    path = folder / "resultado_prueba.csv"
    assert receipt["sha256"] == fingerprint(path, folder)["sha256"]
    positive = 0
    with path.open(encoding="utf-8", newline="") as file:
        rows = csv.reader(file)
        assert next(rows) == ["ID", "var_rpta_alt", "Prob_uno"]
        for expected, (key, label, prob) in zip(order, rows, strict=True):
            assert key == expected and label in ("0", "1")
            assert re.fullmatch(r"[01]\.\d{5}", prob) and 0 <= float(prob) <= 1
            assert int(label) == int(float(prob) >= info["threshold"])
            positive += int(label)
    assert positive == receipt["positive"]
    print(json.dumps(dict(**receipt, negative=len(order)-positive, experiment=tracker.experiment,
                          december=run.data.metrics), indent=2))


if __name__ == "__main__":
    check()
