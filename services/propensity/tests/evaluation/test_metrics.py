import numpy as np

from evaluation.metrics import evaluate


def test_higher_threshold_on_tie_and_fixed_threshold():
    y = np.array([1, 0, 0, 1])
    scores = np.array([.9, .8, .7, .1])
    observed = np.array([0, 1, 1, 1])
    best, curve = evaluate(y, scores, observed)
    assert best["threshold"] == .9 and best["f1"] == 2 / 3
    assert best["missing_rows"] == 1 and best["observed_rows"] == 3
    assert len(curve["precision"]) == len(curve["recall"])
    fixed, _ = evaluate(y, scores, observed, .7)
    assert fixed["threshold"] == .7 and fixed["fp"] == 2


def test_perfect_ranking():
    result, _ = evaluate(np.array([0, 1]), np.array([.25, .75]), np.ones(2))
    assert result["roc_auc"] == result["average_precision"] == 1
    assert result["brier"] == .0625
