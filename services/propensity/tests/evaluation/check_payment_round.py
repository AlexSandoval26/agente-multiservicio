"""Conciliar los agregados de MLflow con la auditoría y las recetas de pagos."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from evaluation.payment_round import CONTRASTS, contrast
from evaluation.profile_round import REFERENCE
from pipelines.cache import digest
from tracking.local import Tracker


def main(round_id):
    tracker = Tracker(ROOT / "reports/003-experimentos")
    records = tracker.client.search_runs([tracker.experiment], f"tags.round = '{round_id}'")
    records = sorted(records, key=lambda r: r.data.tags["experiment_code"])
    original, folder = tracker.candidate(REFERENCE)
    base = json.loads((folder.parent / "recipe.json").read_text())
    audit_id = records[0].data.params["payment_audit"]
    audit = json.loads((ROOT / "reports/004-pagos" / audit_id / "audit.json").read_text())
    assert digest({k: v for k, v in audit.items() if k != "audit"}) == audit_id
    expected = {"EXP-011": base}
    for number, remove, add in CONTRASTS:
        if not add or add in audit["eligible"]:
            expected[f"EXP-{number:03d}"] = contrast(base, number, remove, add)
    assert [r.data.tags["experiment_code"] for r in records] == list(expected)
    reference_f1 = original.data.metrics["f1"]
    totals = audit["months"]["202311"]
    csv = None
    for record in records:
        run = record.info.run_id
        data = record.data
        code = data.tags["experiment_code"]
        assert record.info.status == "FINISHED" and data.tags["stage"] == "validation"
        for key in ("version", "train_hash", "evaluation_hash", "seed", "model", "protocol"):
            assert data.params[key] == original.data.params[key]
        folder = tracker.candidate(run)[1].parent
        assert json.loads((folder / "payment/audit.json").read_text()) == audit
        assert json.loads((folder / "recipe.json").read_text()) == expected[code]
        meta = json.loads((folder / "candidate/metadata.json").read_text())
        with (folder / "candidate/pipeline.joblib").open("rb") as f:
            assert hashlib.file_digest(f, "sha256").hexdigest() == meta["sha256"]
        assert (folder / "curves.html").is_file() and (folder / "gaps/dashboard.html").is_file()
        if csv is None:
            csv = pd.read_csv(folder / "comparison.csv").set_index("code")
        assert csv.loc[code, "run"] == run
        m = data.metrics
        assert m["threshold"] == meta["threshold"]
        assert sum(m[k] for k in ("tn", "fp", "fn", "tp")) == totals["rows"]
        for name in ("complete", "partial", "absent"):
            assert m[name + "_rows"] == totals[name]
        f1 = 2 * m["tp"] / (2 * m["tp"] + m["fp"] + m["fn"])
        np.testing.assert_allclose([m["f1"], m["delta_f1"]], [f1, f1 - reference_f1], atol=1e-12)
        for key in ("f1", "f1_gap", "delta_f1", "delta_low", "delta_high"):
            np.testing.assert_allclose(m[key], csv.loc[code, key], atol=1e-12)
        if code == "EXP-011":
            for key in ("f1", "threshold", "tp", "tn", "fp", "fn"):
                assert m[key] == original.data.metrics[key]
    print(f"{len(records)} ejecuciones conciliadas con {totals['rows']} filas por receta.")


if __name__ == "__main__":
    main(sys.argv[1])
