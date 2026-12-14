"""Transiciones observadas y elegibilidad definida solo con entrenamiento."""

import json

import pandas as pd

from catalog.datasets import ROOT
from pipelines.cache import digest
from preparation.acceptance import (ACCEPT, APPLIED, CODES, COMPONENT, CROSS, DELAY, FIELDS,
                                    INTEREST, MONTHS, REJECT, classify, history)
from preparation.payment_behavior import AVAILABLE, COUNT, OTHER
from shared.provenance import code_hashes, fingerprint
from shared.schema import CLIENT, EVENT, OBLIGATION, ORIGINAL, PERIOD, TARGET, submission_ids
from validation.feature_stats import correlations, describe, divergence, intervals


def read_events(dataset):
    root = ROOT / "data/raw"
    source = dataset.manifest["inputs"]["development"]
    path = root / source["file"]
    dictionary = json.loads((ROOT / "reports/001-eda/01-inventario/inventory.json").read_text())["dictionary"]
    book = fingerprint(root / dictionary["file"], root)
    definition = dictionary["sheets"]["base_pivot_var_rpta_alt_enmasca"][EVENT]["comment"]
    if (fingerprint(path, root) != source or any(dictionary[k] != v for k, v in book.items())
            or not all(code in definition for code in CODES)):
        raise ValueError("Cambió la fuente o el diccionario de eventos.")
    columns = [CLIENT, ORIGINAL, OBLIGATION, PERIOD, TARGET, EVENT]
    with pd.read_csv(path, usecols=columns, dtype="string", keep_default_na=False, chunksize=40000) as reader:
        events = pd.concat([part.loc[part[PERIOD].between("202308", "202311")] for part in reader],
                           ignore_index=True)
    events = classify(events)
    counts = events.groupby([PERIOD, CLIENT])[EVENT].nunique()
    quality = dict(codes=events[EVENT].value_counts().to_dict(), mixed_client_months=int(counts.gt(1).sum()),
                   client_months=len(counts), unknown=0, inconsistent=0)
    return events, dict(source=source, dictionary=book, definition=definition, quality=quality)


def transitions(keys, y, block, events):
    rows = []
    for month, group in keys.groupby(PERIOD):
        current = events[events[PERIOD].eq(month)]
        indexed = current.set_index(submission_ids(current))
        if not indexed.index.is_unique:
            raise ValueError("Objetivo duplicado.")
        actual = indexed.loc[group.ID]
        actual.index = group.index
        if not actual[TARGET].astype(int).eq(y.loc[group.index]).all():
            raise ValueError("Etiquetas desalineadas.")
        view = block.loc[group.index].assign(client=actual[CLIENT], known=actual.known,
                                             accepted=actual.accepted, positive=actual[TARGET].astype(int))
        view["exposures"] = view[MONTHS].fillna(-1).astype(int)
        view["obligations"] = 1
        # El cliente cuenta una sola vez por mes. En los desgloses por obligación
        # el denominador es cada fila objetivo y puede repetirse el cliente.
        clients = view.groupby("client").agg({**{k: "max" for k in
            ["known", "accepted", "positive", "exposures", ACCEPT, INTEREST, REJECT, APPLIED, DELAY]},
            "obligations": "sum"}).reset_index()
        for frame, fields, unit in [(clients, [ACCEPT, INTEREST, REJECT, APPLIED, DELAY], "cliente"),
                                    (view, ["same", "original", CROSS], "obligación")]:
            for field in fields:
                for (n, prior), g in frame.groupby(["exposures", frame[field].fillna(-1)]):
                    known = int(g.known.sum())
                    rows.append(dict(month=month, field=field, exposures=int(n), previous=int(prior),
                                     unit=unit, clients=int(g.client.nunique()), obligations=int(g.obligations.sum()),
                                     denominator=len(g), positives=int(g.positive.sum()), known=known,
                                     accepted=int(g.accepted.sum()), positive_rate=float(g.positive.mean()),
                                     acceptance_rate=int(g.accepted.sum()) / known if known else None))
    return rows


def audit_history(inputs, base, include_events=True):
    payment, population, train, valid = inputs
    if OTHER not in payment["eligible"]:
        raise ValueError("No se puede reproducir EXP-028.")
    report = dict(payment=payment["audit"], profile=population.profile, version=payment["version"],
                  train_hash=population.info["train_hash"], evaluation_hash=population.info["evaluation_hash"],
                  component="customer-aggregates:v1", transitions=[], signals={},
                  code=code_hashes("preparation/acceptance.py", "evaluation/acceptance_audit.py",
                                   "preparation/payment_behavior.py", "validation/feature_stats.py"))
    fields = [AVAILABLE, COUNT]
    if include_events:
        events, details = read_events(population.dataset)
        report.update(details, component=COMPONENT, maturity="M−1 y M−2 provisionales. Publicación sin confirmar.")
        fields += FIELDS
    blocks = []
    for role, frame in [("train", train), ("validation", valid)]:
        X, y, keys = getattr(population, role)
        if not (keys.index.is_unique and X.index.equals(keys.index) and frame.index.equals(keys.index)):
            raise ValueError("Histórico desalineado.")
        block = frame[[OTHER, AVAILABLE, COUNT]]
        if include_events:
            signals = history(keys, events)
            report["transitions"].extend(transitions(keys, y, signals, events))
            block = pd.concat([block, signals[FIELDS]], axis=1, verify_integrity=True)
        blocks.append(block)
        setattr(population, role, (pd.concat([X, block], axis=1, verify_integrity=True), y, keys))
    fit, target, _ = population.train
    corr = fit[base + [OTHER] + fields].corr(method="spearman")
    for field in fields:
        bins = intervals(fit[field])
        reference = describe(fit[field], bins)
        monthly = {}
        for data, block in zip([population.train, population.validation], blocks, strict=True):
            for month, values in block[field].groupby(data[2][PERIOD]):
                stats = describe(values, bins)
                monthly[month] = dict(rows=len(values), observed=stats["observed"], distinct=stats["distinct"],
                                      js_bits=divergence(reference["shares"], stats["shares"])["js"])
        report["signals"][field] = dict(monthly=monthly, association=correlations(fit[field], target),
                                        spearman=corr[field].drop(index=field).dropna().to_dict())
    report["eligible"] = [f for f in fields if fit[f].nunique() > 1]
    report["audit"] = digest(report)
    folder = ROOT / "reports/004-historia" / report["audit"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False))
    if include_events:
        pd.DataFrame(report["transitions"]).to_csv(folder / "transitions.csv", index=False)
    population.info = dict(population.info, payment_audit=payment["audit"], acceptance_audit=report["audit"])
    return report, population
