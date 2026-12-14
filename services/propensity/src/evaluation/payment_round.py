"""Contrastes de una sola modificación sobre el LightGBM de nueve variables."""

import json

import numpy as np
import pandas as pd

from evaluation.metrics import metrics
from evaluation.profile_round import REFERENCE, PairedRound, verify_reference
from preparation.payment_behavior import CHANGE, FULL, OTHER, PARTIAL, SPREAD, STREAK

# Cada fila declara código, columna retirada y columna incorporada.
CONTRASTS = (
    (20, "cuota_1m", None),
    (21, "pago_relativo_1m", None),
    (22, "frecuencia_pago_positivo_6m", FULL),
    (23, None, FULL),
    (24, None, PARTIAL),
    (25, None, STREAK),
    (26, None, SPREAD),
    (27, None, CHANGE),
    (28, None, OTHER),
)


def contrast(base, number, remove, add):
    columns = list(base["branches"]["base"]["columns"])
    if remove and add:
        columns[columns.index(remove)] = add
        change = f"Sustituir {remove} por {add}"
    elif remove:
        columns.remove(remove)
        change = f"Retirar {remove}"
    else:
        columns.append(add)
        change = f"Añadir {add}"
    return dict(base, recipe=f"pagos-{number:03d}:v1", reference=base["recipe"],
                hypothesis=change + " para medir su efecto frente a EXP-011.",
                branches={"base": dict(columns=columns, steps=["identity:v1"])})


class PaymentRound(PairedRound):
    prefix = "pagos-v1-"
    section = "payment"

    def subgroups(self, X, ids, y, i, cuts):
        scores = self.scores[i]
        result = {"positive_share": float((scores >= cuts[i]).mean())}
        for name, mask in [("complete", self.support == 6), ("partial", (self.support > 0) & (self.support < 6)),
                           ("absent", self.support == 0)]:
            result[name + "_rows"] = int(mask.sum())
            result[name + "_clients"] = int(pd.Series(ids[mask]).nunique())
            if mask.any():
                result[name + "_prevalence"] = float(y[mask].mean())
                if len(np.unique(y[mask])) == 2:
                    result[name + "_f1"] = metrics(y[mask], scores[mask], cuts[i])["f1"]
        return result


def execute_payments(tracker, runner, inputs, reference=REFERENCE):
    audit, population, train, valid = inputs
    original, folder = tracker.candidate(reference)
    base = json.loads((folder.parent / "recipe.json").read_text())
    batch = PaymentRound(tracker, audit, reference)
    batch.support = valid.support.to_numpy()
    population.info = dict(population.info, payment_audit=audit["audit"])
    for role, frame in [("train", train), ("validation", valid)]:
        X, y, keys = getattr(population, role)
        if not frame.index.equals(keys.index) or not X.index.equals(keys.index) or not keys.index.is_unique:
            raise ValueError("Histórico desalineado.")
        expanded = pd.concat([X, frame[audit["eligible"]]], axis=1, verify_integrity=True)
        setattr(population, role, (expanded, y, keys))

    def run(number, config):
        batch.codes.append(f"EXP-{number:03d}")
        result, _ = runner(tracker, config, None, None, population.profile, population, batch)
        return result

    baseline = run(11, base)
    repeated, path = tracker.candidate(baseline["run"])
    verify_reference(original, repeated, json.loads((folder.parent / "estimator.json").read_text()),
                     json.loads((path.parent / "estimator.json").read_text()))
    omissions = []
    for number, remove, add in CONTRASTS:
        if add and add not in audit["eligible"]:
            omissions.append(f"EXP-{number:03d} sin soporte o variación para {add}.")
            continue
        run(number, contrast(base, number, remove, add))
    return batch.publish(population, omissions)
