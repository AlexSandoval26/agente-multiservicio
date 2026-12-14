"""Pruebas de entrega sin leer datos de diciembre ni registrar modelos reales."""
from pathlib import Path
from runpy import run_path
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from shared.provenance import SERVICE

command = run_path(str(SERVICE / "src/finalize"))


def test_delivery(tmp_path):
    path = tmp_path / "resultado_prueba.csv"
    ids = pd.Series(["001#045#8", "99#2#1"], dtype="string")
    p = np.array([.981234, .123456])
    result = command["submission"](ids, p, .5, path)
    assert result["positive"] == 1 and result["rows"] == 2
    assert path.read_bytes() == b"ID,var_rpta_alt,Prob_uno\n001#045#8,1,0.98123\n99#2#1,0,0.12346\n"
    for wrong in (pd.Series(["a#b", "c#d"]), pd.Series(["a#b#c"]*2)):
        with pytest.raises(ValueError):
            command["submission"](wrong, p, .5, path)
    with pytest.raises(ValueError):
        command["submission"](ids, p[::-1], .5, path)
    assert result["sha256"] == command["submission"](ids, p, .5, path)["sha256"]


def test_lock_and_recovery(tmp_path):
    compute = Mock(return_value=({"threshold": .5}, {"precision": [.4]}))
    with command["exclusive"](tmp_path):
        with pytest.raises(BlockingIOError), command["exclusive"](tmp_path):
            pytest.fail("Bloqueo omitido")
        with pytest.raises(RuntimeError):
            command["evaluate_once"](tmp_path, {"version": "1"}, compute)
            raise RuntimeError("Fallo de publicación")
    with command["exclusive"](tmp_path):
        assert command["evaluate_once"](tmp_path, {"version": "1"}, compute)["metrics"]["threshold"] == .5
        with pytest.raises(ValueError):
            command["evaluate_once"](tmp_path, {"version": "2"}, compute)
    compute.assert_called_once()


def test_prevent_changed_model_or_data():
    tracker = Mock()
    tracker.client.search_model_versions.return_value = [Mock(run_id="other")]
    with pytest.raises(ValueError):
        command["version"](tracker)
    tracker.freeze.assert_not_called()
