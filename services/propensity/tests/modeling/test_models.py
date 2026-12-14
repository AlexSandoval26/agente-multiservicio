import numpy as np
import pytest

from contracts.recipe import load, validate
from pipelines.build import build, grouped
from shared.provenance import SERVICE


@pytest.mark.parametrize("path", sorted((SERVICE / "recipes").glob("*.toml")), ids=lambda p: p.stem)
def test_recipe(path, dataset):
    recipe = validate(load(path), dataset.columns)
    model = build(recipe, dataset, None, "synthetic")
    model.fit(*grouped(*dataset.read("train")))
    X, _, _ = dataset.read("validation")
    scores = model.predict_proba(X)[:, 1]
    assert len(scores) == len(X) and np.isfinite(scores).all()
