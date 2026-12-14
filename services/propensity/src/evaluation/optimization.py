"""Comparación pareada, búsqueda acotada y confirmación de la 005."""
import fcntl
import json
import re
import sys
from itertools import permutations
from uuid import uuid4

import joblib
import numpy as np
import pandas as pd

from contracts.optimization import LIMIT, settings, variants
from contracts.recipe import validate
from evaluation.profile_round import paired_intervals, verify_reference
from evaluation.remaining_round import POLICY, RemainingRound
from evaluation.rounds import publish_gaps
from pipelines.cache import digest
from preparation.optimization import responses
from sampling.selection import clients
from shared.provenance import fingerprint
from tracking.local import EXPERIMENTS, Tracker, source

RANK = "development_descripcion_ranking_mejor_ult"
PAY = "frecuencia_pago_positivo_6m"
LATE = "development_dias_mora_fin"


def groups(x):
    yield RANK, x[RANK]
    yield PAY, x[PAY].astype(float)
    yield LATE, pd.cut(x[LATE], [-np.inf, 0, 14, 79, np.inf],
                       labels=["<=0", "1-14", "15-79", ">79"])
    yield "cambio_cuota_1m", np.sign(x.cambio_cuota_1m.astype(float))
    for field in ("history_segmento", "history_producto", "development_desc_alternativa1",
                  "meses_pago_observado_6m", "cobertura_otras_obligaciones_6m"):
        yield field, x[field]


def summarize(x, events, scores):
    tables = []
    for field, values in groups(x):
        key = values.astype("string").fillna("Sin dato")
        grouped = events.assign(group=key, **scores).groupby(["month", "group"])
        table = grouped.agg(rows=("positive", "size"), known=("known", "sum"),
                            accepted=("accepted", "sum"), positives=("positive", "sum"),
                            **{code: (code, "mean") for code in scores})
        table["exposure"] = table.known / table.rows
        table["acceptance"] = table.accepted / table.known.where(table.known > 0)
        table["positive_rate"] = table.positives / table.rows
        tables.append(table.reset_index().assign(field=field))
    return pd.concat(tables, ignore_index=True)


def review(table, code):
    data = table.set_index(["field", "group"])
    issues = []
    for field, high, low in [(RANK, "ACEPTA ALTERNATIVA", "NO ACEPTA ALTERNATIVA"),
                             (PAY, "1.0", "0.0"), (LATE, "1-14", ">79")]:
        for metric in ("acceptance", "positive_rate", code):
            values = data[metric]
            if not values.get((field, high), np.nan) > values.get((field, low), np.nan):
                issues.append(f"Revisar {field} ({metric})")
    return ", ".join(issues)


def choose(rows, bounds, final):
    valid = [r for r in rows if not r["issue"]]
    if not valid:
        return []

    def tie(r):
        return r["variables"], r["predict_seconds"], r["code"]
    best = min(valid, key=lambda r: (-r["f1"], *tie(r)))
    pool = []
    for r in valid:
        if r is best:
            continue
        lo, hi = bounds[r["code"], best["code"]]
        if lo <= 0 <= hi:
            pool.append(r)
        else:
            r["reason"] = "Intervalo frente a la líder excluye cero"
    if final:
        return [min([best, *pool], key=lambda r: (r["sources"], r["variables"],
                                                abs(r["f1_gap"]), *tie(r)[1:]))]
    return [best] + sorted(pool, key=lambda r: (abs(r["f1_gap"]), *tie(r)))[:1]


def read(path):
    return json.loads(path.read_text())


def save(path, state):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False))
    tmp.replace(path)


# Las nueve primeras referencias terminaron antes de corregir el gráfico ROC.
# Solo se admite esa revisión para reproducir predicciones, nunca para congelar.
INITIAL = "references-v1-984cec0a1d9d47f2a3b73da4a74ff257"


def revision(round_id):
    files = source()
    if round_id == INITIAL:
        files["src/evaluation/optimization.py"] = "b9abbfcf2cfe721a9d121d31ba3ce7a4a3e2645ae85b6180337a11ec619ac80b"
        if digest(files) != "1101cc69bb591693d779587996d94cdaa060b95b2c60f15a07074c48c3e10896":
            raise ValueError("Cambió el código de ajuste de la ronda inicial.")
    return files


def reload_model(tracker, record):
    run = record.info.run_id
    if record.data.tags["round"] != INITIAL:
        return tracker.load(run)[0]
    _, folder = tracker.candidate(run)
    info = read(folder / "metadata.json")
    files = revision(INITIAL)
    path = folder / "pipeline.joblib"
    if (digest(info) != record.data.params["candidate"] or info["code"] != digest(files)
            or read(folder.parent / "code.json") != files
            or fingerprint(path, folder)["sha256"] != info["sha256"]):
        raise ValueError("Referencia inicial alterada.")
    return joblib.load(path)


def artifact(tracker, run, name="recipe"):
    record, folder = tracker.candidate(run)
    obj = read(folder.parent / (name + ".json"))
    if name == "recipe" and digest(obj) != record.data.params["recipe_sha256"]:
        raise ValueError("Receta alterada.")
    return obj


def configs(tracker, cfg, stage, parent):
    if stage == "tuning":
        for run in parent["selected"]:
            control = tracker.client.get_run(run).data.tags["control"]
            for recipe in variants(artifact(tracker, run), cfg):
                yield control, recipe, run
        return
    bases = {}
    for control, run in cfg["controls"].items():
        old = tracker.client.get_run(run)
        if old.data.tags["round"] != "iv-v1-c6e80b66e43349d5a0339cde5cb0bad3":
            raise ValueError("Origen incorrecto.")
        bases[control] = artifact(tracker, run)
        recipe = bases[control]
        if (old.data.tags["experiment_code"] != f"EXP-{control}"
                or recipe["seed"] != cfg["seed"] or recipe["model"] != "lightgbm:v1"
                or recipe["branches"]["woe"]["woe"] != POLICY):
            raise ValueError("Control o transformación incompatible.")
        yield control, recipe, run
    if stage == "confirmation":
        for run in parent["selected"]:
            yield tracker.client.get_run(run).data.tags["control"], artifact(tracker, run), run
        return
    for algo in ("catboost", "xgboost"):
        for control, base in bases.items():
            yield control, dict(base, model=algo + ":v1", recipe=f"{algo}-{control}:v1",
                                hypothesis=f"Comparar {algo} con LightGBM para EXP-{control}.",
                                reference=base["recipe"]), cfg["controls"][control]


class Batch:
    def __init__(self, tracker, state):
        self.tracker = tracker
        self.state = state
        self.scores = {}

    def start(self, run, config):
        for key, value in dict(round=self.state["round"], feature="005", control=self.control,
                               experiment_code=self.code, source_reference=self.origin,
                               parent_round=self.state["parent"] or "004").items():
            self.tracker.client.set_tag(run, key, value)

    def curves(self, run, y, scores):
        self.scores[run] = scores


def check_scale(record, population):
    if (record.info.status != "FINISHED" or record.data.tags["stage"] != "validation"
            or record.data.params["version"] != population.dataset.directory.name
            or any(record.data.params[k] != str(population.info[k])
                   for k in ("train_hash", "evaluation_hash", "protocol"))):
        raise ValueError("Poblaciones o protocolos incompatibles.")


def fit(batch, population, runner, cfg, parent):
    tracker, state = batch.tracker, batch.state
    stage = state["stage"]
    attempts = tracker.client.search_runs([tracker.experiment], f"tags.round = '{state['round']}'")
    finished = {r.data.tags["experiment_code"]: r.info.run_id for r in attempts if r.info.status == "FINISHED"}
    count = len(attempts)
    new = []
    seen = set()
    for control, recipe, origin in configs(tracker, cfg, stage, parent):
        validate(recipe, list(population.train[0]))
        key = digest([recipe["branches"], recipe["model"], recipe.get("params", {})])
        if key in seen:
            continue
        seen.add(key)
        code = stage[:3] + "-" + recipe["recipe"].split(":")[0]
        run = finished.get(code)
        if not run:
            if count >= LIMIT[stage]:
                raise ValueError("Presupuesto agotado para " + stage)
            batch.code, batch.control, batch.origin = code, control, origin
            print(code, file=sys.stderr, flush=True)
            result, _ = runner(tracker, recipe, None, None, population.profile, population, batch)
            run = result["run"]
            count += 1
        record = tracker.client.get_run(run)
        check_scale(record, population)
        if artifact(tracker, run) != recipe:
            raise ValueError("Receta incompatible.")
        if stage == "references" and recipe["model"] == "lightgbm:v1":
            verify_reference(tracker.client.get_run(origin), record,
                             artifact(tracker, origin, "estimator"), artifact(tracker, run, "estimator"))
            tracker.compare(run, origin)
        new.append(run)
    if set(finished.values()) - set(new):
        raise ValueError("Ejecuciones inesperadas en la ronda.")
    return new


def publish(batch, population, new, parent, folder):
    tracker, state = batch.tracker, batch.state
    stage = state["stage"]
    runs = (parent["runs"] if stage == "tuning" else []) + new
    x, target, keys = population.validation
    y = target.to_numpy()
    curves = RemainingRound(tracker, {}, "")
    rows, predictions, scores, records = [], [], {}, []
    for run in runs:
        record = tracker.client.get_run(run)
        check_scale(record, population)
        p, metrics = record.data.params, record.data.metrics
        code = record.data.tags["experiment_code"]
        if run in new:
            records.append(record)
        if run not in batch.scores:
            model = reload_model(tracker, record)
            batch.scores[run] = model.predict_proba(x)[:, 1]
        scores[code] = batch.scores[run]
        predictions.append(scores[code] >= metrics["threshold"])
        predicted = predictions[-1]
        if (np.sum(predicted) != metrics["tp"] + metrics["fp"]
                or np.sum(predicted * y) != metrics["tp"]):
            raise ValueError("Las predicciones no reproducen la matriz.")
        curves.codes.append(code)
        curves.curves(run, y, scores[code])
        rows.append(dict(run=run, code=code, recipe=p["recipe"], model=p["model"],
                         control=record.data.tags["control"], variables=int(p["predictors"]),
                         sources=2, **metrics))
    train = summarize(population.train[0], responses(population.dataset, population.train), {})
    valid = summarize(x, responses(population.dataset, population.validation), scores)
    business = pd.concat([train, valid], ignore_index=True)
    fields = business[["field", "group"]].drop_duplicates()
    complete = fields.merge(business[["month"]].drop_duplicates(), how="cross")
    business = complete.merge(business, how="left", on=["month", "field", "group"])
    for col in ["rows", "known", "accepted", "positives"]:
        business[col] = business[col].fillna(0).astype(int)
    for row in rows:
        row["issue"] = review(valid, row["code"])
        row["reason"] = row["issue"] or "Fuera de cupo por desempate"
    pairs = list(permutations(range(len(rows)), 2))
    intervals = paired_intervals(clients(keys).to_numpy(), y, predictions, pairs=pairs)
    bounds, contrasts = {}, []
    for (i, j), (lo, hi) in zip(pairs, intervals, strict=True):
        a, b = rows[i], rows[j]
        bounds[a["code"], b["code"]] = lo, hi
        contrasts.append(dict(code=a["code"], reference=b["code"], low=lo, high=hi,
                              delta_f1=a["f1"]-b["f1"], delta_gap=a["f1_gap"]-b["f1_gap"]))
    final = stage == "confirmation"
    chosen = choose(rows, bounds, final)
    for i, row in enumerate(chosen):
        row["reason"] = ("Candidata por parsimonia" if final else
                         "Menor brecha absoluta competitiva" if i else "Mayor F1 elegible")
    state.update(report_code=digest(source()), runs=runs, selected=[r["run"] for r in chosen],
                 reasons={r["code"]: r["reason"] for r in rows},
                 status="complete" if chosen else "blocked")
    table = pd.DataFrame(rows)
    outputs = {"comparison.csv": table.to_csv(index=False),
               "business.csv": business.to_csv(index=False),
               "paired.csv": pd.DataFrame(contrasts).to_csv(index=False),
               "curves.html": curves.figure.to_html(include_plotlyjs="cdn")}
    publish_gaps(tracker, records, table)
    for name, content in outputs.items():
        (folder / name).write_text(content)
    for record in records:
        run = record.info.run_id
        baseline = next(r for r in rows if r["control"] == record.data.tags["control"]
                        and r["model"] == "lightgbm:v1" and not r["code"].startswith("tun-"))
        if baseline["run"] != run:
            tracker.compare(run, baseline["run"])
        if stage == "tuning" and record.data.tags["source_reference"] != baseline["run"]:
            tracker.compare(run, record.data.tags["source_reference"])
        for name, content in outputs.items():
            tracker.client.log_text(run, content, name)
        reason = state["reasons"][record.data.tags["experiment_code"]]
        tracker.client.set_tag(run, "decision", reason)
        tracker.client.log_dict(run, state, "decision.json")
        note = record.data.tags.get("mlflow.note.content", "")
        tracker.client.set_tag(run, "mlflow.note.content", note.replace("Decisión pendiente.", reason))
    return state


def execute(root, runner, inputs, stage, origin=None):
    sample, full, stats = inputs
    cfg = settings()
    if (len(sample.train[1]), len(sample.validation[1])) != (70696, 117146):
        raise ValueError("Tamaño incompatible con las referencias de la 004.")
    def signature(name):
        return digest([cfg, revision(name), sample.info["train_hash"], full.info["train_hash"],
                       sample.info["evaluation_hash"], full.info["evaluation_hash"]])
    base = root.parent / "005-optimizacion"
    base.mkdir(exist_ok=True)

    def previous(name):
        if not name:
            return None
        if not re.fullmatch("(references|tuning|confirmation)-v1-[a-f0-9]{32}", name):
            raise ValueError("Identificador de ronda inválido.")
        state = read(base / name / "round.json")
        if state["round"] != name or state["signature"] != signature(name):
            raise ValueError("Ronda incompatible.")
        return state

    with (base / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        parent = previous(origin)
        stages = list(LIMIT)
        index = stages.index(parent["stage"]) if parent else -1
        resume = parent and (stage == parent["stage"] or parent["status"] == "running")
        if resume:
            state, parent = parent, previous(parent["parent"])
        else:
            state = None
            index += 1
        if stage != "all" and stages.index(stage) != index:
            raise ValueError("Indicar ronda previa o reanudar la misma etapa.")
        for step in stages[index:]:
            if parent and parent["status"] != "complete":
                raise ValueError("No se puede avanzar sin selección.")
            population = full if step == "confirmation" else sample
            if not state and parent:
                # Un solo sucesor por etapa, incluso si el proceso se corta antes de publicar.
                children = [read(p) for p in base.glob(step+"-v1-*/round.json")]
                child = next((c for c in children if c["parent"] == parent["round"]), None)
                if child:
                    state = previous(child["round"])
            if not state:
                state = dict(stage=step, round=step+"-v1-"+uuid4().hex, signature=signature(None),
                             status="running", parent=parent and parent["round"], preparation=stats,
                             train_hash=population.info["train_hash"], configuration=cfg,
                             evaluation_hash=population.info["evaluation_hash"])
            folder = base / state["round"]
            folder.mkdir(exist_ok=True)
            path = folder / "round.json"
            if state["status"] == "running":
                print(state["round"], file=sys.stderr, flush=True)
                save(path, state)
                batch = Batch(Tracker(root, EXPERIMENTS[step]), state)
                new = fit(batch, population, runner, cfg, parent)
                publish(batch, population, new, parent, folder)
                save(path, state)
                del batch
            parent, state = state, None
            if stage != "all" or parent["status"] != "complete":
                break
        return parent
