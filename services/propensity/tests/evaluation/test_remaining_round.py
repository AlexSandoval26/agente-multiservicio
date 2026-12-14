import numpy as np
import pandas as pd

from evaluation.remaining_round import recipe
from preparation.remaining import GESTION, MORA, align
from shared.schema import PERIOD
from transformations.features import Bins, WoE


def test_lags_preserve_missing_and_exclude_target_month():
    fields = MORA + GESTION
    history = pd.DataFrame({"key": ["a#b#c"] * 4, "month": ["202308", "202309", "202310", "202311"],
                            **{name: [0., 20., 40., 700.] for name in fields}})
    keys = pd.DataFrame({"ID": ["a#b#c", "a#b#c", "a#d#c"], PERIOD: ["202311", "202308", "202311"]},
                        index=[8, 3, 2])
    actual = align(keys, "development", history, fields, [])
    assert actual.index.equals(keys.index)
    assert actual.loc[8, "development_dias_mora_fin"] == 40.
    assert actual.loc[8, "development_dias_mora_fin_media3"] == 20.
    assert actual.loc[8, "development_dias_mora_fin_cambio3"] == 30.
    assert actual.loc[[2, 3]].isna().all().all()


def test_categorical_woe_reserves_missing_and_unseen():
    train = pd.DataFrame({"segmento": pd.Series(["X", "Y", "Y", None, "X", "Y"], dtype="string")})
    valid = pd.DataFrame({"segmento": pd.Series(["Y", "Z", None], dtype="string")})
    bins = Bins().fit(train)
    coded = bins.transform(valid)
    assert coded.segmento.tolist() == [3, 4, 0]
    assert bins.rules_["segmento"]["levels"] == ["X", "Y"]
    woe = WoE(2, .5, missing_strategy="neutral").fit(bins.transform(train), pd.Series([1, 0, 0, 1, 1, 1]))
    scores = woe.transform(coded).segmento
    assert scores[0] != 0
    np.testing.assert_array_equal(scores.iloc[1:], [0., 0.])


def test_identity_and_woe_do_not_mutate_control():
    base = dict(recipe="control:v1", branches={"base": dict(columns=["pago"], steps=["identity:v1"])})
    types = {"saldo": "numeric", "producto": "categorical"}
    config = recipe(base, 42, [("saldo", "native"), ("producto", "woe")], types)
    assert config["branches"]["woe"]["columns"] == ["producto"]
    assert config["branches"]["numerico"]["columns"] == ["saldo"]
    assert list(base["branches"]) == ["base"]
