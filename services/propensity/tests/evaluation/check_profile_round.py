"""Conciliar la ronda local con modelos propios, mapas y filas de noviembre."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from evaluation.profile_audit import audit
from evaluation.profile_round import paired_intervals
from preparation.profiles import AVAILABLE, FEATURES
from sampling.selection import clients
from tracking.local import Tracker


def main(round_id):
    tracker = Tracker(ROOT / "reports/003-experimentos")
    records = tracker.client.search_runs([tracker.experiment], f"tags.round = '{round_id}'")
    records = sorted(records, key=lambda r: r.data.tags["experiment_code"])
    assert len(records) in (6, 8)
    report, population, _, valid = audit()
    frame, target, keys = population.validation
    X = pd.concat([frame, valid[[*FEATURES, AVAILABLE]]], axis=1)
    has = valid[AVAILABLE].eq(1).to_numpy()
    y = target.to_numpy()
    predictions = []
    maps = []
    for r in records:
        assert r.info.status == "FINISHED"
        assert r.data.params["profile_audit"] == report["audit"]
        run = r.info.run_id
        model, meta = tracker.load(run)
        folder = tracker.candidate(run)[1].parent
        assert json.loads((folder / "profile/audit.json").read_text()) == report
        assert (folder / "gaps/dashboard.html").is_file() and (folder / "curves.html").is_file()
        m = r.data.metrics
        scores = model.predict_proba(X)[:, 1]
        pred = scores >= meta["threshold"]
        if not predictions:
            reference = scores
        predictions.append(pred)
        np.testing.assert_allclose(f1_score(y, pred), m["f1"])
        for name, mask in (("with_profile", has), ("without_profile", ~has)):
            assert m[name + "_rows"] == mask.sum()
            assert m[name + "_clients"] == clients(keys)[mask].nunique()
            assert m[name + "_changed"] == (pred[mask] != predictions[0][mask]).sum()
            np.testing.assert_allclose(f1_score(y[mask], pred[mask]), m[name + "_f1"])
            np.testing.assert_allclose(np.abs(scores[mask] - reference[mask]).mean(),
                                       m[name + "_mean_abs_change"])
        if r.data.tags["experiment_code"] in ("EXP-014", "EXP-015", "EXP-016"):
            table = pd.read_csv(folder / "woe.csv")
            assert table["map"].nunique() == 6
            missing = table.code.eq(0)
            expected = table.loc[missing, "woe_calculated"]
            if r.data.params["profile_policy"] == "neutral":
                expected = expected * 0
            if r.data.params["profile_policy"] == "smoothed":
                n = table.loc[missing, "count"]
                expected = expected * n / (n + table.loc[missing, "k"])
            np.testing.assert_allclose(table.loc[missing, "woe"], expected)
            maps.append(table.loc[~missing, ["map", "variable", "code", "count", "woe"]])
    for other in maps[1:]:
        pd.testing.assert_frame_equal(maps[0], other)
    intervals = paired_intervals(clients(keys).to_numpy(), y, predictions)
    np.testing.assert_allclose(intervals, [[r.data.metrics[k] for k in ("delta_low", "delta_high")]
                                           for r in records])
    print(f"{len(records)} ejecuciones conciliadas. Filas con perfil {has.sum()}, sin perfil {(~has).sum()}.")


if __name__ == "__main__":
    main(sys.argv[1])
