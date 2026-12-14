"""Controles del reajuste para enero con datos sintéticos."""
from runpy import run_path
from unittest.mock import Mock

import numpy as np
import pandas as pd
import pytest

from shared.provenance import SERVICE
from shared.schema import PERIOD, TARGET

cmd = run_path(str(SERVICE / "src/refit"))


def test_refit_cutoff():
    frame = pd.DataFrame({"ID": ["a#b#c"], PERIOD: ["202401"], TARGET: [1], "x": [4]})
    assert list(cmd["predictors"](frame)) == ["x"]
    with pytest.raises(ValueError, match="Mes objetivo"):
        cmd["fit"](None, None, None, None, [frame], "202401")
    with pytest.raises(ValueError, match="duplicadas"):
        cmd["fit"](None, None, None, None, [frame, frame], "202402")


def test_threshold_review():
    frame = pd.DataFrame({TARGET: [0, 1, 0, 1], "meses_pago_observado_6m": [6]*4})
    report = cmd["sensitivity"](frame, np.array([.1, .4, .3, .5]), .5)
    assert report["threshold"] == .5 and report["best_threshold"] == .4
    assert report["f1"] == pytest.approx(2/3) and report["best_f1"] == 1.


def test_compare_delivery(tmp_path):
    a, b = tmp_path / "a.csv", tmp_path / "b.csv"
    old = pd.DataFrame({"ID": ["01#2#3", "02#4#5"], TARGET: [1, 0], "Prob_uno": [.8, .2]})
    old.to_csv(a, index=False)
    new = old.assign(var_rpta_alt=[0, 1], Prob_uno=[.1, .7])
    new.to_csv(b, index=False)
    report = cmd["compare_delivery"](a, b)
    assert report["to_one"] == report["to_zero"] == 1
    assert report["mean_absolute_change"] == pytest.approx(.6)
    new.iloc[::-1].to_csv(b, index=False)
    with pytest.raises(ValueError, match="desalineadas"):
        cmd["compare_delivery"](a, b)


def test_register_requires_full_refit():
    tracker, record = Mock(), Mock()
    record.info.status = "FINISHED"
    record.data.tags = {"stage": "threshold_review"}
    tracker.candidate.return_value = (record, None)
    with pytest.raises(ValueError, match="reajuste completo"):
        cmd["register"](tracker, "id")
    tracker.client.create_model_version.assert_not_called()
