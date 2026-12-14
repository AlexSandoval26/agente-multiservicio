import json

import numpy as np
import pytest

from contracts.population import GROUP_FOLDS, default_profile
from sampling.population import select
from sampling.selection import clients
from shared.schema import PERIOD


@pytest.mark.parametrize("strategy", ["kfold", "stratified_kfold", *GROUP_FOLDS, "temporal"])
def test_folds(strategy, dataset, monkeypatch):
    cfg = default_profile(dataset.name)
    cv = {"strategy": strategy, "folds": 2}
    if strategy != "temporal":
        cv["seed"] = 3
    if strategy in GROUP_FOLDS:
        cv["group_by"] = "cliente"
    cfg["cross_validation"] = cv
    original = type(dataset).read

    def protected(self, role):
        assert role == "train"
        return original(self, role)

    monkeypatch.setattr(type(dataset), "read", protected)
    population = select(dataset, cfg)
    assert select(dataset, cfg).info == population.info
    assert "SYN" not in json.dumps(population.info)
    assert population.validation is None and not population.persistent
    seen = []
    for (fit, valid), (a, b) in zip(population.pairs(), population.folds, strict=True):
        assert not set(a) & set(b)
        seen.extend(b)
        if strategy in GROUP_FOLDS:
            assert not set(clients(fit[2])) & set(clients(valid[2]))
        if strategy == "temporal":
            assert fit[2][PERIOD].max() < valid[2][PERIOD].min()
    assert len(seen) == len(np.unique(seen)) == (48 if strategy == "temporal" else 72)


def test_insufficient_clients(dataset):
    cfg = default_profile(dataset.name)
    cfg["cross_validation"] = dict(strategy="group_kfold", folds=25, seed=1, group_by="cliente")
    with pytest.raises(ValueError, match="Clientes"):
        select(dataset, cfg)
