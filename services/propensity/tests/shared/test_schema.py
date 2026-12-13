import pandas as pd
import pytest

from shared.schema import CLIENT, OBLIGATION, ORIGINAL, check_submission


def test_submission_uses_keys_instead_of_row_order():
    frame = pd.DataFrame({CLIENT: ["01", "02"], ORIGINAL: ["x", "y"], OBLIGATION: ["a", "b"]})
    assert check_submission(frame, pd.Series(["02#y#b", "01#x#a"])) == 2
    for ids in [["01#x#a", "01#x#a"], ["01#x#a", "03#y#b"]]:
        with pytest.raises(ValueError, match="uno a uno"):
            check_submission(frame, pd.Series(ids))
