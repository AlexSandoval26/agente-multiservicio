from collections import Counter

import pandas as pd
import pytest

from preparation.features import DUE, HISTORY, PAYMENT, clean_months, monthly_features, read_history


def test_calendar_windows_ignore_current_future_and_seventh_month(tmp_path):
    path = tmp_path / "history.csv"
    rows = [
        ("202306", 900, 900), ("202307", 40, 12), ("202310", 70, 30),
        ("202311", 80, 0), ("202312", 100, 150), ("202401", 900, 900), ("202402", 900, 900),
    ]
    pd.DataFrame([["01", "X", month, due, pay, month + "01", month + "02.0"]
                  for month, due, pay in rows], columns=HISTORY).to_csv(path, index=False)
    history, _ = read_history(path, pd.Index(["01#X"]), 2)
    features = monthly_features(pd.Series([0, 1], index=[3, 9]), "202401", history)
    assert features.loc[3].to_dict() == pytest.approx({
        "cuota_1m": 100, "pago_1m": 150, "pago_relativo_1m": 1.5,
        "cambio_cuota_1m": 20, "cambio_pago_3m": 120,
        "meses_pago_observado_3m": 3, "pago_medio_3m": 60,
        "frecuencia_pago_positivo_3m": 2 / 3, "cuota_media_3m": 250 / 3,
        "meses_pago_observado_6m": 4, "pago_medio_6m": 48,
        "frecuencia_pago_positivo_6m": 3 / 4, "cuota_media_6m": 290 / 4,
        "meses_desde_pago_positivo_6m": 1,
    })
    assert features.loc[9, "meses_pago_observado_6m"] == 0
    assert features.loc[9].isna().sum() == 12


def test_ambiguous_month_across_chunks_and_zero_due(tmp_path):
    path = tmp_path / "history.csv"
    pd.DataFrame([
        ["A", "1", "202311", 1, 44, "20231105", "20231105"],
        ["A", "1", "202310", 2, 5, "20231005", "20231005"],
        ["A", "1", "202312", 0, 0, "None", ""],
        ["A", "1", "20231130", 1, 22, "20231106", "20231106"],
    ], columns=HISTORY).to_csv(path, index=False)
    history, stats = read_history(path, pd.Index(["A#1"]), 2)
    assert (stats["ambiguous_keys"], stats["ambiguous_rows"]) == (1, 2)
    row = monthly_features(pd.Series([0]), "202401", history).iloc[0]
    assert row["pago_1m"] == 0
    assert pd.isna(row["pago_relativo_1m"]) and pd.isna(row["cambio_cuota_1m"])
    assert row["meses_pago_observado_3m"] == 2
    assert row["pago_medio_3m"] == 2.5
    assert row["meses_desde_pago_positivo_6m"] == 3


def test_payment_dates_and_invalid_amounts():
    frame = pd.DataFrame([
        ["A", "1", "20231215", 30, 2, "20231201", "20231216"],
        ["A", "2", "20231231", 30, 2, "20231231", "20240101"],
        ["A", "3", "202312", 30, 2, "20231202", "20231201"],
        ["A", "4", "202312", 30, 2, "None", "None"],
        ["A", "5", "202312", 30, 2, "20231231", "20231232"],
        ["A", "6", "202312", "inf", "bad", "20231231", "20231231"],
    ], columns=HISTORY, dtype="string")
    frame["pair"] = range(len(frame))
    stats = Counter()
    cleaned = clean_months(frame, stats)
    assert stats["late_dates"] == 2
    assert cleaned[PAYMENT].isna().all()
    assert cleaned[DUE].eq(30).sum() == 5
    assert pd.isna(cleaned[DUE].iloc[-1])
    frame.loc[0, "fecha_corte"] = "202313"
    with pytest.raises(ValueError, match="corte"):
        clean_months(frame, Counter())
