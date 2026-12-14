"""Auditoría de cobertura histórica de cuota en las filas seleccionadas."""

import json

import pandas as pd

from catalog.datasets import ROOT, resolve
from contracts.recipe import load
from pipelines.cache import digest
from preparation.payment_behavior import COMPONENT, SIGNALS, behavior, read_payments
from sampling.population import select
from sampling.selection import clients
from shared.provenance import SERVICE, code_hashes, fingerprint
from shared.schema import PERIOD
from validation.feature_stats import correlations, describe, divergence, intervals


def summary(block, keys):
    support = block.support
    if not (block.full + block.partial + block.zero).equals(support):
        raise ValueError("Los conteos de pagos no concilian.")
    if not support.between(0, 6).all() or not keys.index.equals(block.index):
        raise ValueError("Soporte o alineación incorrectos.")
    return dict(rows=len(block), clients=int(clients(keys).nunique()),
                clients_with_support=int(clients(keys[support.gt(0)]).nunique()),
                complete=int(support.eq(6).sum()), partial=int(support.between(1, 5).sum()),
                absent=int(support.eq(0).sum()), censored=int(block.censored.sum()),
                no_other=int(block.other_seen.eq(0).sum()),
                other_unusable=int((block.other_seen.gt(0) & block.other_support.eq(0)).sum()),
                months={k: int(block[k].sum()) for k in ["support", "full", "partial", "zero"]})


def diagnostics(population, train, valid, base):
    x, y, _ = population.train
    stats = {}
    combined = pd.concat([x[base], train[SIGNALS]], axis=1)
    corr = combined.corr(method="spearman")
    periods = {}
    for data, frame in [(population.train, train), (population.validation, valid)]:
        for month, block in frame.groupby(data[2][PERIOD]):
            periods[month] = summary(block, data[2].loc[block.index])
    for name in SIGNALS:
        scheme = intervals(train[name])
        reference = describe(train[name], scheme)
        monthly = {}
        for data, frame in [(population.train, train), (population.validation, valid)]:
            for month, block in frame.groupby(data[2][PERIOD]):
                counts = describe(block[name], scheme)
                monthly[month] = dict(observed=counts["observed"], distinct=counts["distinct"],
                                      js_bits=divergence(reference["shares"], counts["shares"])["js"])
        stats[name] = dict(association=correlations(train[name], y), monthly=monthly,
                           spearman=corr[name].drop(index=name).dropna().to_dict())
    return stats, periods


def audit_payments(base):
    profile = load(SERVICE / "population.toml")
    dataset = resolve(profile["dataset"])
    population = select(dataset, profile)
    if population.internal or profile["split"]["validation"] != ["202311"]:
        raise ValueError("Se requiere noviembre como validación externa.")
    source = dataset.manifest["inputs"]["history"]
    root = ROOT / "data/raw"
    path = root / source["file"]
    if fingerprint(path, root) != source:
        raise ValueError("La fuente de pagos cambió respecto de la preparación.")
    keys = [population.train[2], population.validation[2]]
    customers = pd.Index(pd.concat([clients(k) for k in keys]).unique())
    start = (pd.Period(keys[0][PERIOD].min(), freq="M") - 6).strftime("%Y%m")
    history, quality = read_payments(path, customers, start, "202311")
    train, valid = [behavior(k, history) for k in keys]
    del history
    stats, periods = diagnostics(population, train, valid, base)
    evidence = quality.get("distinct_payments", 0) > 0 and quality.get("multiple_pct_consistent", 0) > 0
    eligible = [name for name in SIGNALS if evidence and train[name].nunique() > 1]
    report = dict(component=COMPONENT, version=dataset.directory.name, source=source, profile=profile,
                  train_hash=population.info["train_hash"], evaluation_hash=population.info["evaluation_hash"],
                  code=code_hashes("preparation/payment_behavior.py", "preparation/features.py",
                                   "evaluation/payment_audit.py", "validation/feature_stats.py"),
                  quality=quality, signals=stats, months=periods, eligible=eligible,
                  assumption="Importes mensuales atribuibles a la obligación y disponibles al cierre.")
    report["audit"] = digest(report)
    folder = ROOT / "reports/004-pagos" / report["audit"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
                                       encoding="utf-8")
    return report, population, train, valid
