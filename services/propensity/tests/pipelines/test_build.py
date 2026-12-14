import numpy as np
import pytest

from contracts.recipe import load, validate
from pipelines.build import build, grouped, origins
from pipelines.cache import aligned
from shared.provenance import SERVICE


def test_branches_and_cache(dataset, tmp_path):
    X, y, keys = dataset.read("train")
    with pytest.raises(ValueError):
        aligned(X, X.iloc[::-1])
    cfg = load(SERVICE / "recipes/logistic-woe.toml")
    cfg["branches"]["base"]["columns"] = ["pago_1m"]
    cfg["branches"]["amount"] = dict(columns=["cuota_1m"], steps=["median:v1", "scale:v1"])

    def fit(run):
        pipe = build(validate(cfg, dataset.columns), dataset, tmp_path, run)
        pipe.fit(*grouped(X, y, keys))
        return pipe, origins(pipe)

    first, steps = fit("a")
    (tmp_path / steps[0]["key"] / "fit.joblib").write_bytes(b"corrupto")
    second, trace = fit("b")
    assert [s["reused"] for s in trace] == [False, True, True, True]
    np.testing.assert_array_equal(first.predict_proba(X), second.predict_proba(X))
    cfg["alpha"] = 1.
    assert [s["reused"] for s in fit("c")[1]] == [True, False, True, True]
    cfg["seed"] += 1
    assert not any(s["reused"] for s in fit("d")[1])
    dataset.manifest["outputs"]["train"]["sha256"] = "changed"
    assert not any(s["reused"] for s in fit("e")[1])


def test_isolation_and_identity(dataset, monkeypatch):
    import pandas as pd

    opened = []
    read = pd.read_csv

    def record(path, **kwargs):
        opened.append(path.name)
        return read(path, **kwargs)

    monkeypatch.setattr(pd, "read_csv", record)
    recipe = validate(load(SERVICE / "recipes/logistic-woe.toml"), dataset.columns)
    model = build(recipe, dataset, None, "synthetic")
    model.fit(*grouped(*dataset.read("train")))
    X, y, keys = dataset.read("validation")
    before = model.predict_proba(X)
    y[:] = 1 - y
    keys["ID"] = "otra"
    np.testing.assert_array_equal(model.predict_proba(X), before)
    assert opened == ["train.csv", "validation.csv"]
