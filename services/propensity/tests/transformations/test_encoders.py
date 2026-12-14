import numpy as np
import pandas as pd
import pytest

from transformations.features import Bins, WoE, log_amounts


def test_bins():
    train = pd.DataFrame({"meses_a": [1., 2.], "pago_1m": [1., 10.]})
    target = pd.DataFrame({"meses_a": [0., np.nan, 4.], "pago_1m": [-1., 0., 50.]})
    result = Bins().fit(train).transform(target)
    assert list(result.meses_a) == [1, 0, 4]
    assert result.pago_1m.nunique() == 3
    assert list(log_amounts(target).pago_1m) == [-1., 0., np.log1p(50)]


def test_cross_fit_excludes_all_rows_for_client():
    idx = pd.MultiIndex.from_arrays([range(12), np.repeat(range(6), 2)], names=["row", "group"])
    x = pd.DataFrame({"a": [1, 2] * 6}, index=idx)
    y = pd.Series([1, 0] * 6, index=idx)
    encoder = WoE(3, .5)
    before = encoder.fit_transform(x, y)
    y.iloc[:2] = 1 - y.iloc[:2]
    after = encoder.fit_transform(x, y)
    pd.testing.assert_frame_equal(before.iloc[:2], after.iloc[:2])
    assert not before.equals(after)
    assert np.isfinite(before.values).all()
    assert encoder.transform(pd.DataFrame({"a": [9]})).iloc[0, 0] == 0
    with pytest.raises(ValueError, match="clases"):
        encoder.fit(x, y * 0)


@pytest.mark.parametrize("strategy,alpha", [("classic", 0), ("smoothed", .5)])
def test_full_map_with_unseen_category(strategy, alpha):
    X = pd.DataFrame({"a": [1, 1, 1, 2, 2, 2]})
    y = pd.Series([1, 1, 0, 1, 0, 0])
    model = WoE(None, alpha, strategy)
    encoded = model.fit_transform(X, y)
    weight = np.log((2 + alpha) / (1 + alpha))
    np.testing.assert_allclose(encoded.a, [weight] * 3 + [-weight] * 3)
    target = pd.DataFrame({"a": [2, 1, 9]})
    np.testing.assert_allclose(model.transform(target).a, [-weight, weight, 0])
    assert model.tables_["train"]["a"].iv_raw.sum() == pytest.approx(2 / 3 * np.log(2))


def test_smoothed_separation_and_empty_bins():
    from transformations.woe_report import rows

    bins = Bins()
    X = bins.fit_transform(pd.DataFrame({"meses_a": [1, 2]}))
    model = WoE(None, .5, "smoothed").fit(X, pd.Series([0, 1]))
    table = pd.DataFrame(rows("base", bins.rules_, model))
    assert table.iv_raw.isna().all()
    assert np.isfinite(table.loc[table.status == "separación", "iv_applied"]).all()
    assert table.loc[table.status == "sin soporte", "woe"].eq(0).all()
