"""Auditoría reproducible de perfiles comerciales y financieros."""

import json

import pandas as pd
from openpyxl import load_workbook

from catalog.datasets import ROOT, resolve
from contracts.recipe import load
from pipelines.cache import digest
from preparation.profiles import (AVAILABLE, COMPONENT, FEATURES, FIELDS, RATIO, TENURE,
                                  attach, coverage, prepare_profiles, snapshot)
from sampling.population import select
from sampling.selection import clients
from shared.provenance import SERVICE, code_hashes, fingerprint
from shared.schema import CLIENT, PERIOD
from validation.feature_stats import describe, divergence, intervals


def definitions(path):
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet, = (s for s in book if "master_customer" in s.title)
        return {r[0]: r[2] for r in sheet.values if r[0] in FIELDS and r[0] != CLIENT}
    finally:
        book.close()


def drift(train, validation, population):
    result = []
    for field in [*FEATURES, AVAILABLE]:
        bins = intervals(train[field])
        baseline = describe(train[field], bins)["shares"]
        for frame, data in [(train, population.train), (validation, population.validation)]:
            for month, block in frame.groupby(data[2][PERIOD]):
                stats = describe(block[field], bins)
                result.append(dict(feature=field, month=month, observed=stats["observed"],
                                   rows=len(block), js_bits=divergence(baseline, stats["shares"])["js"]))
    return result


def audit():
    profile = load(SERVICE / "population.toml")
    data = resolve(profile["dataset"])
    population = select(data, profile)
    if population.internal or profile["split"]["validation"] != ["202311"]:
        raise ValueError("Se requiere la validación externa de noviembre.")
    path, = (ROOT / "data/raw").rglob("*master_customer*.csv")
    dictionary, = (ROOT / "data/raw").rglob("Metadata.xlsx")
    metadata = definitions(dictionary)
    raw = pd.read_csv(path, dtype="string", usecols=FIELDS, keep_default_na=False)
    period = raw.year.str.strip() + raw.month.str.strip().str.zfill(2)
    raw = raw.loc[period.lt("202311") & period.str.fullmatch(r"\d{6}")].copy()
    history, quality = prepare_profiles(raw)
    keys = pd.concat([pd.read_csv(data.directory / f"{role}.csv", dtype="string", usecols=["ID", PERIOD])
                      for role in ("train", "validation")], ignore_index=True)
    snapshots = {m: snapshot(history, m) for m in keys[PERIOD].unique()}
    full = attach(keys, snapshots)
    rows = coverage(keys, full, "development")
    available_months = period.loc[raw.index]
    raw[CLIENT] = raw[CLIENT].str.strip()
    for row in rows:
        group = keys.loc[keys[PERIOD].eq(row["month"])]
        ids = clients(group)
        if row["unit"] == "clientes":
            ids = ids.drop_duplicates()
        prior = available_months.lt(row["month"])
        row["source_months"] = sorted(available_months[prior].unique().tolist())
        row["previous_matches"] = int(ids.isin(raw.loc[prior, CLIENT]).sum())
    train, valid = [attach(part[2], snapshots) for part in (population.train, population.validation)]
    rows += coverage(population.train[2], train, "selected")
    rows += coverage(population.validation[2], valid, "selected")
    eligible = []
    for name, fields in [(TENURE, ["f_vinc"]), (RATIO, ["egresos_mes", "total_ing"])]:
        described = all(metadata.get(f) for f in fields)
        if name == RATIO:
            described = described and all("mensual" in metadata[f].lower() for f in fields)
        if described and train[name].nunique() > 1:
            eligible.append(name)
    provenance = dict(component=COMPONENT, window=6, cutoff="strictly_prior_month",
                      assumption="Cierre disponible al mes siguiente. Montos mensuales en unidad común.",
                      source=fingerprint(path, ROOT), metadata=fingerprint(dictionary, ROOT),
                      code=code_hashes("preparation/profiles.py", "evaluation/profile_audit.py"),
                      version=data.directory.name, profile=profile,
                      train_hash=population.info["train_hash"], evaluation_hash=population.info["evaluation_hash"])
    report = dict(provenance=provenance, definitions=metadata, quality=quality, coverage=rows,
                  drift=drift(train, valid, population), eligible=eligible,
                  excluded=[f for f in FEATURES if f not in eligible])
    report["audit"] = digest(report)
    folder = ROOT / "reports/004-perfiles" / report["audit"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "audit.json").write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
                                       encoding="utf-8")
    return report, population, train, valid
