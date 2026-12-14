import numpy as np
import pandas as pd
import pytest

from contracts.population import default_profile
from contracts.recipe import load, validate
from evaluation.profile_round import (by_profile, execute, paired_intervals, variant,
                                      verify_reference)
from experiment import run_recipe, train
from pipelines.build import build
from preparation.profiles import AVAILABLE, FEATURES
from sampling.population import select
from shared.provenance import SERVICE
from tracking.local import Tracker


def test_bootstrap_and_partial_support():
    y = np.array([1, 0, 1, 0])
    scores = y.astype(float)
    ids = np.array([1, 1, 2, 2])
    result = paired_intervals(ids, y, [scores, 1 - scores, scores], repetitions=25)
    np.testing.assert_allclose(result, [[0, 0], [-1, -1], [0, 0]])
    group = by_profile(ids, y == 1, y, scores, .5, 1 - scores, .5)
    assert group["without_profile_changed"] == 2 and "with_profile_f1" not in group


def test_branch_validation_and_cache(dataset):
    base = load(SERVICE / "recipes/lightgbm.toml")
    base["branches"]["base"]["columns"] = dataset.columns[:2]

    def key(policy, audit):
        config = variant(base, dataset.columns[2:4], policy)
        recipe = validate(config, dataset.columns)
        return build(recipe, dataset, None, "test", selection=audit)["features"].transformers[1][1][-1].key

    assert len({key("neutral", "a"), key("observed", "a"), key("neutral", "b")}) == 3
    config = variant(base, dataset.columns[2:4], "neutral")
    config["branches"]["perfil"]["woe"]["missing_strategy"] = "invalid"
    with pytest.raises(ValueError):
        validate(config, dataset.columns)


def test_profile_round(dataset, tmp_path):
    tracker = Tracker(tmp_path)
    profile = default_profile(dataset.name)
    population = select(dataset, profile)
    base = load(SERVICE / "recipes/lightgbm.toml")
    base["branches"]["base"]["columns"] = dataset.columns[:4]
    reference = train(tracker, base, None, lambda name: dataset, profile)["run"]

    def signals(part):
        n = np.arange(len(part[0])) % 24
        return pd.DataFrame({FEATURES[0]: np.where(n < 10, np.nan, n),
                             FEATURES[1]: np.where(n < 15, np.nan, n / 10), AVAILABLE: (n >= 10).astype(int)})

    inputs = (dict(audit="test", eligible=list(FEATURES)), population,
              signals(population.train), signals(population.validation))
    result = execute(tracker, run_recipe, inputs, reference)
    assert len(result["results"]) in (6, 8)
    neutral, path = tracker.candidate(result["results"][3]["run"])
    assert neutral.data.metrics["without_profile_rows"] == 10
    table = pd.read_csv(path.parent / "woe.csv")
    assert table.loc[table.code == 0, "woe"].eq(0).all()
    assert set(table["map"]) == {"train", *(f"fold_{i}" for i in range(1, 6))}
    assert (path.parent / "gaps/dashboard.html").is_file()
    with pytest.raises(ValueError, match="reproducir"):
        verify_reference(tracker.candidate(reference)[0], neutral, {}, {})
