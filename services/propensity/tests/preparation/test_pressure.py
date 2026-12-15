from runpy import run_path

import numpy as np
import pandas as pd
import pytest

from preparation.features import DUE, PAYMENT
from preparation.profiles import DATE
from shared.provenance import SERVICE
from shared.schema import CLIENT

pressure = run_path(str(SERVICE / "src/preparation/pressure"))
v3 = run_path(str(SERVICE / "src/v3"))


def build(future, income=3000):
    month = pd.Period("2023-11", freq="M")
    group = pd.DataFrame({"ID": ["a#1#1", "a#2#2"]})
    series, totals = {}, {}
    for lag, due, paid in [(1, 1600, 1100), (2, 900, 900), (4, 900, 900), (0, future, 0), (-1, future, 0)]:
        series[month-lag] = pd.DataFrame({DUE: [due, 500], PAYMENT: [paid, np.nan]}, index=["a#1", "a#2"])
        totals[month-lag] = pd.DataFrame({"total": [due+500], "count": [2], "short": [float(paid < due)]},
                                         index=["a"])
    profiles = pd.DataFrame({DATE: pd.to_datetime(["2023-10-31", "2023-11-30"]), CLIENT: ["a", "a"],
                             "total_ing": [str(income), str(future)], "egresos_mes": ["500", str(future)]})
    dev = pd.DataFrame({"development_"+k: [10, 20] for k in
                        ("vlr_vencido", "saldo_capital", "dias_mora_fin_cambio3")})
    return pressure["month_frame"](group, month, series, totals, profiles, dev)


def test_historical_pressure():
    x = build(100)
    pd.testing.assert_frame_equal(x, build(9999))
    assert x.crecimiento.iloc[0] == pytest.approx(1600/900)
    assert x.carga.iloc[0] == pytest.approx(1600/3000)
    assert x.carga_total.eq(.7).all()
    assert x.carga_otras.iloc[0] == pytest.approx(500/3000)
    assert x.paga_mas_cubre_menos.iloc[0] == 1
    assert pd.isna(x.paga_mas_cubre_menos.iloc[1])
    assert x.salto.isna().all()


def test_invalid_income_preserves_history():
    x = build(100, 0)
    assert x.carga.isna().all() and x.margen.isna().all()
    assert x.crecimiento.notna().all()


def test_ambiguous_and_multiple_obligations(tmp_path):
    from preparation.features import CUTOFF, FIRST, LAST
    from shared.schema import OBLIGATION
    path = tmp_path / "cuotas.csv"
    pd.DataFrame({CLIENT: ["a"]*4, OBLIGATION: ["1", "1", "2", "3"], CUTOFF: ["202310"]*4,
                  DUE: [100, 200, 300, 400], PAYMENT: [0]*4, FIRST: [""]*4, LAST: [""]*4}).to_csv(path, index=False)
    series, totals = pressure["history"](path)
    month = pd.Period("2023-10", freq="M")
    assert "a#1" not in series[month].index
    assert totals[month].loc["a", "total"] == 700
    assert totals[month].loc["a", "short"] == 1


def test_v3_history_includes_december(tmp_path):
    from preparation.features import CUTOFF, FIRST, LAST
    from shared.schema import OBLIGATION
    path = tmp_path / "cuotas.csv"
    pd.DataFrame({CLIENT: ["a"], OBLIGATION: ["1"], CUTOFF: ["202312"],
                  DUE: [100], PAYMENT: [50], FIRST: [""], LAST: [""]}).to_csv(path, index=False)
    series, totals = v3["history"](path)
    month = pd.Period("2023-12", freq="M")
    assert month in series and month in totals
    assert series[month].loc["a#1", DUE] == 100
