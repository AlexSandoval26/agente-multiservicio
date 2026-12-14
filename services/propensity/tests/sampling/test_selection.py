import json
import sys

import numpy as np
import pandas as pd
import pytest

import experiment
from contracts.population import GROUP_SAMPLERS, default_profile
from sampling.population import select
from sampling.selection import Sampler, clients
from shared.provenance import SERVICE
from shared.schema import PERIOD


@pytest.mark.parametrize("strategy", ["full", "random", "stratified", *GROUP_SAMPLERS])
def test_reproducible_rows(strategy):
    keys = pd.DataFrame({"ID": [f"0{i}#A#{j}" for i in range(6) for j in range(2)] * 2,
                         PERIOD: ["202308"] * 12 + ["202309"] * 12})
    labels = pd.Series([0, 1, 1, 1, 0, 0] * 4)
    sampler = Sampler(dict(strategy=strategy, fraction=.5, seed=0))
    pos = sampler.positions(keys, labels)
    assert np.all(np.diff(pos) > 0)
    assert len(pos) == (24 if strategy == "full" else 12)
    shuffled = keys.sample(frac=1., random_state=2)
    other = sampler.positions(shuffled, labels.loc[shuffled.index])
    assert set(shuffled.iloc[other].index) == set(pos)
    if strategy in GROUP_SAMPLERS:
        groups = clients(keys.iloc[pos])
        assert groups.nunique() == 3 and groups.value_counts().eq(4).all()
    if strategy.startswith("stratified"):
        assert labels.iloc[pos].mean() == .5


def test_role_selection_and_summary(dataset):
    cfg = default_profile(dataset.name)
    cfg["split"]["train"] = ["202308", "202310"]
    cfg["sampling"]["validation"] = dict(strategy="stratified", seed=5, fraction=.5)
    population = select(dataset, cfg)
    assert len(population.train[0]) == 48 and not population.persistent
    report = population.info["validation"]
    assert report["row_fraction"] == .5 and report["rate_change"] == 0
    assert set(population.info["train"]["months"]) == {"202308", "202310"}
    assert len(population.validation[0]) == 12
    assert "SYN" not in json.dumps(population.info)
    cfg["sampling"]["train"] = dict(strategy="random", seed=1, fraction=.0001)
    with pytest.raises(ValueError, match="vacía"):
        select(dataset, cfg)


def test_preview(dataset, monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(experiment, "resolve", lambda name: dataset)
    before = {f: f.stat().st_mtime_ns for f in tmp_path.rglob("*")}
    monkeypatch.setattr(sys, "argv", ["experiment", "preview", str(SERVICE / "population.toml")])
    experiment.main()
    info = json.loads(capsys.readouterr().out)
    assert info["train"]["after"]["clients"] == 5
    assert info["train"]["after"]["rows"] == 15
    assert info["validation"]["after"]["rows"] == 24
    assert "test" not in info and "oot" not in info
    assert before == {f: f.stat().st_mtime_ns for f in tmp_path.rglob("*")}


def test_only_one_source_partition_needed(dataset, monkeypatch):
    cfg = default_profile(dataset.name)
    cfg["split"].update(train=["202308"], validation=["202309", "202310"])
    reads = []
    original = type(dataset).read

    def record(self, role):
        reads.append(role)
        return original(self, role)

    monkeypatch.setattr(type(dataset), "read", record)
    population = select(dataset, cfg)
    assert reads == ["train"]
    assert len(population.validation[0]) == 48


def test_missing_month_after_sampling(dataset):
    from sampling.population import summary, take

    before = dataset.read("train")
    after = take(before, np.flatnonzero(before[2][PERIOD] == "202308"))
    empty = summary(before, after)["months"]["202309"]
    assert empty["row_fraction"] == 0
    assert empty["after"]["rate"] is None


def test_validate_with_profile(dataset, monkeypatch, capsys):
    monkeypatch.setattr(experiment, "resolve", lambda name: dataset)
    path = SERVICE / "recipes/logistic.toml"
    monkeypatch.setattr(sys, "argv", ["experiment", "validate", str(path),
                                     "--population", str(SERVICE / "population.toml")])
    experiment.main()
    output = json.loads(capsys.readouterr().out)
    assert output["recipe"]["recipe"] == "logistic:v1"
    assert output["population"]["profile"]["dataset"] == dataset.name
