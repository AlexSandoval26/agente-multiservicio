"""Selección en validación y evaluación con umbral congelado."""

import numpy as np
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             precision_recall_curve, roc_auc_score)


def metrics(y, scores, threshold):
    tn, fp, fn, tp = confusion_matrix(y, scores >= threshold, labels=[0, 1]).ravel().tolist()
    return dict(tn=tn, fp=fp, fn=fn, tp=tp, precision=tp / max(tp + fp, 1),
                recall=tp / max(tp + fn, 1), f1=2 * tp / max(2 * tp + fp + fn, 1))


def performance(y, scores, threshold):
    report = metrics(y, scores, threshold)
    report.update(f1_half=metrics(y, scores, .5)["f1"], roc_auc=roc_auc_score(y, scores),
                  average_precision=average_precision_score(y, scores),
                  brier=brier_score_loss(y, scores))
    return report


def evaluate(y, scores, coverage, threshold=None):
    if set(y) != {0, 1} or not np.isfinite(scores).all():
        raise ValueError("Se requieren ambas clases y scores finitos.")
    precision, recall, cuts = precision_recall_curve(y, scores)
    if threshold is None:
        total = precision + recall
        f1 = np.divide(2 * precision * recall, total, out=np.zeros_like(total), where=total > 0)
        threshold = float(cuts[np.flatnonzero(f1[:-1] == f1[:-1].max())[-1]])
    report = performance(y, scores, threshold)
    report["threshold"] = threshold
    for label, mask in [("observed", coverage > 0), ("missing", coverage == 0)]:
        report[label + "_rows"] = int(mask.sum())
        if mask.any():
            for k, v in metrics(y[mask], scores[mask], threshold).items():
                report[f"{label}_{k}"] = v
    return report, dict(precision=precision.tolist(), recall=recall.tolist())
