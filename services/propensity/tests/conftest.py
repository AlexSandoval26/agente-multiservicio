"""Datos sintéticos comunes a preparación y validación."""

import pandas as pd
import pytest

from preparation.features import HISTORY
from shared.schema import CLIENT, OBLIGATION, ORIGINAL, PERIOD, TARGET


@pytest.fixture
def raw(tmp_path):
    source = tmp_path / "raw"
    source.mkdir()
    keys = [CLIENT, ORIGINAL, OBLIGATION, PERIOD]
    development = [
        ["01", "B", "X", "202309", "1"],
        ["01", "A", "X", "202308", "0"],
        ["01", "B", "X", "202308", "1"],
        ["01", "A", "X", "202310", "1"],
        ["01", "A", "X", "202311", "0"],
        ["01", "A", "X", "202312", "0"],
    ]
    frame = pd.DataFrame(development, columns=[*keys, TARGET])
    frame["pago_total"] = 999
    frame["tipo_var_rpta_alt"] = "evento"
    frame.to_csv(source / "data_trtest.csv", index=False)
    pd.DataFrame([["01", "A", "X", "202401"], ["02", "B", "Y", "202401"]],
                 columns=keys).to_csv(source / "data_oot.csv", index=False)
    pd.DataFrame({"ID": ["02#B#Y", "01#A#X"], TARGET: [1, 1]}).to_csv(
        source / "sample_submission.csv", index=False)
    pd.DataFrame([
        ["01", "X", "202307", 10, 8, "20230701", "20230702"],
        ["01", "X", "202312", 20, 15, "20231201", "20231202"],
    ], columns=HISTORY).to_csv(source / "maestra_cuotas_pagos_mes_hist.csv", index=False)
    return source
