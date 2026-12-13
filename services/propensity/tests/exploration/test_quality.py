"""Pruebas sintéticas de calidad global y cardinalidad de cruces."""

from collections import Counter
import hashlib

import pandas as pd
import pytest

from exploration import quality
from exploration.relationships import assess_join, candidate_keys, month


@pytest.fixture
def source(tmp_path):
    path = tmp_path / "history.csv"
    path.write_text(
        "nit_enmascarado,num_oblig_enmascarado,fecha_corte,amount,flag\n"
        "001,01,20230131,1,x\n002,02,20230131,,NULL\n"
        "001,01,20230131,1,x\n001,01,20230131,2,x\n"
        "003,03,20230230,bad, \n,04,20230131,3,x\n"
    )
    return path


def test_global_duplicates_blanks_and_lexical_types(source):
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    report, counts = quality.profile(source, {"amount": {"type": "double"}}, 2)
    assert report["rows"] == 6
    assert report["blank_counts"]["amount"] == 1
    assert report["blank_counts"]["flag"] == 1
    assert report["null_text_counts"]["flag"] == 1
    assert report["invalid_numeric_representation_counts"]["amount"] == 1
    assert report["duplicate_rows"] == {"extra_rows": 1, "groups": 1, "member_rows": 2}
    assert report["key_metrics"]["extra_rows"] == 2
    assert report["key_metrics"]["excluded_rows"] == 2
    assert report["key_metrics"]["invalid_period_rows"] == 1
    assert counts[("001", "01", "202301")] == 3
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before


def test_hash_collisions_are_verified_with_full_rows(source, monkeypatch):
    monkeypatch.setattr(quality, "row_hashes", lambda frame: pd.Series(0, index=frame.index))
    report, _ = quality.profile(source, {}, 2)
    assert report["duplicate_rows"]["extra_rows"] == 1


def test_calendar_validation():
    result = month(pd.Series(["202312", "20231231", "20230230", "202313", "20231", ""]))
    assert result.iloc[:2].tolist() == ["202312", "202312"]
    assert result.iloc[2:].isna().all()


def test_join_expansion_missing_keys_and_previous_month():
    left, _ = candidate_keys(pd.DataFrame({
        "nit_enmascarado": ["a", "a", "b", ""],
        "num_oblig_enmascarado": ["x", "x", "y", "z"],
        "fecha_var_rpta_alt": ["202302"] * 4,
    }, dtype="string"))
    counts = Counter({("a", "x", "202301"): 3, ("", "z", "202301"): 2})
    result = assess_join(left, counts, left.columns.tolist(), lag=1)
    assert result["coverage"] == 0.5
    assert result["invalid_left_keys"] == 1
    assert result["inner_join_rows"] == 6
    assert result["left_join_rows"] == 8
    assert result["matched_cardinality"] == "muchos:muchos"
    assert assess_join(left, counts, left.columns.tolist(), lag=0)["matched_left_rows"] == 0


def test_quality_pipeline(tmp_path):
    (tmp_path / "base.csv").write_text(
        "nit_enmascarado,num_oblig_enmascarado,fecha_var_rpta_alt\na,x,202302\nb,y,202302\n"
    )
    (tmp_path / "history.csv").write_text(
        "nit_enmascarado,num_oblig_enmascarado,fecha_corte\na,x,20230131\na,x,20230131\n"
    )
    frame = pd.DataFrame({"name": ["nit_enmascarado"], "type": ["string"], "comment": ["Cliente sintético"]})
    frame.to_excel(tmp_path / "Metadata.xlsx", sheet_name="base", index=False)
    report = quality.quality(tmp_path, chunk_size=1)
    assert report["summary"]["csv_files"] == 2
    assert report["summary"]["tables_with_duplicate_rows"] == 1
    assert report["summary"]["join_checks"] == 2
    assert report["summary"]["joins_with_expansion"] == 1
    assert "Filas adicionales" in quality.markdown(report)
