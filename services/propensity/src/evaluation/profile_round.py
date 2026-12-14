"""Ensayos pareados de LightGBM con perfiles del último corte disponible."""

import json
from uuid import uuid4

import numpy as np
import pandas as pd

from evaluation.metrics import metrics
from evaluation.rounds import Round, publish_gaps
from pipelines.cache import memory_cache
from preparation.profiles import AVAILABLE
from sampling.selection import clients

REFERENCE = "4f129141c40341eeafa4c78fcfd4e186"
POLICIES = ("observed", "neutral", "smoothed")


def variant(base, fields, policy, suffix=""):
    branch = dict(columns=fields, steps=["identity:v1"])
    if policy in POLICIES:
        branch.update(steps=["bins:v1", "woe:v2"],
                      woe=dict(folds=5, alpha=.5, strategy="cross_fit", missing_strategy=policy))
    elif policy not in ("native", "availability"):
        raise ValueError("Política de perfil inválida.")
    hypothesis = {
        "native": "Medir el aporte del perfil numérico con faltantes nativos.",
        "observed": "Aprender la asociación del grupo sin dato.",
        "neutral": "Neutralizar el WoE de las ausencias.",
        "smoothed": "Regularizar la evidencia del grupo sin dato.",
        "availability": "Aislar el aporte de conocer la disponibilidad del perfil.",
    }[policy]
    return dict(base, recipe=f"perfil-{policy}{suffix}:v1", reference=base["recipe"],
                hypothesis=hypothesis + " Variables añadidas · " + ", ".join(fields),
                branches=dict(base=base["branches"]["base"], perfil=branch))


def paired_intervals(ids, y, predictions, repetitions=1000, seed=42, pairs=None):
    """Remuestrear clientes, conservando todas sus filas y los mismos cortes."""
    groups, unique = pd.factorize(ids)
    count = len(unique)
    truth = np.bincount(groups, weights=y)
    positives = np.column_stack([np.bincount(groups, weights=p) for p in predictions])
    hits = np.column_stack([np.bincount(groups, weights=p * y) for p in predictions])
    rng = np.random.default_rng(seed)
    if pairs is None:
        pairs = [(i, 0) for i in range(len(predictions))]
    left, right = np.asarray(pairs).T
    differences = []
    for _ in range(repetitions):
        weights = np.bincount(rng.integers(count, size=count), minlength=count).astype(float)
        denom = weights @ truth + weights @ positives
        f1 = np.divide(2 * (weights @ hits), denom, out=np.zeros_like(denom), where=denom > 0)
        differences.append(f1[left] - f1[right])
    return np.quantile(differences, [.025, .975], axis=0).T


def by_profile(ids, has, y, scores, threshold, reference, reference_cut):
    result = {"positive_share": float((scores >= threshold).mean())}
    for prefix, mask in [("with_profile", has), ("without_profile", ~has)]:
        values = dict(rows=int(mask.sum()), clients=int(pd.Series(ids[mask]).nunique()))
        if mask.any():
            actual, current = y[mask], scores[mask]
            changed = (current >= threshold) != (reference[mask] >= reference_cut)
            values.update(prevalence=float(actual.mean()), changed=int(changed.sum()),
                          mean_abs_change=float(np.abs(current - reference[mask]).mean()),
                          positive_share=float((current >= threshold).mean()))
            if len(np.unique(actual)) == 2:
                values["f1"] = metrics(actual, current, threshold)["f1"]
        result.update({prefix + "_" + key: value for key, value in values.items()})
    return result


def verify_reference(original, repeated, expected_params, actual_params):
    keys = ("version", "train_hash", "evaluation_hash", "protocol", "recipe_sha256", "model", "seed")
    values = ("tn", "fp", "fn", "tp", "f1", "threshold")
    if (original.info.status != "FINISHED" or repeated.info.status != "FINISHED"
            or original.data.tags.get("stage") != "validation" or expected_params != actual_params
            or any(original.data.params[k] != repeated.data.params[k] for k in keys)
            or any(original.data.metrics[k] != repeated.data.metrics[k] for k in values)):
        raise ValueError("No se pudo reproducir el control. Revisar datos, parámetros y resultados.")


class PairedRound(Round):
    """Selección compartida, comparación por cliente y publicación de artefactos."""

    def __init__(self, tracker, audit, reference):
        super().__init__(tracker)
        self.id = self.prefix + uuid4().hex
        self.audit = audit
        self.reference = reference
        self.scores = []
        self.codes = []

    def start(self, run, config):
        self.runs.append(run)
        client = self.tracker.client
        for name, value in (("round", self.id), ("experiment_code", self.codes[-1]),
                            ("source_reference", self.reference)):
            client.set_tag(run, name, value)
        client.log_param(run, self.section + "_audit", self.audit["audit"])
        client.set_tag(run, "feature", "004")
        client.log_dict(run, self.audit, self.section + "/audit.json")

    def curves(self, run, y, scores):
        super().curves(run, y, scores)
        self.scores.append(scores)

    parents = {}
    secondary = {}

    def publish(self, population, omission):
        client = self.tracker.client
        records = [client.get_run(run) for run in self.runs]
        if any(r.info.status != "FINISHED" or any(
                r.data.params[k] != records[0].data.params[k] for k in
                ("version", "protocol", "train_hash", "evaluation_hash", "model", "seed")) for r in records):
            raise ValueError("Ronda incompatible.")
        X, target, keys = population.validation
        ids = clients(keys).to_numpy()
        y = target.to_numpy()
        cuts = [r.data.metrics["threshold"] for r in records]
        predictions = [s >= cut for s, cut in zip(self.scores, cuts, strict=True)]
        parents = [self.codes.index(self.parents.get(code, self.codes[0])) for code in self.codes]
        extra = [(i, self.codes.index(self.secondary[c])) for i, c in enumerate(self.codes)
                 if self.secondary.get(c) in self.codes]
        intervals = paired_intervals(ids, y, predictions, pairs=list(enumerate(parents)) + extra)
        rows = []
        for i, record in enumerate(records):
            data = record.data
            values = self.subgroups(X, ids, y, i, cuts)
            for k, (left, right) in enumerate(extra, len(records)):
                if left == i:
                    prefix = "vs_" + self.codes[right][-3:]
                    values[prefix + "_delta"] = data.metrics["f1"] - records[right].data.metrics["f1"]
                    values[prefix + "_low"], values[prefix + "_high"] = map(float, intervals[k])
            values.update(delta_f1=data.metrics["f1"] - records[parents[i]].data.metrics["f1"],
                          delta_low=float(intervals[i, 0]), delta_high=float(intervals[i, 1]))
            rows.append(dict(code=self.codes[i], control=self.codes[parents[i]], run=self.runs[i], recipe=data.params["recipe"],
                             predictors=int(data.params["predictors"]), **values, **data.metrics))
            for name, value in values.items():
                client.log_metric(self.runs[i], name, value)
        table = pd.DataFrame(rows)
        csv = table.to_csv(index=False)
        html = self.figure.to_html(include_plotlyjs=True)
        for i, row in enumerate(table.itertuples()):
            if i:
                self.tracker.compare(row.run, self.runs[parents[i]])
            note = records[i].data.tags["mlflow.note.content"]
            decision = ("Referencia reproducida." if not i else
                        "Control de disponibilidad." if row.code == "EXP-017" else
                        "Sin mejora de F1." if row.delta_f1 <= 0 else
                        "Mejora inconclusa." if row.delta_low <= 0 else "Mejora exploratoria por verificar.")
            summary = (f"F1 {row.f1:.6f}. Diferencia {row.delta_f1:+.6f} frente a {row.control}. "
                       f"Intervalo pareado del 95 % [{row.delta_low:+.6f}, {row.delta_high:+.6f}]. "
                       "Cortes seleccionados en noviembre. Disponibilidad al corte por confirmar.")
            client.set_tag(row.run, "mlflow.note.content", note.replace("Decisión pendiente.", decision)
                           + "\n\n" + summary)
            client.log_text(row.run, csv, "comparison.csv")
            client.log_text(row.run, html, "curves.html")
            client.log_dict(row.run, dict(seed=42, repetitions=1000, unit="cliente",
                                          fixed_thresholds=True, omissions=omission), self.section + "/protocol.json")
        publish_gaps(self.tracker, records, table)
        return dict(round_id=self.id, audit=self.audit["audit"], omissions=omission,
                    results=table[["code", "run", "f1", "delta_f1", "delta_low", "delta_high"]].to_dict("records"))


class ProfileRound(PairedRound):
    prefix = "perfiles-v1-"
    section = "profile"

    def start(self, run, config):
        super().start(run, config)
        client = self.tracker.client
        branch = config["branches"].get("perfil", {})
        if branch:
            policy = branch.get("woe", {}).get("missing_strategy", "native")
            client.log_param(run, "profile_policy", "availability" if branch["columns"] == [AVAILABLE] else policy)
            client.log_param(run, "profile_fields", ",".join(branch["columns"]))

    def subgroups(self, X, ids, y, i, cuts):
        return by_profile(ids, X[AVAILABLE].to_numpy(dtype=bool), y, self.scores[i],
                          cuts[i], self.scores[0], cuts[0])


def execute(tracker, runner, inputs, reference=REFERENCE):
    audit, population, train, valid = inputs
    fields = audit["eligible"]
    if not fields:
        return dict(audit=audit["audit"], reason="Ninguna señal elegible.")
    old, folder = tracker.candidate(reference)
    base = json.loads((folder.parent / "recipe.json").read_text())
    batch = ProfileRound(tracker, audit, reference)
    population.info = dict(population.info, profile_audit=audit["audit"])
    for role, frame in [("train", train), ("validation", valid)]:
        X, y, keys = getattr(population, role)
        if not X.index.equals(frame.index) or not frame.index.is_unique or not X.index.equals(keys.index):
            raise ValueError("Perfil desalineado antes de entrenar.")
        expanded = pd.concat([X, frame[[*fields, AVAILABLE]]], axis=1, verify_integrity=True)
        setattr(population, role, (expanded, y, keys))

    def run(number, config):
        batch.codes.append(f"EXP-{number:03d}")
        result, _ = runner(tracker, config, None, None, population.profile, population, batch)
        return result

    with memory_cache(enabled=True):
        baseline = run(11, base)
        repeated, path = tracker.candidate(baseline["run"])
        verify_reference(old, repeated, json.loads((folder.parent / "estimator.json").read_text()),
                         json.loads((path.parent / "estimator.json").read_text()))
        run(13, variant(base, fields, "native"))
        run(14, variant(base, fields, "observed"))
        neutral = run(15, variant(base, fields, "neutral"))
        run(16, variant(base, fields, "smoothed"))
        run(17, variant(base, [AVAILABLE], "availability"))
        omission = []
        if neutral["f1"] > baseline["f1"] and len(fields) == 2:
            for number, field in enumerate(fields, 18):
                run(number, variant(base, [field], "neutral", "-" + field.replace("_", "-")))
        else:
            omission.append("EXP-018/019 requieren dos variables y mejora de EXP-015 sobre EXP-011.")
    return batch.publish(population, omission)
