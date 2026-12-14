"""Consultar el catálogo, validar, experimentar y evaluar versiones congeladas."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
import pandas as pd

from catalog.datasets import ROOT, resolve, separate
from contracts.recipe import load, validate
from evaluation.gaps import gaps
from evaluation.metrics import evaluate, performance
from evaluation.payment_audit import audit_payments
from evaluation.payment_round import execute_payments
from evaluation.profile_audit import audit
from evaluation.profile_round import execute as execute_profiles
from evaluation.rounds import Round, enrich
from evaluation.selection import RECENCY, RECENT, SelectionRound, history
from pipelines.build import build, grouped, origins
from pipelines.cache import digest, memory_cache
from preparation.datasets import SPLITS
from sampling.population import select
from shared.schema import PERIOD, TARGET
from tracking.local import Tracker, EXPERIMENTS, NAME
from transformations.woe_report import report as woe_report


def run_recipe(tracker, path, cache, lookup, profile, population=None, batch=None):
    cv = profile.get("cross_validation") if profile else None
    internal = isinstance(cv, dict) and cv.get("strategy") != "none"
    with tracker.start("internal" if internal else "validation") as run:
        if batch:
            batch.start(run, path)
        cfg = path if isinstance(path, dict) else load(path)
        data = lookup(cfg["dataset"]) if population is None else population.dataset
        if cfg["dataset"] != data.name:
            raise ValueError("La receta y la población deben usar el mismo dataset.")
        columns = list(population.train[0]) if population is not None else data.columns
        recipe = validate(cfg, columns)
        if population is None:
            population = select(data, profile)
        tracker.details(run, recipe, data, population)
        directory = cache if population.persistent else None
        predictions = []
        for number, (fit, valid) in enumerate(population.pairs(), 1):
            prefix = f"fold_{number}/" if internal else ""
            fit_hash = (population.info["folds"][number - 1]["train"]["sha256"]
                        if internal else population.info["train_hash"])
            for audit_key in ("profile_audit", "payment_audit", "acceptance_audit", "remaining_audit", "iv_audit"):
                if audit_key in population.info:
                    fit_hash = digest([fit_hash, population.info[audit_key]])
            model = build(recipe, data, directory, run, selection=fit_hash, fold=prefix)
            train_x, train_y = grouped(*fit)
            start = perf_counter()
            # Conservar la matriz de ajuste evita reaplicar el mapa WoE completo a train.
            encoded = model["features"].fit_transform(train_x, train_y)
            model["model"].fit(encoded, train_y)
            fit_seconds = perf_counter() - start
            tracker.woe(run, woe_report(model), prefix)
            params = model["model"].get_params()
            tracker.client.log_dict(run, {k: str(v) for k, v in params.items()}, prefix + "estimator.json")
            tracker.client.log_dict(run, {"steps": origins(model)}, prefix + "steps.json")
            X, y, _ = valid
            start = perf_counter()
            scores = model.predict_proba(X)[:, 1]
            predict_seconds = perf_counter() - start
            predictions.append((y.to_numpy(), scores, X["meses_pago_observado_6m"].to_numpy()))

        targets, probabilities, coverage = (np.concatenate(values) for values in zip(*predictions))
        report, curve = evaluate(targets, probabilities, coverage)
        if not internal:
            train_scores = model["model"].predict_proba(encoded)[:, 1]
            fitted = performance(train_y, train_scores, report["threshold"])
            report.update({"train_" + key: value for key, value in fitted.items()})
            report.update(gaps(report))
            tracker.client.log_metric(run, "fit_seconds", fit_seconds)
            tracker.client.log_metric(run, "predict_seconds", predict_seconds)
            if batch:
                batch.curves(run, targets, probabilities)
        tracker.results(run, report, curve)
        if internal:
            for number, values in enumerate(predictions, 1):
                metrics, _ = evaluate(*values, threshold=report["threshold"])
                tracker.client.log_dict(run, metrics, f"fold_{number}/metrics.json")
                tracker.client.log_metric(run, "fold_f1", metrics["f1"], step=number)
        else:
            loaded = tracker.save(run, model, data, report["threshold"])
            if not np.array_equal(loaded.predict_proba(X)[:, 1], scores):
                raise ValueError("La recarga no reproduce los scores.")
        return dict(run=run, **report), population


def selection(tracker, lookup=resolve):
    batch = SelectionRound(tracker)
    population = select(lookup(batch.profile["dataset"]), batch.profile)
    for config in batch.recipes(population.dataset.columns):
        run_recipe(tracker, config, None, lookup, batch.profile, population, batch)
    return dict(round=batch.id, runs=batch.finish_selection(population))


def train_many(tracker, paths, cache, lookup=resolve, profile=None, batch=None):
    population = None
    results = []
    with memory_cache(enabled=cache is not None and len(paths) > 1):
        for path in paths:
            result, population = run_recipe(tracker, path, cache, lookup, profile, population, batch)
            results.append(result)
    if batch:
        batch.finish()
    return results


def train(tracker, path, cache, lookup=resolve, profile=None):
    return train_many(tracker, [path], cache, lookup, profile)[0]


def final(tracker, version, lookup=resolve):
    with tracker.start("test") as run:
        model, info = tracker.frozen(version)
        data = lookup(info["dataset"])
        if info["version"] != data.directory.name:
            raise ValueError("La versión de datos cambió.")
        tracker.client.log_param(run, "model_version", version)
        frame = pd.read_csv(data.directory / "test.csv", dtype={"ID": "string", PERIOD: "string"})
        if (list(frame) != ["ID", PERIOD, *data.columns, TARGET]
                or set(frame[PERIOD]) != set(SPLITS["test"])
                or frame.duplicated(["ID", PERIOD]).any()):
            raise ValueError("Partición de prueba inválida.")
        X, y, _ = separate(frame, data.columns)
        scores = model.predict_proba(X)[:, 1]
        report, curve = evaluate(y, scores, X["meses_pago_observado_6m"], info["threshold"])
        tracker.results(run, report, curve)
        return dict(run=run, **report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("migrate").add_argument("--apply", action="store_true")
    optimize = sub.add_parser("optimize")
    optimize.add_argument("--stage", required=True, choices=["references", "tuning", "confirmation", "all"])
    optimize.add_argument("--from-round")
    sub.add_parser("batch")
    sub.add_parser("selection")
    for action in ("acceptance-audit", "acceptance-round", "customer-round", "history-rounds"):
        sub.add_parser(action)
    iv = sub.add_parser("iv-round")
    iv.add_argument("reference")
    iv.add_argument("--audit-only", action="store_true")
    sub.add_parser("remaining-audit")
    sub.add_parser("remaining-round")
    sub.add_parser("payment-audit")
    sub.add_parser("payment-round")
    sub.add_parser("profile-audit")
    sub.add_parser("profile-round")
    sub.add_parser("gaps").add_argument("round_id")
    sub.add_parser("catalog").add_argument("dataset")
    sub.add_parser("preview").add_argument("population", type=Path)
    for action in ("validate", "run"):
        command = sub.add_parser(action)
        command.add_argument("recipe", type=Path, nargs="+" if action == "run" else None)
        command.add_argument("--population", type=Path)
        if action == "run":
            command.add_argument("--no-cache", action="store_true")
    compare = sub.add_parser("compare")
    compare.add_argument("run_id")
    compare.add_argument("reference")
    sub.add_parser("freeze").add_argument("run_id")
    sub.add_parser("final").add_argument("version", type=int)
    args = parser.parse_args()
    root = ROOT / "reports/003-experimentos"
    if args.action == "optimize":
        from preparation.optimization import prepare
        inputs = prepare()
        from evaluation.optimization import execute
        result = execute(root, run_recipe, inputs, args.stage, args.from_round)
    elif args.action == "migrate":
        from tracking.migration import migrate
        result = migrate(Tracker(root), args.apply)
    elif args.action in ("acceptance-audit", "acceptance-round", "customer-round", "history-rounds"):
        from evaluation.acceptance_audit import audit_history
        base = history(6) + [RECENCY] + RECENT
        report, population = audit_history(audit_payments(base), base, args.action != "customer-round")
        result = dict(audit=report["audit"], eligible=report["eligible"])
        if args.action != "acceptance-audit":
            from evaluation.history_round import execute_history
            actions = ["acceptance-round", "customer-round"] if args.action == "history-rounds" else [args.action]
            for action in actions:
                result[action] = execute_history(Tracker(root, EXPERIMENTS[action]), run_recipe, report,
                                                 population, action)
    elif args.action == "iv-round":
        from evaluation.remaining_round import audit_remaining
        tracker = Tracker(root, EXPERIMENTS[args.action])
        old, folder = tracker.candidate(args.reference)
        source = old.data.params["remaining_audit"]
        replay = json.loads((ROOT / "reports/004-restantes" / source / "audit.json").read_text())
        if digest({k: v for k, v in replay.items() if k != "audit"}) != source:
            raise ValueError("Auditoría de referencia alterada.")
        base = history(6) + [RECENCY] + RECENT
        report, population = audit_remaining(audit_payments(base), replay)
        from evaluation.iv_round import execute_iv
        result = execute_iv(tracker, run_recipe, old, folder, report, population, args.audit_only)
    elif args.action in ("remaining-audit", "remaining-round"):
        from evaluation.remaining_round import audit_remaining, execute_remaining
        report, population = audit_remaining(audit_payments(history(6) + [RECENCY] + RECENT))
        result = dict(audit=report["audit"], eligible=report["eligible"])
        if args.action == "remaining-round":
            result = execute_remaining(Tracker(root, EXPERIMENTS[args.action]), run_recipe, report, population)
    elif args.action in ("payment-audit", "payment-round"):
        inputs = audit_payments(history(6) + [RECENCY] + RECENT)
        result = inputs[0]
        if args.action == "payment-round":
            result = execute_payments(Tracker(root, EXPERIMENTS.get(args.action, NAME)), run_recipe, inputs)
    elif args.action == "profile-audit":
        result = audit()[0]
    elif args.action == "catalog":
        result = resolve(args.dataset).summary()
    elif args.action == "preview":
        profile = load(args.population)
        result = select(resolve(profile["dataset"]), profile).info
    elif args.action == "validate":
        cfg = load(args.recipe)
        data = resolve(cfg["dataset"])
        result = validate(cfg, data.columns).config
        if args.population:
            result = dict(recipe=result, population=select(data, load(args.population)).info)
    else:
        tracker = Tracker(root, EXPERIMENTS.get(args.action, NAME))
        if args.action == "profile-round":
            result = execute_profiles(tracker, run_recipe, audit())
        elif args.action == "selection":
            result = selection(tracker)
        elif args.action == "gaps":
            result = enrich(tracker, args.round_id)
        elif args.action == "batch":
            batch = Round(tracker)
            runs = train_many(tracker, batch.paths, None, profile=batch.profile, batch=batch)
            result = dict(round=batch.id, runs=runs)
        elif args.action == "run":
            profile = load(args.population) if args.population else None
            cache = None if args.no_cache else ROOT / "data/transformed"
            runs = train_many(tracker, args.recipe, cache, profile=profile)
            result = runs[0] if len(runs) == 1 else runs
        elif args.action == "compare":
            result = tracker.compare(args.run_id, args.reference)
        elif args.action == "freeze":
            result = {"version": tracker.freeze(args.run_id)}
        else:
            result = final(tracker, args.version)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
