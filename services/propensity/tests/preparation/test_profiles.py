import pandas as pd
import pytest

from preparation.profiles import AVAILABLE, RATIO, TENURE, attach, coverage, prepare_profiles, snapshot
from shared.schema import CLIENT, PERIOD


def record(month, identifier="01", **changes):
    base = {CLIENT: identifier, "year": "2023", "month": str(month), "ingestion_day": "20",
            "f_vinc": "20220102", "f_ult_mantenimiento": "20230101", "total_ing": "100",
            "egresos_mes": "10", "segm": "A", "tipo_cli": "B"}
    return base | changes


def test_history_alignment_and_current_month():
    raw = pd.DataFrame([record(7), record(9, egresos_mes="0"), record(10, egresos_mes="200"),
                        record(11), record(9, "02", total_ing="0"), record(7, "02"),
                        record(7, "03", f_vinc="20231001")])
    keys = pd.DataFrame({"ID": ["01#a#b", "02#a#b", "01#b#c", "03#d#e"], PERIOD: ["202310"] * 4},
                        index=[9, 3, 1, 6])
    history, quality = prepare_profiles(raw)
    assert quality["invalid"] == 1
    before = snapshot(history, "202310")
    after = snapshot(prepare_profiles(raw.iloc[[6, 5, 4, 1, 0]])[0], "202310")
    pd.testing.assert_frame_equal(before.sort_index(), after.sort_index())
    frame = attach(keys, {"202310": before})
    assert frame.index.equals(keys.index)
    assert frame[AVAILABLE].tolist() == [1, 1, 1, 0]
    assert frame.loc[9, RATIO] == frame.loc[1, RATIO] == 0
    assert pd.isna(frame.loc[3, RATIO]) and frame.loc[9, TENURE] == 20
    rows, customers = coverage(keys, frame, "synthetic")
    assert rows[RATIO] == dict(observed=2, missing_in_profile=1)
    assert rows["absent"] == 1 and customers["total"] == 3
    assert snapshot(history, "202311").loc["01", RATIO] == 2


def test_duplicate_and_expired():
    raw = pd.DataFrame([record(1), record(1), record(5), record(5, total_ing="200")])
    history, quality = prepare_profiles(raw)
    assert quality["conflicting"] == 2 and quality["repeated"] == 1
    assert snapshot(history, "202307").loc["01", "lag"] == 6
    assert snapshot(history, "202308").empty
    with pytest.raises(ValueError):
        prepare_profiles(pd.DataFrame([record(2, ingestion_day="31")]))
