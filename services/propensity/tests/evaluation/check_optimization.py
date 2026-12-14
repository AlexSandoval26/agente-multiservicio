"""Conciliar la cadena de la 005 contra MLflow sin reentrenar ni abrir la prueba."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from contracts.optimization import LIMIT, settings
from evaluation.optimization import LATE, PAY, RANK, artifact, choose, read, reload_model, review, revision
from evaluation.profile_round import verify_reference
from tracking.local import EXPERIMENTS, Tracker


def check(folder):
    state = read(folder / "round.json")
    stage = state["stage"]
    assert state["status"] == "complete" and state["configuration"] == settings()
    tracker = Tracker(ROOT / "reports/003-experimentos", EXPERIMENTS[stage])
    attempts = tracker.client.search_runs([tracker.experiment], f"tags.round = '{folder.name}'")
    assert len(attempts) <= LIMIT[stage]
    new = {r.info.run_id for r in attempts if r.info.status == "FINISHED"}
    runs = set(new)
    if state["parent"]:
        parent = read(folder.parent / state["parent"] / "round.json")
        assert state["report_code"] == parent["report_code"]
        assert (state["train_hash"] == parent["train_hash"]) == (stage == "tuning")
        if stage == "tuning":
            runs.update(parent["runs"])
    table = pd.read_csv(folder / "comparison.csv", keep_default_na=False)
    assert runs == set(table.run) == set(state["runs"]) and table.code.is_unique
    pairs = pd.read_csv(folder / "paired.csv")
    data = pd.read_csv(folder / "business.csv", dtype={"month": str, "group": str})
    valid = data[data.month == "202311"]
    assert set(data.month) == {"202308", "202309", "202310", "202311"}
    for col, numerator, denominator in (("acceptance", "accepted", "known"),
                                        ("positive_rate", "positives", "rows"), ("exposure", "known", "rows")):
        np.testing.assert_allclose(data[col], data[numerator] / data[denominator])
    assert (valid.groupby("field").rows.sum() == 117146).all()
    totals = data.groupby(["month", "field"])[["rows", "accepted", "known", "positives"]].sum()
    assert (totals.groupby(level=0).nunique() == 1).all().all()
    for row in table.to_dict("records"):
        run = row["run"]
        record, path = tracker.candidate(run)
        p, m = record.data.params, record.data.metrics
        assert p["train_hash"] == state["train_hash"] and p["evaluation_hash"] == state["evaluation_hash"]
        assert read(path.parent / "code.json") == revision(record.data.tags["round"])
        assert record.info.status == "FINISHED" and record.data.tags["stage"] == "validation"
        np.testing.assert_allclose([row[name] for name in m], list(m.values()), atol=1e-14, rtol=1e-14)
        assert m["train_f1"] - m["f1"] == m["f1_gap"]
        assert sum(m[k] for k in ("tp", "fp", "fn", "tn")) == 117146
        assert sum(m["train_"+k] for k in ("tp", "fp", "fn", "tn")) == (
            350639 if stage == "confirmation" else 70696)
        assert review(valid, row["code"]) == row["issue"]
        recipe = artifact(tracker, run)
        estimator = artifact(tracker, run, "estimator")
        for key, value in recipe.get("params", {}).items():
            assert p[key] == estimator[key] == str(value)
        if stage == "references" and recipe["model"] == "lightgbm:v1":
            origin = state["configuration"]["controls"][str(row["control"])]
            verify_reference(tracker.client.get_run(origin), record, artifact(tracker, origin, "estimator"), estimator)
        if run in new:
            assert read(path.parent / "decision.json") == state
            for name in ["business.csv", "paired.csv", "comparison.csv", "curves.html"]:
                assert (path.parent / name).read_bytes() == (folder / name).read_bytes()
            assert (path.parent / "gaps/dashboard.html").is_file()
            reload_model(tracker, record)
    values = table.set_index("code")
    bounds = {}
    for pair in pairs.itertuples():
        a, b = values.loc[pair.code], values.loc[pair.reference]
        np.testing.assert_allclose([a.f1-b.f1, a.f1_gap-b.f1_gap], [pair.delta_f1, pair.delta_gap], atol=1e-14)
        bounds[pair.code, pair.reference] = pair.low, pair.high
    assert len(bounds) == len(table) * (len(table)-1)
    for (left, right), (lo, hi) in bounds.items():
        np.testing.assert_allclose(bounds[right, left], [-hi, -lo], atol=1e-14)
    selected = choose(table.to_dict("records"), bounds, stage == "confirmation")
    assert [r["run"] for r in selected] == state["selected"]
    print(folder.name, len(attempts), "intentos", [r["code"] for r in selected])
    if stage == "confirmation":
        best = selected[0]["code"]
        for field, high, low in [(RANK, "ACEPTA ALTERNATIVA", "NO ACEPTA ALTERNATIVA"),
                                 (PAY, "1.0", "0.0"), (LATE, "1-14", ">79"),
                                 ("cambio_cuota_1m", "1.0", "-1.0")]:
            f = data[data.field == field].set_index(["group", "month"])
            cols = ["exposure", "acceptance", "positive_rate", best]
            delta = f.loc[high, cols] - f.loc[low, cols]
            print(field, high, "menos", low, delta.to_string())
        for field in (RANK, "cambio_cuota_1m", "history_segmento", LATE, PAY,
                      "meses_pago_observado_6m", "development_desc_alternativa1"):
            view = valid[valid.field == field].nlargest(4, "rows")
            print(field, view[["group", "rows", "exposure", "acceptance", "positive_rate", best]].to_string(index=False))
    return len(attempts)


if __name__ == "__main__":
    folder = ROOT / "reports/005-optimizacion" / sys.argv[1]
    total = 0
    while folder:
        total += check(folder)
        parent = read(folder / "round.json")["parent"]
        folder = folder.parent / parent if parent else None
    assert total <= settings()["budget"]
    print(total, "intentos conciliados")
