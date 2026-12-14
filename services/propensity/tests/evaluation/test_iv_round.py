from types import SimpleNamespace

import numpy as np
import pandas as pd

from evaluation.iv_round import summarize, switches
from shared.schema import PERIOD


def test_monthly_map_uses_training_levels():
    train = pd.DataFrame({"product": pd.Series(["a", "b", "a", "b", "a", None], dtype="string"),
                          "value": [0., 1., 0., 1., 1., np.nan]})
    validation = pd.DataFrame({"product": pd.Series(["new", None, "b"], dtype="string"),
                               "value": [2., 0., 1.]})
    y = pd.Series([0, 1, 0, 0, 1, 1])
    data = SimpleNamespace(train=(train, y, pd.DataFrame({PERIOD: ["202310"] * 6})))
    data.validation = validation, pd.Series([1, 0, 1]), pd.DataFrame({PERIOD: ["202311"] * 3})
    rows, monthly, bins, pairs = summarize(data, list(train), set(train))
    assert all(row["interval"] != "'new'" for row in bins)
    assert monthly[1]["unseen"] == 1
    assert pairs[0]["both_observed"] == 5
    for i, row in enumerate(rows):
        np.testing.assert_allclose(row["iv_train"], monthly[i*2]["iv"])
    data.validation = validation, pd.Series([0, 1, 0]), data.validation[2]
    assert summarize(data, list(train), set(train))[0] == rows


def test_switch_preserves_control():
    cfg = {"branches": {"woe": {"columns": ["a"]}, "numerico": {"columns": ["b"]}}}
    changed = switches(cfg, {"a": "c"}, ["d"], {"d": "numeric"})
    assert changed["woe"]["columns"] == ["c"]
    assert changed["numerico"]["columns"] == ["b", "d"]
    assert cfg["branches"]["numerico"]["columns"] == ["b"]
