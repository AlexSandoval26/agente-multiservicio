import numpy as np
import pandas as pd
import pytest

from transformations.features import WoE
from transformations.woe_report import rows


@pytest.mark.parametrize("policy", ["observed", "smoothed", "neutral"])
def test_missing_policy_and_exclusion(policy):
    idx = pd.MultiIndex.from_arrays([range(12), np.repeat(range(6), 2)], names=["row", "group"])
    frame = pd.DataFrame({"signal": [0, 1] * 6}, index=idx)
    target = pd.Series([1, 0] * 6, index=idx)
    encoder = WoE(3, .5, missing_strategy=policy)
    before = encoder.fit_transform(frame, target)
    calculated = np.log(6.5 / .5)
    missing = {"observed": calculated, "smoothed": calculated / 2, "neutral": 0}[policy]
    np.testing.assert_allclose(encoder.transform(pd.DataFrame({"signal": [0, 1, 9]})).signal,
                               [missing, -calculated, 0.])
    item = next(rows("profile", {"signal": {"labels": ["Sin dato", "Cero"]}}, encoder))
    assert item["reference_rate"] == .5 and item["k"] == 6 and item["rate"] == 1
    assert item["woe_calculated"] == pytest.approx(calculated)
    assert item["woe"] == pytest.approx(missing)
    target.iloc[:2] = 1 - target.iloc[:2]
    after = encoder.fit_transform(frame, target)
    pd.testing.assert_frame_equal(before.iloc[:2], after.iloc[:2])
    assert encoder.fit(frame * 0, target).transform(frame).eq(0).all().all()
