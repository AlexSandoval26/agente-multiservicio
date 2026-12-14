import json

import numpy as np
import pandas as pd

from contracts.population import default_profile
from contracts.recipe import load
from evaluation.payment_audit import diagnostics
from evaluation.payment_round import CONTRASTS, contrast, execute_payments
from evaluation.selection import RECENCY, RECENT, history
from experiment import run_recipe, train
from preparation.payment_behavior import OTHER, SIGNALS, calculate
from sampling.population import select
from shared.provenance import SERVICE
from tracking.local import Tracker


def reference_config():
    config = load(SERVICE / "recipes/lightgbm.toml")
    config["branches"]["base"]["columns"] = history(6) + [RECENCY] + RECENT
    return config


def test_single_change():
    base = reference_config()
    columns = base["branches"]["base"]["columns"]
    for number, remove, add in CONTRASTS:
        changed = contrast(base, number, remove, add)["branches"]["base"]["columns"]
        assert len(set(changed)) == len(changed)
        assert set(changed) ^ set(columns) == {x for x in (remove, add) if x}
        if number == 22:
            assert len(changed) == len(columns)
    assert columns == history(6) + [RECENCY] + RECENT


def synthetic(keys):
    ratios = np.tile([1., 0., .5, 2., 1., .2], (len(keys), 1))
    ratios[::3] = np.nan
    ratios[1::3, 0] = np.nan
    result = calculate(pd.DataFrame(ratios, index=keys.index))
    result["other_support"] = result.support
    result["other_seen"] = result.support
    result[OTHER] = np.arange(len(result)) % 2
    return result


def test_payment_round(dataset, tmp_path):
    tracker = Tracker(tmp_path)
    profile = default_profile(dataset.name)
    pop = select(dataset, profile)
    config = reference_config()
    original = train(tracker, config, None, lambda name: dataset, profile)["run"]
    train_x, valid_x = [synthetic(data[2]) for data in (pop.train, pop.validation)]
    stats, months = diagnostics(pop, train_x, valid_x, config["branches"]["base"]["columns"])
    assert len(stats) == len(SIGNALS)
    assert months["202311"]["complete"] == 8
    inputs = dict(audit="synthetic", eligible=SIGNALS), pop, train_x, valid_x
    result = execute_payments(tracker, run_recipe, inputs, original)
    assert len(result["results"]) == 10 and not result["omissions"]
    for item in result["results"]:
        record, path = tracker.candidate(item["run"])
        assert record.data.tags["round"] == result["round_id"]
        assert all(record.data.metrics[name + "_rows"] == 8 for name in ("complete", "partial", "absent"))
        assert json.loads((path.parent / "payment/audit.json").read_text())["audit"] == "synthetic"
        assert (path.parent / "comparison.csv").is_file()
