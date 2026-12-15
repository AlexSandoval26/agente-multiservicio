"""Conciliar resultados publicados y cuantificar las hipótesis de negocio."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from catalog.datasets import ROOT
from evaluation.optimization import read
from sampling.selection import clients
from shared.provenance import SERVICE, fingerprint
from shared.schema import PERIOD
from tracking.local import EXPERIMENTS, Tracker


def contrast(keys, flags):
    """Diferencia entre grupos entre expuestos, remuestreando clientes completos."""
    group, unique = pd.factorize(clients(keys))
    n = len(unique)
    bins = group * 2 + flags.to_numpy(dtype=int)
    counts = np.bincount(bins, minlength=2*n).reshape(n, 2)
    hits = np.bincount(bins, weights=keys.accepted, minlength=2*n).reshape(n, 2)
    rng = np.random.default_rng(42)
    diffs = []
    for _ in range(1000):
        w = np.bincount(rng.integers(n, size=n), minlength=n).astype(float)
        rates = (w @ hits)/(w @ counts)
        diffs.append(rates[1]-rates[0])
    return np.quantile(diffs, [.025, .975])


def hypotheses(work, out):
    keys = pd.read_parquet(work / "keys.parquet")
    extra = pd.read_parquet(work / "pressure.parquet")
    segments = pd.read_csv(out / "segments.csv", dtype={"flag": str})
    rows = []
    for m in ["202311", "202312"]:
        for field, col, cut in [("cuota_ingreso", "carga", .5), ("aumenta_cuota", "crecimiento", 1)]:
            mask = keys[PERIOD].eq(m) & keys.known & extra.regularidad.eq(1) & extra[col].notna()
            part = keys.loc[mask]
            flags = extra.loc[mask, col].gt(cut)
            rates = part.accepted.groupby(flags).mean()
            saved = segments.loc[segments.month.eq(int(m)) & segments.variable.eq(field)
                                 & segments.cohort.eq("cobertura_previa_completa")].set_index("flag")
            for flag in (False, True):
                assert np.isclose(rates[flag], saved.loc[str(flag), "acceptance"])
                assert flags.eq(flag).sum() == saved.loc[str(flag), "known"]
            low, high = contrast(part, flags)
            rows.append(dict(month=m, field=field, clients=clients(part).nunique(), exposed=len(part),
                             above=rates[True], other=rates[False], delta=rates[True]-rates[False],
                             lower=low, upper=high))
    return pd.DataFrame(rows)


def check(folder, tracker):
    manifest = read(folder / "manifest.json")
    assert manifest["run"] == folder.name
    assert tracker.client.get_run(folder.name).info.status == "FINISHED"
    sources = ([manifest["source"]] if "parent" in manifest else
               [*manifest["source"], manifest["base"], manifest["features"]["source"]])
    for item in sources:
        assert fingerprint(SERVICE / item["file"], SERVICE) == item
    metrics = pd.read_csv(folder / "metrics.csv")
    intervals = pd.read_csv(folder / "intervals.csv")
    assert not metrics.duplicated(["name", "month"]).any()
    for name, rows in metrics.groupby("name"):
        assert rows.month.tolist() == [202311, 202312] and rows.threshold.nunique() == 1
        assert rows.run.nunique() == 1
        run = tracker.client.get_run(rows.run.iloc[0])
        assert run.info.status == "FINISHED" and run.data.tags["round"] == folder.name
        for row in rows.itertuples():
            assert row.tp + row.tn + row.fp + row.fn == {202311: 117146, 202312: 100466}[row.month]
            assert np.isclose(row.f1, 2*row.tp/(2*row.tp+row.fp+row.fn))
            assert np.isclose(row.f1, run.data.metrics["f1_"+str(row.month)])
    f1 = metrics.set_index(["name", "month"]).f1
    for r in intervals.itertuples():
        assert np.isclose(r.delta, f1[r.variant, r.month]-f1[r.control, r.month])
    gains = intervals[intervals.control.eq("combinada")].groupby("variant")
    assert set(gains.groups) == set(metrics.name) - {"combinada"}
    assert gains.size().eq(2).all()
    return gains.agg(min_delta=("delta", "min"), min_lower=("lower", "min"))


if __name__ == "__main__":
    work, parent, single = map(Path, sys.argv[1:])
    tracker = Tracker(ROOT / "reports/003-experimentos", EXPERIMENTS["pressure013"])
    assert read(single / "manifest.json")["parent"] == parent.name
    result = hypotheses(work, parent)
    print(result.to_string(index=False))
    for folder in (parent, single):
        print(folder.name, check(folder, tracker).sort_values("min_delta", ascending=False))
