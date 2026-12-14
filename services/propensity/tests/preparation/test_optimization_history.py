import numpy as np
import pandas as pd
import pytest

from preparation.optimization import FIELDS, previous
from shared.schema import PERIOD


@pytest.mark.parametrize("month", ["202308", "202309", "202310", "202311"])
@pytest.mark.parametrize("role", ["development", "history"])
def test_cutoff(role, month):
    keys = pd.DataFrame({PERIOD: [month]*2, "ID": ["A#B#1", "A#B#2"]}, index=[2, 1])
    ids = keys.ID if role == "development" else ["A#1", "A#2"]
    periods = pd.period_range("2023-07", "2023-12", freq="M").strftime("%Y%m")
    raw = pd.MultiIndex.from_product([periods, ids], names=["month", "key"]).to_frame(index=False)
    for field in FIELDS[role]:
        raw[field] = np.arange(len(raw))
    before = previous(keys, raw, role)
    raw.loc[raw.month >= month, FIELDS[role]] = -999
    after = previous(keys, raw, role)
    pd.testing.assert_frame_equal(before, after)
    assert before.iloc[1, 0] == before.iloc[0, 0] + 1
    # Aplicar un mismo modelo fijo a las dos matrices, sin reajustar.
    def probability(frame):
        return 1 / (1 + np.exp(-frame.mean(axis=1)))
    np.testing.assert_array_equal(probability(before), probability(after))
