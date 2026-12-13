import pandas as pd
import pytest

from population import CLIENT, EVENT, OBLIGATION, ORIGINAL, TARGET, check_submission, scenarios


def test_count_clients_once_even_when_some_rows_are_excluded():
    frame = pd.DataFrame({
        CLIENT: ["A", "A", "B", "C", "D"],
        EVENT: ["a_uno_tipo_1", "e_cero_tipo_2", "c_uno_tipo_3", "b_uno_tipo_2", "d_cero_tipo_1"],
        TARGET: ["1", "0", "1", "1", "0"],
    })
    assert [row[1:] for row in scenarios(frame)] == [(5, 4, 3), (4, 4, 3), (3, 3, 2)]
    frame.loc[0, TARGET] = "0"
    with pytest.raises(ValueError, match="correspondencia"):
        list(scenarios(frame))


def test_submission_uses_keys_instead_of_row_order():
    frame = pd.DataFrame({CLIENT: ["01", "02"], ORIGINAL: ["x", "y"], OBLIGATION: ["a", "b"]})
    assert check_submission(frame, pd.Series(["02#y#b", "01#x#a"])) == 2
    for ids in [["01#x#a", "01#x#a"], ["01#x#a", "03#y#b"]]:
        with pytest.raises(ValueError, match="uno a uno"):
            check_submission(frame, pd.Series(ids))
