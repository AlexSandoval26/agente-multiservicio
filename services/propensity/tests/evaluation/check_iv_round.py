"""Conciliación del mapa con las tablas WoE y los contrastes de MLflow."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from tracking.local import EXPERIMENTS, Tracker


def check(round_id):
    tracker = Tracker(ROOT / "reports/003-experimentos", EXPERIMENTS["iv-round"])
    records = tracker.client.search_runs([tracker.experiment], f"tags.round = '{round_id}'")
    records = {r.data.tags["experiment_code"]: r for r in records}
    control = records["EXP-111"]
    folder = ROOT / "reports/004-iv" / control.data.params["iv_audit"]
    result = json.loads((folder / (round_id + ".json")).read_text())
    info = json.loads((folder / "audit.json").read_text())
    iv = pd.read_csv(folder / "iv.csv").set_index("variable")
    bins = pd.read_csv(folder / "categorias.csv")
    months = pd.read_csv(folder / "iv-mensual.csv")
    assert iv.index.is_unique and len(iv) == 71
    assert (bins.groupby("variable")[["n0", "n1"]].sum().sum(axis=1) == 70696).all()
    np.testing.assert_allclose(bins.groupby("variable").iv.sum().loc[iv.index], iv.iv_train, atol=1e-12)
    assert months.groupby("variable").month.nunique().eq(4).all()
    assert (folder / "mapa-iv.html").stat().st_size > 0
    previous = tracker.candidate(info["reference"])[0]
    for k in ("f1", "train_f1", "tp", "fp", "fn", "tn", "threshold"):
        assert previous.data.metrics[k] == control.data.metrics[k]
    prior = tracker.client.search_runs([previous.info.experiment_id], f"tags.round = '{previous.data.tags['round']}'")
    verified = set()
    for old in prior:
        path = tracker.candidate(old.info.run_id)[1].parent / "woe.csv"
        if not path.exists():
            continue
        weights = pd.read_csv(path)
        for name, block in weights[weights["map"].eq("train")].groupby("variable"):
            np.testing.assert_allclose(block.iv_applied.sum(), iv.loc[name, "iv_train"], atol=1e-12)
            verified.add(name)
    assert len(verified) == 31
    assert len(records) == len(result["results"])
    for row in result["results"]:
        record = records[row["code"]]
        run = record.info.run_id
        assert run == row["run"] and record.info.status == "FINISHED"
        assert record.data.tags["stage"] == "validation"
        for k in ("train_hash", "evaluation_hash", "model", "seed", "protocol"):
            assert record.data.params[k] == previous.data.params[k]
        _, meta = tracker.load(run)
        path = tracker.candidate(run)[1].parent
        table = pd.read_csv(path / "comparison.csv").set_index("code")
        metrics = record.data.metrics
        assert sum(metrics[k] for k in ("tn", "fp", "fn", "tp")) == 117146
        assert metrics["threshold"] == meta["threshold"]
        assert (path / "gaps/dashboard.html").is_file() and (path / "curves.html").is_file()
        for k in ("f1", "train_f1", "f1_gap", "delta_f1", "delta_low", "delta_high"):
            np.testing.assert_allclose(table.loc[row["code"], k], metrics[k], atol=1e-12)
        np.testing.assert_allclose(metrics["f1_gap"], metrics["train_f1"] - metrics["f1"], atol=1e-12)
        if row["code"] in ("EXP-111", result["selected"]):
            assert (path / "iv-map/mapa-iv.html").read_bytes() == (folder / "mapa-iv.html").read_bytes()
    print(f"{len(iv)} variables, {len(verified)} tablas WoE previas y {len(records)} ejecuciones conciliadas.")


if __name__ == "__main__":
    check(sys.argv[1])
