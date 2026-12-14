from runpy import run_path

import numpy as np
import pandas as pd

from preparation.features import DUE, PAYMENT
from shared.provenance import SERVICE
from shared.schema import PERIOD

prep = run_path(str(SERVICE / "src/preparation/dynamics"))


def test_temporal_exclusion_and_missing():
    m = pd.Period("202311", freq="M")
    keys = pd.DataFrame({"ID": ["a#b#1", "a#c#2", "b#c#3"]})
    block = pd.DataFrame({DUE: [10., 30., 10.], PAYMENT: [10., 0., 0.],
                          "other_"+DUE: [30., 10., 0.], "other_"+PAYMENT: [0., 10., 0.],
                          "ratio": [1., 0., 0.]}, index=["a#1", "a#2", "b#3"])
    months = {m-1: block, m-4: block, m: block, m+1: block}
    past = pd.DataFrame({"ID": ["a#b#1"]*3, PERIOD: ["202309", "202311", "202312"],
                         "known": True, "accepted": True, "interest": False, "rejected": False})
    first = prep["at_month"](keys, m, months, past)
    assert first.prioridad.iloc[:2].tolist() == [1., -1.]
    assert first.peso_cuota.iloc[:2].tolist() == [.25, .75]
    assert np.isnan(first.prioridad.iloc[2])
    assert first.recuperaciones.isna().all()
    assert first.accepted_pago_2.iloc[0] == 1.
    assert first.esfuerzo.iloc[1] == 0.
    for month in (m, m+1):
        months[month] = block.assign(ratio=27.)
    past.loc[1:, "accepted"] = False
    pd.testing.assert_frame_equal(first, prep["at_month"](keys, m, months, past))


def test_excludes_own_obligation_and_duplicate(tmp_path):
    from preparation.features import CUTOFF, FIRST, LAST
    from shared.schema import CLIENT, OBLIGATION

    raw = pd.DataFrame({CLIENT: "x", OBLIGATION: ["a", "b", "c", "c"],
                        CUTOFF: "202310", FIRST: "20231001", LAST: "20231001",
                        DUE: [10, 20, 30, 30], PAYMENT: [5, 20, 30, 30]})
    path = tmp_path / "history.csv"
    raw.to_csv(path, index=False)
    october = prep["history"](path)[pd.Period("202310", freq="M")]
    assert set(october.index) == {"x#a", "x#b"}
    assert october.loc["x#a", "other_"+PAYMENT] == 20
    assert october.loc["x#b", "other_"+DUE] == 10
