"""Auditar EXP-125 con las filas de la ronda 4.5. Solo conserva agregados."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from evaluation.payment_audit import audit_payments
from evaluation.remaining_round import audit_remaining
from evaluation.selection import RECENCY, RECENT, history
from pipelines.cache import digest
from preparation.acceptance import classify
from shared.schema import CLIENT, EVENT, OBLIGATION, ORIGINAL, PERIOD, TARGET, submission_ids
from tracking.local import Tracker
from transformations.woe_report import exact_label
from validation.feature_stats import assign, intervals

RUN = "9c1822180a4940b580ad00f286613364"


def responses(population):
    path = ROOT / "data/raw" / population.dataset.manifest["inputs"]["development"]["file"]
    columns = [CLIENT, ORIGINAL, OBLIGATION, PERIOD, TARGET, EVENT]
    with pd.read_csv(path, usecols=columns, dtype="string", chunksize=40000) as blocks:
        raw = pd.concat([b.loc[b[PERIOD].between("202308", "202311")] for b in blocks], ignore_index=True)
    raw["ID"] = submission_ids(raw)
    events = classify(raw).set_index([PERIOD, "ID"])
    assert events.index.is_unique
    for data in (population.train, population.validation):
        _, y, keys = data
        selected = events.loc[pd.MultiIndex.from_frame(keys[[PERIOD, "ID"]])].set_axis(keys.index)
        assert selected[TARGET].astype(int).eq(y).all()
        yield selected[["accepted", "known"]].assign(positive=y, month=keys[PERIOD])


def breakdown(field, values, outcomes, scheme):
    frame = outcomes.assign(code=assign(values, scheme))
    grouped = frame.groupby(["month", "code"])
    rows = grouped.agg(rows=("known", "size"), known=("known", "sum"),
                       accepted=("accepted", "sum"), positive=("positive", "mean")).reset_index()
    if "probability" in frame:
        rows["probability"] = grouped.probability.mean().to_numpy()
    rows["acceptance"] = rows.accepted / rows.known.where(rows.known.gt(0))
    rows["exposure"] = rows.known / rows.rows
    rows["level"] = rows.code.map(lambda c: exact_label(scheme, c))
    return rows.assign(variable=field)


def contrasts(tables):
    """Comparar niveles con soporte en entrenamiento y contar meses con el mismo orden."""
    pairs = {
        "history_producto": ("'TARJETA DE CREDITO'", "'LIBRE INVERSION'"),
        "history_segmento": ("'PERSONAL'", "'PERSONAL PLUS'"),
        "development_descripcion_ranking_mejor_ult": ("'NO ACEPTA ALTERNATIVA'", "'ACEPTA ALTERNATIVA'"),
    }
    output = []
    for field, frame in tables.groupby("variable"):
        fit = frame.loc[(frame.month < "202311") & (frame.code > 0)].sort_values("code")
        if field in pairs:
            low, high = pairs[field]
        else:
            # Los ceros son un grupo reservado. Se contrastan los extremos no nulos
            # para importes con signo y los ceros válidos para frecuencias.
            if field not in ("frecuencia_pago_positivo_6m", "cobertura_otras_obligaciones_6m",
                             "meses_pago_observado_6m", "pago_1m", "pago_relativo_1m", "pago_medio_6m"):
                fit = fit.loc[fit.code != 1]
            low, high = fit.level.iloc[0], fit.level.iloc[-1]
        left = frame[frame.level == low].set_index("month")
        right = frame[frame.level == high].set_index("month")
        for month in sorted(left.index.intersection(right.index)):
            row = dict(variable=field, month=month, first=low, second=high)
            for label, group in (("first", left), ("second", right)):
                for metric in ("rows", "known", "acceptance", "positive", "exposure", "probability"):
                    row[label + "_" + metric] = group.loc[month, metric]
            output.append(row)
    return pd.DataFrame(output)


def main():
    artifacts = ROOT / "reports/003-experimentos/artifacts" / RUN / "artifacts"
    info = json.loads((artifacts / "iv/audit.json").read_text())
    prior = ROOT / "reports/004-restantes" / info["remaining"] / "audit.json"
    replay = json.loads(prior.read_text())
    assert digest({k: v for k, v in replay.items() if k != "audit"}) == info["remaining"]
    inputs = audit_payments(history(6) + [RECENCY] + RECENT)
    _, population = audit_remaining(inputs, replay)
    del inputs
    tracker = Tracker(ROOT / "reports/003-experimentos")
    model, meta = tracker.load(RUN)
    record, _ = tracker.candidate(RUN)
    config = json.loads((artifacts / "recipe.json").read_text())
    fields = [c for branch in config["branches"].values() for c in branch["columns"]]
    assert len(set(fields)) == len(fields) == 14 and not any("post_ult" in c for c in fields)
    train, valid = responses(population)
    X, y, _ = population.validation
    X = X[fields].copy()
    valid["probability"] = model.predict_proba(X)[:, 1]
    threshold = meta["threshold"]
    base = f1_score(y, valid.probability >= threshold)
    np.testing.assert_allclose(base, record.data.metrics["f1"], atol=1e-12)
    tables, importance = [], []
    for field in fields:
        fit = population.train[0][field]
        scheme = intervals(fit)
        tables.extend([breakdown(field, fit, train, scheme), breakdown(field, X[field], valid, scheme)])
        # La misma permutación por repetición para todas las variables. Umbral fijo.
        rng = np.random.default_rng(42)
        loss = []
        original = X[field].copy()
        for _ in range(5):
            X[field] = original.array.take(rng.permutation(len(X)))
            scores = model.predict_proba(X)[:, 1]
            loss.append(base - f1_score(y, scores >= threshold))
        X[field] = original
        importance.append(dict(variable=field, mean_loss=np.mean(loss), minimum=min(loss), maximum=max(loss)))
    output = ROOT / "reports/004-iv" / info["audit"] / RUN
    output.mkdir(exist_ok=True)
    monthly = pd.concat(tables, ignore_index=True)
    monthly.to_csv(output / "business.csv", index=False)
    contrasts(monthly).to_csv(output / "contrasts.csv", index=False)
    pd.DataFrame(importance).to_csv(output / "permutation.csv", index=False)
    print(output, base)


if __name__ == "__main__":
    main()
