import pytest

from evaluation.gaps import gaps
from evaluation.rounds import comparison


def test_gap_signs_and_zero_denominator():
    metrics = dict(train_f1=.75, f1=.5, train_f1_half=.4, f1_half=.5,
                   train_average_precision=.6, average_precision=.4,
                   train_roc_auc=.7, roc_auc=.5, train_brier=.2, brier=.3)
    assert gaps(metrics) == pytest.approx(dict(f1_gap=.25, f1_gap_relative=.5, f1_gap_half=-.1,
                                               average_precision_gap=.2, roc_auc_gap=.2, brier_gap=.1))
    assert "f1_gap_relative" not in gaps(dict(metrics, f1=0))
    with pytest.raises(ValueError):
        gaps(dict(metrics, f1_gap=.1))
    with pytest.raises(ValueError):
        gaps(dict(metrics, train_f1=float("nan")))


def test_incomplete_round():
    with pytest.raises(ValueError):
        comparison([])
