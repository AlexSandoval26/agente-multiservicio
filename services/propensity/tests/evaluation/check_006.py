"""Conciliar las tablas agregadas y los registros publicados por la 006."""
import argparse
import sys
import json
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from shared.provenance import SERVICE, fingerprint
from tracking.local import EXPERIMENTS, Tracker


def check(diagnosis, round_id):
    base = ROOT / "reports/006-mejora-predictiva"
    first, last = base / diagnosis, base / round_id
    tracker = Tracker(ROOT / "reports/003-experimentos", EXPERIMENTS["final006"])
    for delivery in ("final", "refit-v2"):
        directory = ROOT / "reports/005-optimizacion" / delivery
        receipt = json.loads((directory / "delivery.json").read_text())
        assert fingerprint(directory / receipt["file"], directory)["sha256"] == receipt["sha256"]
    for folder in (first, last):
        manifest = json.loads((folder / "manifest.json").read_text())
        assert manifest["run"] == folder.name
        run = tracker.client.get_run(folder.name)
        assert run.info.status == "FINISHED"
        assert run.data.tags["feature"] == "006"
        for info in manifest.get("code", manifest.get("source")):
            assert fingerprint(SERVICE / info["file"], SERVICE) == info
        saved = Path(tracker.root / "artifacts" / folder.name / "artifacts")
        for file in folder.iterdir():
            assert (saved / file.name).read_bytes() == file.read_bytes()
    assert run.data.tags["diagnosis"] == diagnosis
    counts = ["tp", "fp", "fn", "tn"]
    control = pd.read_csv(first / "metrics.csv").set_index("month")
    for name in ("events", "probabilities", "errors"):
        data = pd.read_csv(first / f"{name}.csv")
        for _, block in data.groupby("dimension") if name == "errors" else [(name, data)]:
            pd.testing.assert_frame_equal(block.groupby("month")[counts].sum(), control[counts])
    events = pd.read_csv(first / "events.csv")
    unknown = events[events.known == 0].set_index("month")
    assert (unknown.tp + unknown.fn).eq(0).all()
    print("Errores con exposición desconocida", unknown.error_share.to_dict())
    mix = pd.read_csv(first / "mix.csv")
    print("Rango ajustado", mix.adjusted_dec.min(), mix.adjusted_dec.max())
    table = pd.read_csv(last / "comparison.csv")
    assert len(table) == 44 and table.run.nunique() == 22
    for child, group in table.groupby("run"):
        record = tracker.client.get_run(child)
        assert record.info.status == "FINISHED" and record.data.tags["round"] == round_id
        assert group.threshold.nunique() == 1 and set(group.month) == set(control.index)
        for row in group.itertuples():
            assert row.tp + row.tn + row.fp + row.fn == control.loc[row.month, counts].sum()
            assert np.isclose(row.f1, record.data.metrics[f"f1_{row.month}"])
            assert np.isclose(row.f1, 2*row.tp/(2*row.tp+row.fp+row.fn))
    full = table[table.scale == "full"]
    repeated = full[full.name == "control"].set_index("month")
    np.testing.assert_allclose(repeated[counts+["f1", "threshold"]], control[counts+["f1", "threshold"]])
    coverage = pd.read_csv(last / "coverage.csv")
    print(coverage.iloc[:, [0, 1, 8, 9, 15, 21]].round(5).to_string(index=False))
    print(full[["name", "month", "variables", "gap", "fixed_f1", "brier", "acceptance",
                "predict_seconds", "threshold"]].round(6).to_string(index=False))
    print(full.pivot(index="name", columns="month", values=["f1", "lower", "upper"]).round(6).to_string())
    print((last / "decision.json").read_text())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("diagnosis")
    parser.add_argument("round_id")
    check(**vars(parser.parse_args()))
