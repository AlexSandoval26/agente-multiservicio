import pytest

from contracts.recipe import load, validate
from shared.provenance import SERVICE


@pytest.mark.parametrize("change", [
    dict(steps=["woe:v1"]), dict(steps=["identity:v1"]), dict(steps=["bins:v2"]),
    dict(columns=["ID"]), dict(columns=["x", "x"]), dict(source="base"),
])
def test_bad_branch(change):
    cfg = load(SERVICE / "recipes/logistic.toml")
    cfg["branches"]["base"].update(change)
    with pytest.raises(ValueError, match="base"):
        validate(cfg, ["x"])


def test_unknown_parameter():
    cfg = load(SERVICE / "recipes/logistic.toml")
    cfg["params"] = {"strength": 9}
    with pytest.raises(ValueError, match="strength"):
        validate(cfg, ["x"])


@pytest.mark.parametrize("strategy,alpha", [("classic", .5), ("smoothed", 0), ("other", 1)])
def test_invalid_woe_strategy(strategy, alpha):
    cfg = load(SERVICE / "recipes/logistic-woe-classic.toml")
    cfg.update(strategy=strategy, alpha=alpha)
    with pytest.raises(ValueError, match="WoE"):
        validate(cfg, ["x"])
