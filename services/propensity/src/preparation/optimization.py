"""Matrices compartidas para las referencias y la confirmación de la 005."""

from copy import deepcopy
from time import perf_counter

import pandas as pd

from catalog.datasets import ROOT, resolve
from contracts.population import default_profile
from contracts.recipe import load
from preparation.acceptance import classify
from preparation.payment_behavior import OTHER, behavior, read_payments
from preparation.remaining import ids, read_source
from sampling.population import select, take
from sampling.selection import Sampler, clients
from shared.provenance import SERVICE, fingerprint
from shared.schema import CLIENT, EVENT, OBLIGATION, ORIGINAL, PERIOD, TARGET, submission_ids

FIELDS = {"history": ["producto", "segmento"],
          "development": ["dias_mora_fin", "descripcion_ranking_mejor_ult", "desc_alternativa1"]}


def previous(keys, raw, role):
    month = keys[PERIOD].map({m: (pd.Period(m, freq="M") - 1).strftime("%Y%m")
                              for m in keys[PERIOD].unique()})
    idx = pd.MultiIndex.from_arrays([month, ids(keys, role)])
    result = raw.set_index(["month", "key"])[FIELDS[role]].reindex(idx)
    return result.set_axis(keys.index).add_prefix(role + "_")


def prepare():
    start = perf_counter()
    profile = load(SERVICE / "population.toml")
    data = resolve(profile["dataset"])
    full = select(data, default_profile(data.name))
    expected = deepcopy(full.profile)
    expected["sampling"]["train"] = dict(strategy="grouped", group_by="cliente", fraction=.2, seed=42)
    if profile != expected:
        raise ValueError("Se requiere el perfil de la ronda 4.5.")
    root = ROOT / "data/raw"
    paths = {}
    for role in FIELDS:
        source = data.manifest["inputs"][role]
        paths[role] = root / source["file"]
        if fingerprint(paths[role], root) != source:
            raise ValueError(f"Cambió la fuente {role}.")
    keys = [full.train[2], full.validation[2]]
    customers = pd.Index(pd.concat([clients(k) for k in keys]).unique())
    history, stats = read_payments(paths["history"], customers, "202302", "202311", chunk_size=90000)
    extras = [behavior(k, history)[[OTHER]] for k in keys]
    del history
    months = ["202307", "202308", "202309", "202310"]
    for role, numeric, categories in [("development", ["dias_mora_fin"], FIELDS["development"][1:]),
                                      ("history", [], FIELDS["history"] + ["marca_pago"])]:
        identifiers = pd.Index(pd.concat([ids(k, role) for k in keys]).unique())
        raw, stats[role] = read_source(paths[role], role, identifiers, months, numeric, categories)
        for index, k in enumerate(keys):
            extras[index] = pd.concat([extras[index], previous(k, raw, role)], axis=1, verify_integrity=True)
        del raw
    for role, extra in zip(("train", "validation"), extras, strict=True):
        x, y, k = getattr(full, role)
        if not x.index.equals(extra.index):
            raise ValueError("Cruce desalineado.")
        setattr(full, role, (pd.concat([x, extra], axis=1, verify_integrity=True), y, k))
    sampled = select(data, profile)
    pos = Sampler(profile["sampling"]["train"]).positions(full.train[2], full.train[1])
    subset = take(full.train, pos)
    if not subset[2].equals(sampled.train[2]) or not sampled.validation[2].equals(full.validation[2]):
        raise ValueError("Muestra incompatible.")
    sampled.train, sampled.validation = subset, full.validation
    stats["prepare_seconds"] = perf_counter() - start
    return sampled, full, stats


def responses(dataset, partition):
    """Datos agregables de negocio. Se consultan fuera del ajuste."""
    _, y, keys = partition
    path = ROOT / "data/raw" / dataset.manifest["inputs"]["development"]["file"]
    columns = [CLIENT, ORIGINAL, OBLIGATION, PERIOD, TARGET, EVENT]
    with pd.read_csv(path, usecols=columns, dtype="string", chunksize=40000) as blocks:
        raw = pd.concat([b.loc[b[PERIOD].isin(keys[PERIOD].unique())] for b in blocks], ignore_index=True)
    raw["ID"] = submission_ids(raw)
    events = classify(raw).set_index([PERIOD, "ID"])
    if not events.index.is_unique:
        raise ValueError("Eventos duplicados.")
    selected = events.loc[pd.MultiIndex.from_frame(keys[[PERIOD, "ID"]])].set_axis(keys.index)
    if not selected[TARGET].astype(int).eq(y).all():
        raise ValueError("Respuestas desalineadas.")
    return selected[["accepted", "known"]].assign(positive=y, month=keys[PERIOD])
