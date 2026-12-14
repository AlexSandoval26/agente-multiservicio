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


@pytest.fixture
def dataset(raw, tmp_path):
    """Clientes sintéticos con más de un mes y ambas clases en cada periodo."""
    from catalog.datasets import resolve
    from preparation.datasets import prepare

    columns = [CLIENT, ORIGINAL, OBLIGATION, PERIOD, TARGET]
    rows = [[f"SYN{i}", "B", "X", f"2023{month:02}", int((i % 4 == 0) != (i // 4 % 2 == 0))]
            for month in range(8, 13) for i in range(24)]
    pd.DataFrame(rows, columns=columns).to_csv(raw / "data_trtest.csv", index=False)
    # Grupos de cuatro con ambas clases por nivel para que el clásico sea estimable.
    history = [[f"SYN{i}", "X", "202307", i // 4 + 1, i // 4, "20230701", "20230702"]
               for i in range(20)]
    pd.DataFrame(history, columns=HISTORY).to_csv(raw / "maestra_cuotas_pagos_mes_hist.csv", index=False)
    root = tmp_path / "prepared"
    version = prepare(raw, root)["version"]
    catalog = tmp_path / "datasets.toml"
    catalog.write_text(f'["cuotas-pagos:v1"]\ndescription="Sintético"\nversion="{version}"\n')
    return resolve("cuotas-pagos:v1", catalog, root)
