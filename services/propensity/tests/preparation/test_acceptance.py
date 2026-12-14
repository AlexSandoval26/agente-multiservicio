import numpy as np
import pandas as pd
import pytest

from evaluation.acceptance_audit import transitions
from preparation.acceptance import (ACCEPT, APPLIED, CODES, CROSS, DELAY, INTEREST, LAST, MONTHS,
                                    RATE, REJECT, classify, history)
from shared.schema import CLIENT, EVENT, OBLIGATION, ORIGINAL, PERIOD, TARGET


def test_events():
    raw = pd.DataFrame({CLIENT: list("aaaaabbc"), ORIGINAL: list("12211235"), OBLIGATION: list("12341235"),
                        PERIOD: ["202308"] * 3 + ["202309", "202310", "202308", "202310", "202308"],
                        EVENT: [CODES[i] for i in [1, 2, 3, 3, 0, 4, 2, 2]], TARGET: [1, 1, 0, 0, 1, 0, 1, 1]})
    data = classify(raw)
    keys = pd.DataFrame({"ID": ["a#1#1", "a#1#4", "b#3#3", "c#5#5", "d#1#1", "a#1#1"],
                         PERIOD: ["202310", "202309", "202310", "202310", "202310", "202308"]},
                        index=[5, 3, 1, 0, 2, 4])
    x = history(keys, data)
    assert x.index.equals(keys.index)
    assert x.loc[5, [ACCEPT, MONTHS, RATE, LAST, INTEREST, REJECT, APPLIED, CROSS, DELAY]].tolist() == [
        1, 2, .5, 2, 1, 1, 0, 0, 1]
    assert x.loc[3, CROSS] == x.loc[3, "original"] == 1 and np.isnan(x.loc[3, DELAY])
    assert x.loc[1, MONTHS] == 0 and np.isnan(x.loc[1, ACCEPT])
    assert x.loc[0, ACCEPT] == 0 and np.isnan(x.loc[0, LAST])
    assert x.loc[[2, 4]].isna().all().all()
    pd.testing.assert_frame_equal(x, history(keys, data[data[PERIOD].lt("202310")]))
    changed = data[data[PERIOD].lt("202309")]
    assert history(keys.loc[[5]], changed).loc[5, DELAY] == x.loc[5, DELAY]
    rows = transitions(keys.loc[[1, 5]], pd.Series({1: 1, 5: 1}), x, data)
    assert sum(r["accepted"] for r in rows if r["field"] == ACCEPT) == 1
    assert sum(r["positives"] for r in rows if r["field"] == ACCEPT) == 2
    with pytest.raises(ValueError):
        classify(raw.assign(**{EVENT: "desconocido"}))
