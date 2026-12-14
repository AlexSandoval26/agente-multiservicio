"""Contrastes de exposición, respuesta y comportamiento en otras obligaciones."""

import json

import pandas as pd

from evaluation.metrics import metrics
from evaluation.profile_round import REFERENCE, PairedRound, verify_reference
from preparation.acceptance import ACCEPT, APPLIED, CROSS, DELAY, INTEREST, LAST, MONTHS, RATE, REJECT
from preparation.payment_behavior import AVAILABLE, COUNT, OTHER

CONTROLS = {11: REFERENCE, 28: "172efac67fb9472caca2105e6beca152"}
ACCEPTANCE = [(29, 28, ACCEPT), (30, 28, MONTHS), (31, 30, ACCEPT), (32, 28, RATE),
              (33, 28, LAST), (34, 28, CROSS), (35, 28, INTEREST), (36, 28, REJECT),
              (37, 28, APPLIED), (38, 28, DELAY)]
CUSTOMER = [(39, 11, AVAILABLE), (40, 11, COUNT), (41, 40, OTHER)]


def code(number):
    return f"EXP-{number:03d}"


def add_field(base, number, parent, field):
    branch = base["branches"]["base"]
    return dict(base, recipe=f"historia-{number:03d}:v1", reference=base["recipe"],
                hypothesis=f"Medir el aporte adicional de {field} frente a {code(parent)}.",
                branches={"base": dict(branch, columns=branch["columns"] + [field])})


class HistoryRound(PairedRound):
    secondary = {code(29): code(38), code(41): code(28)}

    def __init__(self, tracker, report, acceptance):
        self.section = "acceptance" if acceptance else "customer"
        self.prefix = self.section + "-v1-"
        super().__init__(tracker, report, CONTROLS[11])
        self.parents = {}

    def subgroups(self, X, ids, y, i, cuts):
        count = X[COUNT]
        masks = dict(no_other=count.eq(0), one_other=count.eq(1), several_other=count.gt(1))
        if self.section == "acceptance":
            months = X[MONTHS]
            masks.update(no_history=months.isna(), unknown_only=months.eq(0),
                         never_accepted=X[ACCEPT].eq(0), prior_acceptance=X[ACCEPT].eq(1))
            for m in range(1, 4):
                masks[f"exposed_{m}"] = months.eq(m)
        scores = self.scores[i]
        result = dict(positive_share=float((scores >= cuts[i]).mean()))
        for name, mask in masks.items():
            idx = mask.to_numpy()
            result[name + "_rows"] = int(idx.sum())
            result[name + "_clients"] = int(pd.Series(ids[idx]).nunique())
            if idx.any():
                result[name + "_f1"] = metrics(y[idx], scores[idx], cuts[i])["f1"]
                result[name + "_prevalence"] = float(y[idx].mean())
        return result


def execute_history(tracker, runner, report, population, action):
    acceptance = action == "acceptance-round"
    batch = HistoryRound(tracker, report, acceptance)
    configs, runs, omissions = {}, {}, []

    def run(number, config, reference):
        batch.codes.append(code(number))
        batch.reference = reference
        result, _ = runner(tracker, config, None, None, population.profile, population, batch)
        configs[number], runs[number] = config, result["run"]

    for number, reference in CONTROLS.items():
        original, path = tracker.candidate(reference)
        config = json.loads((path.parent / "recipe.json").read_text())
        run(number, config, reference)
        repeated, folder = tracker.candidate(runs[number])
        verify_reference(original, repeated, json.loads((path.parent / "estimator.json").read_text()),
                         json.loads((folder.parent / "estimator.json").read_text()))
        if number == 11:
            tracker.compare(runs[number], reference)

    for number, parent, field in ACCEPTANCE if acceptance else CUSTOMER:
        if parent not in configs or (field != OTHER and field not in report["eligible"]):
            omissions.append(f"{code(number)} sin soporte o variación en {field} o su control.")
            continue
        batch.parents[code(number)] = code(parent)
        run(number, add_field(configs[parent], number, parent, field), runs[parent])
    return batch.publish(population, omissions)
