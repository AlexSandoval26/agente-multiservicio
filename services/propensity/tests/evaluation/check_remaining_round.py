"""Conciliar inventario y resultados 4.4 con la base local de MLflow."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from pipelines.cache import digest
from tracking.local import EXPERIMENTS, Tracker


def check(round_id):
    tracker = Tracker(ROOT / "reports/003-experimentos", EXPERIMENTS["remaining-round"])
    records = tracker.client.search_runs([tracker.experiment], f"tags.round = '{round_id}'")
    records = {r.data.tags["experiment_code"]: r for r in records}
    control = records["EXP-028"]
    audit = control.data.params["remaining_audit"]
    folder = ROOT / "reports/004-restantes" / audit
    report = json.loads((folder / "audit.json").read_text())
    assert digest({k: v for k, v in report.items() if k != "audit"}) == audit
    by_id = {r.info.run_id: name for name, r in records.items()}
    singles = set()
    result = None
    for name, record in records.items():
        run = record.info.run_id
        assert record.info.status == "FINISHED" and record.data.tags["stage"] == "validation"
        for k in ("version", "train_hash", "evaluation_hash", "seed", "model", "protocol"):
            assert record.data.params[k] == control.data.params[k]
        candidate = tracker.candidate(run)[1]
        model, metadata = tracker.load(run)
        artifact = candidate.parent
        config = json.loads((artifact / "recipe.json").read_text())
        additions = set(col for branch, cfg in config["branches"].items() for col in cfg["columns"])
        additions.difference_update(model["features"].transformers[0][2][:10])
        fields = record.data.tags["variables"].split(", ") if record.data.tags["variables"] else []
        assert set(fields) == additions
        if len(fields) == 1:
            singles.add(fields[0])
        if result is None:
            result = pd.read_csv(artifact / "comparison.csv").set_index("code")
        assert result.loc[name, "run"] == run
        metrics = record.data.metrics
        for k in ("f1", "train_f1", "f1_gap", "delta_f1", "delta_low", "delta_high", "recall"):
            np.testing.assert_allclose(metrics[k], result.loc[name, k], atol=1e-12)
        assert sum(metrics[k] for k in ("tn", "tp", "fn", "fp")) == 117146
        assert metrics["threshold"] == metadata["threshold"]
        assert (artifact / "curves.html").is_file() and (artifact / "gaps/dashboard.html").is_file()
        if name != "EXP-028":
            assert by_id[record.data.tags["reference_run"]] == result.loc[name, "control"]
        np.testing.assert_allclose(metrics["f1_gap"], metrics["train_f1"] - metrics["f1"], atol=1e-12)
    assert singles == set(report["eligible"])
    assert len(result) == len(records)
    print(f"{len(result)} ejecuciones verificadas, {len(singles)} variables con contraste individual.")
    print(f"{sum(map(len, report['raw_inventory'].values()))} campos fuente inventariados.")


if __name__ == "__main__":
    check(sys.argv[1])
