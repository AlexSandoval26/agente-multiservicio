"""Reproducir noviembre con el recorrido original de entrenamiento sin volver a ajustar."""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from evaluation.metrics import evaluate
from evaluation.optimization import save
from preparation.optimization import prepare
from tracking.local import EXPERIMENTS, Tracker


def reference():
    _, full, _ = prepare()
    tracker = Tracker(ROOT / "reports/003-experimentos", EXPERIMENTS["confirmation"])
    run = "feac5d7256f14bbe9852ce899d50b68a"
    record, path = tracker.candidate(run)
    model, info = tracker.load(run)
    x, y, _ = full.validation
    scores = model.predict_proba(x)[:, 1]
    metrics, curve = evaluate(y.to_numpy(), scores, x["meses_pago_observado_6m"].to_numpy(), info["threshold"])
    assert record.data.params["evaluation_hash"] == full.info["evaluation_hash"]
    assert record.data.metrics["threshold"] == info["threshold"]
    assert all(v == record.data.metrics[k] for k, v in metrics.items())
    assert curve == json.loads((path.parent / "precision-recall.json").read_text())
    result = dict(run=run, candidate=record.data.params["candidate"], rows=len(y),
                  keys=full.info["evaluation_hash"], scores=hashlib.sha256(scores.tobytes()).hexdigest())
    print(result)
    save(ROOT / "reports/005-optimizacion/november.json", result)


if __name__ == "__main__":
    reference()
