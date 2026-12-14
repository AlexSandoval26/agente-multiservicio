import json

import pytest

from contracts.population import default_profile
from contracts.recipe import load, validate
from experiment import train, train_many
from pipelines.build import build, grouped
from sampling.population import select
from shared.provenance import SERVICE
from tracking.local import Tracker
from transformations.features import SeparationError

RECIPES = SERVICE / "recipes"


@pytest.mark.parametrize("path", sorted(RECIPES.glob("*.toml")), ids=lambda p: p.stem)
def test_sampled_recipe(dataset, path):
    # Selección sintética con ambas clases en cada intervalo observado.
    cfg = load(SERVICE / "population.toml")
    cfg["sampling"]["train"].update(fraction=.75, seed=16)
    population = select(dataset, cfg)
    recipe = validate(load(path), dataset.columns)
    model = build(recipe, dataset, None, "sample", selection=population.info["train_hash"])
    model.fit(*grouped(*population.train))
    assert len(model.predict_proba(population.validation[0])) == 24


def test_shared_population_and_compatibility(dataset, tmp_path):
    tracker = Tracker(tmp_path / "tracking")
    cache = tmp_path / "transformed"
    profile = default_profile(dataset.name)
    profile["sampling"]["train"] = dict(strategy="grouped", fraction=.75, group_by="cliente", seed=0)
    calls = []

    def lookup(name):
        calls.append(name)
        return dataset

    first, second = train_many(tracker, [RECIPES / "logistic-onehot.toml", RECIPES / "logistic-woe.toml"],
                               cache, lookup, profile)
    assert calls == [dataset.name]
    comparison = tracker.compare(first["run"], second["run"])
    assert comparison["same_train"] and "delta_f1" in comparison
    path = tracker.candidate(second["run"])[1].parent
    trace = json.loads((path / "steps.json").read_text())["steps"]
    assert trace[0]["reused"] and trace[0]["source"] == first["run"]
    assert not cache.exists()
    profile["sampling"]["train"]["seed"] += 1
    third = train(tracker, RECIPES / "logistic-onehot.toml", cache, lookup, profile)
    comparison = tracker.compare(second["run"], third["run"])
    assert not comparison["same_train"] and "delta_f1" in comparison
    other_path = tracker.candidate(third["run"])[1].parent
    other = json.loads((other_path / "steps.json").read_text())["steps"]
    assert other[0]["key"] != trace[0]["key"]
    profile["sampling"]["validation"] = dict(strategy="stratified", fraction=.5, seed=7)
    fourth = train(tracker, RECIPES / "constant.toml", cache, lookup, profile)
    assert "delta_f1" not in tracker.compare(first["run"], fourth["run"])
    assert not cache.exists()


def test_internal_isolated(dataset, tmp_path, monkeypatch):
    tracker = Tracker(tmp_path / "tracking")
    cache = tmp_path / "cache"
    cfg = default_profile(dataset.name)
    cfg["cross_validation"] = dict(strategy="temporal", folds=2)
    read = type(dataset).read

    def only_train(self, role):
        assert role == "train"
        return read(self, role)

    monkeypatch.setattr(type(dataset), "read", only_train)
    paths = [RECIPES / "logistic-woe.toml", RECIPES / "xgboost-woe.toml"]
    runs = train_many(tracker, paths, cache, lambda name: dataset, cfg)
    assert not cache.exists()
    first, second = (r["run"] for r in runs)
    assert tracker.compare(first, second)["same_train"]
    record, candidate = tracker.candidate(second)
    assert record.data.tags["stage"] == "internal"
    assert not candidate.exists()
    with pytest.raises(ValueError, match="validación"):
        tracker.freeze(second)
    root = candidate.parent
    assert "SYN" not in (root / "population.json").read_text()
    artifacts = []
    for number in (1, 2):
        folder = root / f"fold_{number}"
        assert (folder / "metrics.json").is_file()
        assert (folder / "woe.csv").is_file()
        steps = json.loads((folder / "steps.json").read_text())["steps"]
        assert all(step["source"] == first for step in steps)
        artifacts.append(steps[0]["key"])
    assert artifacts[0] != artifacts[1]


def test_small_sample_detects_class_separation(dataset):
    population = select(dataset, load(SERVICE / "population.toml"))
    recipe = validate(load(RECIPES / "logistic-woe-classic.toml"), dataset.columns)
    model = build(recipe, dataset, None, "sample", selection=population.info["train_hash"])
    with pytest.raises(SeparationError, match="una sola clase"):
        model.fit(*grouped(*population.train))


def test_seed_independent_of_estimator(dataset, tmp_path):
    cfg = load(SERVICE / "population.toml")
    recipe = RECIPES / "logistic.toml"
    other = tmp_path / "different.toml"
    other.write_text(recipe.read_text().replace("seed = 42", "seed = 99"))
    tracker = Tracker(tmp_path / "tracking")
    runs = train_many(tracker, [recipe, other], None, lambda name: dataset, cfg)
    left, right = (tracker.client.get_run(r["run"]).data.params for r in runs)
    assert left["seed"] != right["seed"]
    assert left["train_hash"] == right["train_hash"]
    assert left["evaluation_hash"] == right["evaluation_hash"]
