"""Conciliar una versión con las bases originales sin imprimir identificadores."""

import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd

PERIOD = "fecha_var_rpta_alt"
TARGET = "var_rpta_alt"
IDS = ["nit_enmascarado", "num_oblig_orig_enmascarado", "num_oblig_enmascarado"]
MONTHS = {
    "train": ["202308", "202309", "202310"],
    "validation": ["202311"],
    "test": ["202312"],
    "oot": ["202401"],
}


def read_base(path, labeled):
    columns = [*IDS, PERIOD] + ([TARGET] if labeled else [])
    data = pd.read_csv(path, usecols=columns, dtype=str, keep_default_na=False)
    data["ID"] = data[IDS[0]].str.cat([data[IDS[1]], data[IDS[2]]], sep="#")
    return data.drop(columns=IDS)


def reconcile(directory, source):
    report = json.loads((directory / "manifest.json").read_text())
    paths = {}
    for key, info in report["inputs"].items():
        paths[key] = source / info["file"]
        with paths[key].open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != info["sha256"]:
                raise ValueError(f"Fuente modificada en {key}.")
    development = read_base(paths["development"], True)
    january = read_base(paths["oot"], False)
    template = pd.read_csv(paths["template"], usecols=["ID"], dtype=str)
    counts = {}
    for name, periods in MONTHS.items():
        frame = pd.read_csv(directory / f"{name}.csv", dtype={PERIOD: str, TARGET: str})
        traced = ["ID", PERIOD]
        if name == "oot":
            expected = january
            if not template["ID"].equals(frame["ID"]):
                raise ValueError("El orden de enero no coincide con la plantilla.")
        else:
            expected = development[development[PERIOD].isin(periods)]
            traced.append(TARGET)
        if set(frame.columns) != set(traced + report["predictors"]) or set(frame[PERIOD]) != set(periods):
            raise ValueError(f"Esquema o periodos incorrectos en {name}.")
        actual = frame[traced].set_index(["ID", PERIOD]).sort_index()
        original = expected.set_index(["ID", PERIOD]).sort_index()
        if not actual.index.is_unique or not actual.equals(original):
            raise ValueError(f"Diferencias en claves o respuestas de {name}.")
        counts[name] = len(frame)
    if sum(counts.values()) != len(development) + len(january):
        raise ValueError("Hay filas sin conciliar.")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--input", type=Path, default=Path("data/raw"))
    args = parser.parse_args()
    print(json.dumps(reconcile(args.directory, args.input)))
