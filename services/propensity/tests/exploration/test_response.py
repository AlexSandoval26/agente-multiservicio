import pytest

from exploration.response import response
from shared.schema import EVENT, PERIOD


def test_literal_labels_and_monthly_totals(tmp_path):
    path = tmp_path / "train.csv"
    path.write_text("fecha_var_rpta_alt,var_rpta_alt,tipo_var_rpta_alt,producto\n"
                    "202312,1,c_uno_tipo_3,A\n202401,0,e_cero_tipo_2,A\n"
                    "202312,1,a_uno_tipo_1,B\n202413,,otro,NULL\n202401,01,otro,B\n")
    result = response(path, {}, 1)
    assert result == response(path, {}, 10)
    assert result["balance"] == {"rows": 5, "one": 2, "zero": 1, "outside_domain": 2, "one_rate": 2/3}
    assert result["review"] == {"interest_with_one": 1, "unknown_offer_with_zero": 1}
    assert result["crosses"][PERIOD]["202312"]["one"] == 2
    assert result["crosses"][EVENT]["otro"]["one_rate"] is None
    assert result["crosses"]["producto"]["A"]["one_rate"] == 0.5


def test_submission_is_not_a_label_source(tmp_path):
    path = tmp_path / "sample_submission.csv"
    path.write_text("ID,var_rpta_alt\nA,1\n")
    with pytest.raises(ValueError, match="Falta"):
        response(path, {}, 1)
