"""Proyecta contexto anterior al periodo de gestión y publica evidencia agregada."""

import argparse
import hashlib
import json
import os
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

from preparation.features import CUTOFF, DUE, HISTORY, PAYMENT, clean_months, dates, pair_keys
from preparation.profiles import DATE, FIELDS, RATIO, prepare_profiles
from preparation.remaining import read_source
from shared.schema import CLIENT

BALANCES = ["dias_mora_fin", "saldo_capital", "endeudamiento"]
OPTIONS = [f"alter_posible{position}_2" for position in (1, 2, 3)]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def output(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            json.dump(value, stream, ensure_ascii=False, allow_nan=False)
            stream.flush()
            os.replace(temp, path)
        finally:
            if temp.exists():
                temp.unlink()


def payments(path, pairs, previous):
    parts = []
    stats = Counter()
    for frame in pd.read_csv(path, usecols=HISTORY, dtype="string", keep_default_na=False, chunksize=35000):
        cut = dates(frame[CUTOFF], cutoff=True)
        frame = frame[cut.dt.to_period("M").eq(previous)].copy()
        if frame.empty:
            continue
        frame["pair"] = pair_keys(frame)
        frame = frame[frame["pair"].isin(pairs)].copy()
        frame["fecha_hecho"] = cut.loc[frame.index].dt.strftime("%Y-%m-%d")
        clean = clean_months(frame, stats)
        parts.append(clean.assign(fecha_hecho=frame["fecha_hecho"]))
    if not parts:
        return {}, dict(stats)
    all_rows = pd.concat(parts, ignore_index=True)
    repeated = all_rows.duplicated("pair", keep=False)
    stats["ambiguous"] = int(repeated.sum())
    return all_rows[~repeated].set_index("pair").to_dict("index"), dict(stats)


def prepare(args):
    cutoff = pd.Timestamp(date.fromisoformat(args.periodo + "-01"))
    previous = cutoff.to_period("M") - 1
    with closing(sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        batch = db.execute("SELECT id,huella FROM lotes WHERE periodo=? ORDER BY id DESC LIMIT 1",
                           (args.periodo,)).fetchone()
        if batch is None:
            raise ValueError("El periodo no tiene un lote publicado.")
        keys = db.execute("SELECT cliente,original,actual FROM scores WHERE lote=? ORDER BY cliente,original,actual",
                          (batch[0],)).fetchall()
    sources = {"base_etiquetada": args.desarrollo, "cuotas_pagos": args.maestra, "perfil": args.perfiles}
    signatures = {key: digest(path) for key, path in sources.items()}
    ids = pd.Series(["#".join(key) for key in keys])
    development, dev_stats = read_source(args.desarrollo, "development", ids,
                                         {previous.strftime("%Y%m")}, BALANCES, OPTIONS)
    dev = development.set_index("key").to_dict("index")
    history, pay_stats = payments(args.maestra, {f"{client}#{actual}" for client, _, actual in keys}, previous)
    raw_profiles = pd.read_csv(args.perfiles, usecols=FIELDS, dtype="string", keep_default_na=False)
    profiles, profile_stats = prepare_profiles(raw_profiles)
    profiles = profiles[(profiles[DATE] < cutoff) & (profiles[DATE] >= cutoff - pd.DateOffset(months=6))]
    profile = profiles.drop_duplicates(CLIENT, keep="last").set_index(CLIENT).to_dict("index")
    if signatures != {key: digest(path) for key, path in sources.items()}:
        raise ValueError("Una fuente cambió durante la preparación.")
    counts = Counter()
    rows = []
    previous_date = previous.end_time.date().isoformat()
    for client, original, actual in keys:
        historical = dev.get(f"{client}#{original}#{actual}", {})
        pay = history.get(f"{client}#{actual}", {})
        financial = profile.get(client, {})
        facts = {}
        for names, data, source, day in (
            (BALANCES, historical, "base_etiquetada", previous_date),
            ([DUE, PAYMENT], pay, "cuotas_pagos", pay.get("fecha_hecho")),
            ([RATIO], financial, "perfil", financial[DATE].date().isoformat() if financial else None),
        ):
            for name in names:
                value = data.get(name)
                if pd.notna(value) and value >= 0:
                    facts[name] = {"valor": float(value), "corte": day, "fuente": source}
                    counts[name] += 1
        antecedents = [
            {"opcion": str(historical[name]), "fecha": previous_date, "fuente": "base_etiquetada",
             "exposicion": "desconocida"}
            for name in OPTIONS if pd.notna(historical.get(name))
        ]
        rows.append({"cliente": client, "original": original, "actual": actual,
                     "hechos": facts, "antecedentes": antecedents})
    document = {"periodo": args.periodo, "lote_huella": batch[1], "sintetico": False, "filas": rows}
    output(args.salida, document)
    manifest = {"periodo": args.periodo, "filas": len(rows), "sha256": digest(args.salida),
                "fuentes": signatures, "cobertura": dict(counts),
                "calidad": {"desarrollo": dev_stats, "pagos": pay_stats, "perfil": profile_stats}}
    output(args.salida.with_suffix(".manifest.json"), manifest)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--periodo", required=True)
    for name in ("db", "desarrollo", "maestra", "perfiles", "salida"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    manifest = prepare(parser.parse_args())
    print(json.dumps({"periodo": manifest["periodo"], "filas": manifest["filas"],
                      "cobertura": manifest["cobertura"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
