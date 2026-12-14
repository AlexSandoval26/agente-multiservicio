"""Verificación independiente de las rondas 4.3 ya publicadas."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from evaluation.history_round import ACCEPTANCE, CONTROLS, CUSTOMER, add_field, code
from pipelines.cache import digest
from preparation.acceptance import ACCEPT
from tracking.local import EXPERIMENTS, Tracker


def check(action, round_id):
    tracker = Tracker(ROOT / "reports/003-experimentos", EXPERIMENTS[action])
    records = tracker.client.search_runs([tracker.experiment], f"tags.round = '{round_id}'")
    records = {r.data.tags["experiment_code"]: r for r in records}
    section = action.split("-")[0]
    audit_id = records[code(11)].data.params[section + "_audit"]
    directory = ROOT / "reports/004-historia" / audit_id
    audit = json.loads((directory / "audit.json").read_text())
    assert digest({k: v for k, v in audit.items() if k != "audit"}) == audit_id
    expected = {}
    parents = {11: 11, 28: 11}
    for n, reference in CONTROLS.items():
        original, folder = tracker.candidate(reference)
        expected[n] = json.loads((folder.parent / "recipe.json").read_text())
        for key in ("threshold", "tp", "fp", "tn", "fn", "f1"):
            assert original.data.metrics[key] == records[code(n)].data.metrics[key]
    for n, parent, field in ACCEPTANCE if section == "acceptance" else CUSTOMER:
        if parent in expected and (n == 41 or field in audit["eligible"]):
            expected[n] = add_field(expected[parent], n, parent, field)
            parents[n] = parent
    assert set(records) == set(map(code, expected))
    rows = []
    for n, config in expected.items():
        record = records[code(n)]
        data, run = record.data, record.info.run_id
        assert record.info.status == "FINISHED" and data.tags["stage"] == "validation"
        for key in ("version", "train_hash", "evaluation_hash", "seed", "model", "protocol"):
            assert data.params[key] == original.data.params[key]
        folder = tracker.candidate(run)[1].parent
        assert json.loads((folder / "recipe.json").read_text()) == config
        assert json.loads((folder / section / "audit.json").read_text()) == audit
        assert all((folder / f).is_file() for f in ["curves.html", "gaps/dashboard.html"])
        _, meta = tracker.load(run)
        csv = pd.read_csv(folder / "comparison.csv").set_index("code")
        row = csv.loc[code(n)]
        assert row.run == run and row.control == code(parents[n])
        parent = records[row.control]
        assert data.tags["reference_run"] == (parent.info.run_id if n != 11 else CONTROLS[11])
        m = data.metrics
        assert m["threshold"] == meta["threshold"]
        total = sum(m[k] for k in ("tp", "fp", "tn", "fn"))
        assert total == sum(m[g + "_rows"] for g in ("no_other", "one_other", "several_other"))
        if section == "acceptance":
            assert total == sum(m[g + "_rows"] for g in
                                ("no_history", "unknown_only", "prior_acceptance", "never_accepted"))
        for k in ("f1", "train_f1", "f1_gap", "delta_f1", "delta_low", "delta_high"):
            np.testing.assert_allclose(row[k], m[k], atol=1e-12)
        np.testing.assert_allclose([m["f1"], m["f1_gap"], m["delta_f1"]],
                                   [2*m["tp"] / (2*m["tp"] + m["fp"] + m["fn"]),
                                    m["train_f1"] - m["f1"], m["f1"] - parent.data.metrics["f1"]], atol=1e-12)
        rows.append(row)
    table = pd.DataFrame(rows)
    print(table[["control", "predictors", "train_f1", "f1", "f1_gap", "f1_half", "delta_f1",
                 "delta_low", "delta_high", "roc_auc", "threshold"]].to_string())
    if section == "acceptance":
        transitions = pd.read_csv(directory / "transitions.csv")
        observed = transitions[(transitions.field == ACCEPT) & (transitions.month == 202311)]
        assert observed.obligations.sum() == total
        print(observed.to_string(index=False))
    for k in table.columns:
        if k.startswith("vs_"):
            print(k, table[k].dropna().to_dict())


if __name__ == "__main__":
    check("acceptance-round", sys.argv[1])
    check("customer-round", sys.argv[2])
