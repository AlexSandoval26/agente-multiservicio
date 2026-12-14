import json

import pandas as pd
import pytest

from experiment import final, train
from shared.provenance import SERVICE
from tracking.local import Tracker


def test_lifecycle(dataset, tmp_path):
    root = tmp_path / "tracking"
    tracker = Tracker(root)
    cache = tmp_path / "cache"
    recipes = SERVICE / "recipes"
    lookup = lambda name: dataset
    first = train(tracker, recipes / "logistic-onehot.toml", cache, lookup)
    second = train(tracker, recipes / "logistic-woe.toml", cache, lookup)
    repeated = train(tracker, recipes / "logistic-woe.toml", None, lookup)
    assert repeated.pop("run") != second["run"]
    run = second.pop("run")
    assert repeated == second
    folder = tracker.candidate(run)[1].parent
    steps = json.loads((folder / "steps.json").read_text())["steps"]
    assert steps[0]["source"] == first["run"] and steps[0]["reused"]
    assert not steps[1]["reused"]
    table = pd.read_csv(folder / "woe.csv")
    assert set(table["map"]) == {"train", *(f"fold_{i}" for i in range(1, 6))}
    assert set(table.variable) == set(dataset.columns)
    full = table[table["map"] == "train"]
    assert full.groupby("variable")["count"].sum().eq(dataset.manifest["outputs"]["train"]["rows"]).all()
    assert full.woe.abs().max() > 0
    assert (full["count"] == full.zeros + full.ones).all()
    assert full.loc[full.status == "sin soporte", "woe"].eq(0).all()
    xgb = train(tracker, recipes / "xgboost-woe.toml", cache, lookup)["run"]
    xgb_folder = tracker.candidate(xgb)[1].parent
    pd.testing.assert_frame_equal(pd.read_csv(xgb_folder / "woe.csv"), table)
    for model in ("logistic", "xgboost"):
        reference = run if model == "logistic" else xgb
        for strategy in ("classic", "smoothed"):
            path = recipes / f"{model}-woe-{strategy}.toml"
            other = train(tracker, path, cache, lookup)["run"]
            tracker.compare(other, reference)
            reference = other
            record, candidate = tracker.candidate(other)
            assert record.data.params["strategy"] == strategy
            assert "sobreajuste" in record.data.tags["mlflow.note.content"]
            other_table = pd.read_csv(candidate.parent / "woe.csv")
            assert set(other_table["map"]) == {"train"}
            assert set(other_table.strategy) == {strategy}
            if strategy == "smoothed":
                pd.testing.assert_series_equal(other_table.woe, full.woe)
            else:
                assert not other_table.woe.equals(full.woe)
            trace = json.loads((candidate.parent / "steps.json").read_text())["steps"]
            assert trace[0]["key"] == steps[0]["key"] and trace[0]["reused"]
            assert trace[1]["key"] != steps[1]["key"]
            assert trace[1]["reused"] == (model == "xgboost")
    for pattern in ("*.json", "*.csv"):
        assert all("SYN0" not in f.read_text() for f in root.rglob(pattern))
    with pytest.raises(FileNotFoundError):
        train(tracker, tmp_path / "missing", cache, lookup)
    tracker = Tracker(root)
    runs = tracker.client.search_runs([tracker.experiment])
    assert len(runs) == 9 and sum(r.info.status == "FAILED" for r in runs) == 1
    result = tracker.compare(run, first["run"])
    assert result["delta_f1"] == second["f1"] - first["f1"]
    assert tracker.client.get_run(run).data.tags["reference_run"] == first["run"]
    version = tracker.freeze(run)
    assert final(tracker, version, lookup)["threshold"] == second["threshold"]


def test_separation_note(tmp_path):
    from transformations.features import SeparationError, WoE

    tracker = Tracker(tmp_path / "tracking")
    with pytest.raises(SeparationError):
        with tracker.start("validation") as run:
            WoE(None, 0., "classic").fit(pd.DataFrame({"pago": [0, 1]}), pd.Series([0, 1]))
    record = tracker.client.get_run(run)
    assert record.info.status == "FAILED"
    assert "una sola clase" in record.data.tags["mlflow.note.content"]
