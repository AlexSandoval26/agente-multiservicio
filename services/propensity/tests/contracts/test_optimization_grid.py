import pytest

from contracts import optimization as opt
from pipelines.cache import digest


def test_grid(monkeypatch):
    cfg = opt.settings()
    for algo in opt.LEVEL:
        base = dict(model=algo + ":v1", recipe="test:v1")
        variants = list(opt.variants(base, cfg))
        assert len({digest(v["params"]) for v in variants}) == 6
        assert len({v["recipe"] for v in variants}) == 6
        assert all(opt.LEVEL[algo] in v["params"] for v in variants)
    monkeypatch.setattr(opt, "load", lambda _: cfg)
    cfg["budget"] += 1
    with pytest.raises(ValueError):
        opt.settings()
    cfg["budget"] -= 1
    cfg["grid"]["catboost"]["complexity"] = [4, 4]
    with pytest.raises(ValueError):
        opt.settings()
