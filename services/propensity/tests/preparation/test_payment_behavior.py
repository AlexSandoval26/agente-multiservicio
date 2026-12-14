from collections import Counter

import numpy as np
import pandas as pd
import pytest

from preparation.features import DUE, PAYMENT
from preparation.payment_behavior import (CHANGE, FULL, OTHER, PARTIAL, SPREAD, STREAK,
                                          behavior, calculate, index_month)
from shared.schema import PERIOD


def test_windows():
    n = np.nan
    inputs = pd.DataFrame([[.5, 0, n, 1, 2, .5], [1, .25, 2, 0, 3, 1],
                           [n] * 6, [0, n, n, n, n, n], [.25] * 6])
    result = calculate(inputs)
    assert result.support.tolist() == [5, 6, 0, 1, 6]
    assert result[FULL][0] == result[PARTIAL][0] == .4
    assert result.zero[0] == 1
    assert result.censored.tolist() == [True, False, False, True, True]
    np.testing.assert_allclose(result[STREAK], [2, 0, n, 1, 6], equal_nan=True)
    assert result[CHANGE][0] == -.25
    assert result[SPREAD][0] == .5
    assert pd.isna(result.loc[3, SPREAD]) and pd.isna(result.loc[3, CHANGE])
    assert result.loc[2, [FULL, PARTIAL, CHANGE]].isna().all()


def test_other_obligations_and_cutoff():
    block = pd.DataFrame({"client": list("aaabbcccdd"), "pair": ["a#1", "a#2", "a#3", "b#1", "b#2",
                          "c#1", "c#2", "c#2", "d#1", "d#2"],
                          PAYMENT: [5, 10, 12, -1, 0, 0, 12, 12, 0, 2],
                          DUE: [10, 10, 10, 10, 0, 10, 10, 10, 12, np.nan]})
    keys = pd.DataFrame({"ID": ["a#x#1", "a#y#1", "a#x#2", "b#z#1", "c#x#1", "d#x#1", "e#x#1"],
                         PERIOD: ["202310"] * 7}, index=[7, 3, 1, 4, 2, 8, 9])
    stats = Counter()
    months = {pd.Period("2023-09"): index_month(block, stats)}
    result = behavior(keys, months)
    assert result.index.equals(keys.index)
    np.testing.assert_allclose(result[OTHER].iloc[:3], [1, 1, .5])
    assert result.other_support.tolist() == [2, 2, 2, 0, 0, 0, 0]
    months[pd.Period("2023-08")] = months[pd.Period("2023-09")]
    assert behavior(keys, months)["cantidad_otras_obligaciones_6m"].tolist() == [2, 2, 2, 0, 0, 0, 0]
    months.pop(pd.Period("2023-08"))
    assert result.other_seen.tolist() == [2, 2, 2, 1, 1, 1, 0]
    assert stats["ambiguous_rows"] == 2
    assert result.loc[4, "support"] == 0
    for m in ("2023-03", "2023-10", "2023-11"):
        months[pd.Period(m)] = months[pd.Period("2023-09")]
    pd.testing.assert_frame_equal(result, behavior(keys, months))
