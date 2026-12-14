"""Inventario de predictores, aportes individuales y verificación de parsimonia."""

import json
import sys

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.metrics import roc_curve

from catalog.datasets import ROOT
from evaluation.history_round import CONTROLS, code
from evaluation.metrics import metrics
from evaluation.profile_round import PairedRound, paired_intervals, verify_reference
from pipelines.cache import digest
from preparation.acceptance import APPLIED, classify, history
from preparation.payment_behavior import OTHER
from preparation.remaining import (DEV_CAT, GESTION, MAESTRA_CAT, MORA, OPCIONES, PERFIL_CAT,
                                   PERFIL_NUM, SCORES, align, ids, read_source)
from sampling.selection import clients
from shared.provenance import code_hashes, fingerprint
from shared.schema import CLIENT, EVENT, OBLIGATION, ORIGINAL, PERIOD, TARGET
from validation.feature_stats import describe, divergence, intervals

POLICY = dict(strategy="cross_fit", folds=5, alpha=.5, missing_strategy="neutral")
RESPONSE_FIELDS = {"marca_alt_apli", "marca_alt_rank", "alternativa_aplicada_agr",
                   "marca_agrupada_rgo", "marca_alternativa", "marca_alternativa_orig"}
PROFILES_EXCLUDED = set("cod_tipo_doc genero_cli ano_nac_cli edad_cli estado_civil tipo_vivienda num_hijos "
                        "personas_dependientes nivel_academico ocup region_of nombre_dpto_dirp nicho".split())
KEYS = {CLIENT, ORIGINAL, OBLIGATION, PERIOD, "fecha_corte", "year", "month", "ingestion_day"}
REUSED = set("valor_cuota_mes pago_total fecha_pago_minima fecha_pago_maxima porc_pago f_vinc".split())


def source_paths(dataset, root):
    inputs = dataset.manifest["inputs"]
    return dict(development=root / inputs["development"]["file"], history=root / inputs["history"]["file"],
                profile=next(root.rglob("*master_customer_data*.csv")),
                scores=next(root.rglob("*probabilidad_oblig_base_hist*.csv")))


def audit_fields(population, frames, role, inventory, excluded=()):
    outcomes = {}
    train, valid = frames
    types = {}
    for name in train:
        first = train[name]
        scheme = intervals(first)
        reference = describe(first, scheme)
        coverage = {}
        for frame, selection in zip(frames, [population.train, population.validation], strict=True):
            for month, values in frame[name].groupby(selection[2][PERIOD]):
                stats = describe(values, scheme)
                coverage[month] = dict(rows=len(values), observed=stats["observed"], distinct=stats["distinct"],
                                       js_bits=divergence(reference["shares"], stats["shares"])["js"])
        duplicate = next((old for old in types if train[old].equals(first) and valid[old].equals(valid[name])), None)
        if role == "scores":
            status = "sin fecha de generación, disponibilidad y entrenamiento verificadas"
        elif name in excluded:
            status = "resultado de gestión con maduración sin documentar"
        elif reference["distinct"] < 2:
            status = "sin variación observada en entrenamiento"
        elif duplicate:
            status = f"duplicado exacto de {duplicate}"
        else:
            status = "elegible"
            types[name] = "categorical" if pd.api.types.is_string_dtype(first.dtype) else "numeric"
        outcomes[name] = dict(status=status, months=coverage)
    inventory.update(outcomes)
    return types


def delayed_application(path, populations):
    columns = [CLIENT, ORIGINAL, OBLIGATION, PERIOD, EVENT, TARGET]
    pieces = []
    customers = pd.Index(pd.concat([clients(p[2]) for p in populations]).unique())
    for raw in pd.read_csv(path, usecols=columns, dtype="string", chunksize=35000):
        # El objetivo más tardío es noviembre. Octubre es el último origen.
        pieces.append(raw.loc[raw[PERIOD].between("202308", "202310") & raw[CLIENT].isin(customers)])
    events = classify(pd.concat(pieces, ignore_index=True))
    result = []
    for _, _, keys in populations:
        shifted = keys.copy()
        shifted[PERIOD] = shifted[PERIOD].map({m: (pd.Period(m, freq="M") - 1).strftime("%Y%m")
                                               for m in shifted[PERIOD].unique()})
        values = history(shifted, events)
        result.append(history(keys, events)[[APPLIED]].assign(**{APPLIED + "_m2": values[APPLIED]}))
    return result


def field_disposition(field, role, audited):
    if field in KEYS:
        return "clave o fecha de corte"
    if field in (TARGET, EVENT):
        return "etiqueta o fuente de aceptación evaluada en 4.3"
    if role + "_" + field in audited:
        return role + "_" + field
    if field in PROFILES_EXCLUDED:
        return "fuera del alcance de predictores personales y proxies de perfil"
    if field in REUSED:
        return "fuente de una señal de pagos o perfil ya contrastada"
    if role == "development":
        return "usar maestra histórica equivalente o requiere fecha de disponibilidad propia"
    return "metadato de perfil o campo sin hipótesis adicional en esta receta"


def audit_remaining(inputs, replay=None):
    payment, population, train, valid = inputs
    if OTHER not in payment["eligible"]:
        raise ValueError("No se puede reconstruir EXP-028.")
    partitions = [population.train, population.validation]
    frames = [part[0].assign(**{OTHER: values[OTHER]}) for part, values in zip(partitions, [train, valid], strict=True)]
    root = ROOT / "data/raw"
    paths = source_paths(population.dataset, root)
    report = dict(payment=payment["audit"], protocol=population.info["protocol"],
                  train=population.info["train_hash"], validation=population.info["evaluation_hash"],
                  sources={}, fields={}, types={}, raw_inventory={},
                  code=code_hashes("preparation/remaining.py", "evaluation/remaining_round.py",
                                   "validation/feature_stats.py", "preparation/acceptance.py"))
    specs = [
        ("development", MORA + GESTION, DEV_CAT + OPCIONES, 3),
        ("profile", PERFIL_NUM, PERFIL_CAT, 6),
        ("history", [], MAESTRA_CAT, 1),
        ("scores", SCORES[1:], SCORES[:1], 1),
    ]
    for role, numeric, categorical, window in specs:
        if replay and role == "scores":
            continue  # Los scores excluidos no se usan para reconstruir las matrices.
        path = paths[role]
        item = fingerprint(path, root)
        expected = (replay["sources"][role]["file"] if replay else
                    population.dataset.manifest["inputs"].get(role))
        if expected and item != expected:
            raise ValueError(f"Cambió la fuente {role}.")
        keys = pd.Index(pd.concat([ids(p[2], role) for p in partitions]).unique())
        months = {(pd.Period(month, freq="M") - lag).strftime("%Y%m")
                  for _, _, k in partitions for month in k[PERIOD].unique() for lag in range(1, window + 1)}
        data, quality = read_source(path, role, keys, months, numeric, categorical)
        aligned = [align(p[2], role, data, numeric, categorical) for p in partitions]
        del data
        if role == "scores":
            quality["outside_unit_interval"] = {c: int(sum((a["scores_" + c].notna() &
                                                      ~a["scores_" + c].between(0, 1)).sum() for a in aligned))
                                                 for c in SCORES[1:]}
        report["sources"][role] = dict(file=item, quality=quality)
        types = ({name: replay["types"][name] for name in aligned[0] if name in replay["types"]}
                 if replay else audit_fields(population, aligned, role, report["fields"],
                                             ["development_" + f for f in RESPONSE_FIELDS]))
        report["types"].update(types)
        report["raw_inventory"][role] = {
            field: field_disposition(field, role, report["fields"]) for field in pd.read_csv(path, nrows=0)}
        for i in range(2):
            frames[i] = pd.concat([frames[i], aligned[i][list(types)]], axis=1, verify_integrity=True)
        print(f"{role}: {len(types)} señales elegibles", flush=True, file=sys.stderr)

    aligned = delayed_application(paths["development"], partitions)
    types = ({name: replay["types"][name] for name in aligned[0] if name in replay["types"]}
             if replay else audit_fields(population, aligned, "response", report["fields"]))
    report["types"].update(types)
    for i in range(2):
        frames[i] = pd.concat([frames[i], aligned[i][list(types)]], axis=1, verify_integrity=True)
    for name, (old, target, keys), features in zip(["train", "validation"], partitions, frames, strict=True):
        if not features.index.equals(keys.index) or not old.index.equals(target.index):
            raise ValueError("Predictores fuera de orden.")
        setattr(population, name, (features, target, keys))
    if replay:
        if (set(report["types"]) != set(replay["types"]) or
                any(report[k] != replay[k] for k in ("train", "validation", "protocol"))):
            raise ValueError("La reconstrucción no concilia con la ronda de referencia.")
        population.info = dict(population.info, payment_audit=payment["audit"], remaining_audit=replay["audit"])
        return replay, population
    report["eligible"] = list(report["types"])
    report["audit"] = digest(report)
    population.info = dict(population.info, payment_audit=payment["audit"], remaining_audit=report["audit"])
    folder = ROOT / "reports/004-restantes" / report["audit"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    return report, population


def recipe(base, number, fields, kinds):
    numeric = dict(columns=[], steps=["identity:v1"])
    neutral = dict(columns=[], steps=["bins:v1", "woe:v2"], woe=POLICY)
    for field, policy in fields:
        (neutral if policy == "woe" or kinds[field] == "categorical" else numeric)["columns"].append(field)
    branches = {"base": dict(base["branches"]["base"])}
    if numeric["columns"]:
        branches["numerico"] = numeric
    if neutral["columns"]:
        branches["woe"] = neutral
    return dict(base, recipe=f"restantes-{number:03d}:v1", reference=base["recipe"],
                hypothesis="Contrastar " + ", ".join(field for field, _ in fields), branches=branches)


def family(field):
    if field.startswith("development_"):
        name = field.removeprefix("development_")
        return "mora" if name.split("_media3")[0].split("_cambio3")[0] in MORA + ["vencido_sobre_saldo", "rango_mora"] else "gestion"
    return field.split("_")[0]


class RemainingRound(PairedRound):
    prefix = "restantes-v1-"
    section = "remaining"

    def __init__(self, tracker, report, reference):
        super().__init__(tracker, report, reference)
        self.fields = []
        self.parents = {}

    def start(self, run, config):
        super().start(run, config)
        self.tracker.client.set_tag(run, "variables", ", ".join(field for field, _ in self.fields[-1]))

    def curves(self, run, y, scores):
        self.scores.append(scores.astype(np.float64, copy=False))
        fpr, tpr, _ = roc_curve(y, scores)
        take = np.linspace(0, len(fpr) - 1, min(len(fpr), 301), dtype=int)
        obs, pred = calibration_curve(y, scores, strategy="quantile", n_bins=10)
        for x, ys, col, mode in [(fpr[take], tpr[take], 1, "lines"), (pred, obs, 2, "lines+markers")]:
            self.figure.add_scatter(x=x, y=ys, col=col, row=1, name=self.codes[-1],
                                    legendgroup=self.codes[-1], showlegend=col == 1, mode=mode)

    def subgroups(self, X, ids, y, i, cuts):
        if not self.fields[i]:
            return {}
        observed = X[[field for field, _ in self.fields[i]]].notna().any(axis=1).to_numpy()
        values = {}
        for group, mask in [("with_signal", observed), ("without_signal", ~observed)]:
            values[group + "_rows"] = int(mask.sum())
            if mask.any():
                values[group + "_f1"] = metrics(y[mask], self.scores[i][mask], cuts[i])["f1"]
        return values


def execute_remaining(tracker, runner, report, population):
    reference = CONTROLS[28]
    original, path = tracker.candidate(reference)
    base = json.loads((path.parent / "recipe.json").read_text())
    batch = RemainingRound(tracker, report, reference)
    results, configs = [], []

    def run(fields, parent=0, historical=None):
        i = len(results)
        number = (37 if historical else i + 41) if i else 28
        batch.codes.append(code(number))
        batch.fields.append(fields)
        config = (json.loads((historical.parent / "recipe.json").read_text()) if historical else
                  recipe(base, number, fields, report["types"]) if fields else base)
        if i:
            batch.parents[code(number)] = batch.codes[parent]
            batch.reference = results[parent]["run"]
            if historical is None:
                config["reference"] = configs[parent]["recipe"]
        configs.append(config)
        result, _ = runner(tracker, config, None, None, population.profile, population, batch)
        results.append(result)
        print(f"{code(number)} {result['f1']:.6f} {fields}", file=sys.stderr, flush=True)
        return i

    run([])
    repeated, repeated_path = tracker.candidate(results[0]["run"])
    verify_reference(original, repeated, json.loads((path.parent / "estimator.json").read_text()),
                     json.loads((repeated_path.parent / "estimator.json").read_text()))
    tracker.compare(results[0]["run"], reference)
    original_application, application_path = tracker.candidate("48b9282c1a184570b0e10d5d2a3098d3")
    i = run([(APPLIED, "native")], historical=application_path)
    repeated_application, rec_path = tracker.candidate(results[i]["run"])
    verify_reference(original_application, repeated_application,
                     json.loads((application_path.parent / "estimator.json").read_text()),
                     json.loads((rec_path.parent / "estimator.json").read_text()))
    for field, kind in report["types"].items():
        if field == APPLIED:
            continue
        j = run([(field, "woe" if kind == "categorical" else "native")])
        if field == APPLIED + "_m2":
            batch.secondary = {batch.codes[j]: code(37)}
        if field.startswith("profile_") and kind == "numeric":
            run([(field, "woe")])

    _, y, keys = population.validation
    def limits(pairs):
        indices = list(dict.fromkeys(i for pair in pairs for i in pair))
        preds = [batch.scores[i] >= results[i]["threshold"] for i in indices]
        return paired_intervals(clients(keys).to_numpy(), y.to_numpy(), preds,
                                pairs=[(indices.index(a), indices.index(b)) for a, b in pairs])

    screening = limits([(i, 0) for i in range(len(results))])
    best = {}
    for i in sorted(range(1, len(results)), key=lambda i: results[i]["f1"], reverse=True):
        if screening[i, 0] > 0 and batch.codes[i] != code(37):
            best.setdefault(family(batch.fields[i][0][0]), i)
    selected = next(iter(best.values()), 0)
    for i in list(best.values())[1:]:
        extra = run(batch.fields[selected] + batch.fields[i], parent=selected)
        if limits([(extra, selected)])[0, 0] > 0:
            selected = extra

    if len(batch.fields[selected]) > 1:
        initial = selected
        simpler = []
        for dropped in batch.fields[initial]:
            subset = [field for field in batch.fields[initial] if field != dropped]
            check = run(subset, parent=initial)
            if limits([(check, initial)])[0, 1] >= 0:
                simpler.append(check)
        if simpler:
            selected = max(simpler, key=lambda i: results[i]["f1"])

    report_out = batch.publish(population, [])
    report_out.update(selected=batch.codes[selected], fields=batch.fields[selected],
                      runs_fields={c: fs for c, fs in zip(batch.codes, batch.fields, strict=True)})
    return report_out
