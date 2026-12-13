import pandas as pd
import pytest

from exploration.scenarios import scenarios
from shared.schema import CLIENT, EVENT, TARGET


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
