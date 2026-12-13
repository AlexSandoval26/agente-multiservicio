"""Escenarios de entrenamiento. Solo conteos agregados, sin modificar etiquetas."""

import json
from pathlib import Path

import pandas as pd

from exploration.scenarios import scenarios
from shared.provenance import fingerprint
from shared.report_paths import EDA, eda_file
from shared.schema import CLIENT, EVENT, KEY, ORIGINAL, TARGET, check_submission


def main():
    report = json.loads(eda_file(EDA, "findings").read_text())
    quality = json.loads(eda_file(EDA, "quality").read_text())
    for role in ("training", "oot"):
        name = report[role]
        path = Path(report["input"]) / name
        table = next(t for t in quality["tables"] if t["file"] == name)
        if fingerprint(path, Path(report["input"]))["sha256"] != table["sha256"]:
            raise ValueError("La fuente cambió. Regenerar el EDA.")
        cols = KEY + [ORIGINAL] + ([TARGET, EVENT] if role == "training" else [])
        frame = pd.read_csv(path, usecols=cols, dtype="string", keep_default_na=False)
        if len(frame) != table["rows"] or table["key_metrics"]["excluded_rows"]:
            raise ValueError("Revisar filas o claves incompletas.")
        repeated = frame[frame.duplicated(KEY, keep=False)]
        print(role, "grupos repetidos", repeated.groupby(KEY).ngroups,
              "filas extra al añadir obligación original", frame.duplicated(KEY + [ORIGINAL]).sum())
        if role == "oot":
            template, = Path(report["input"]).rglob("sample_submission.csv")
            ids = pd.read_csv(template, usecols=["ID"], dtype="string", keep_default_na=False)["ID"]
            print("ID únicos conciliados", len(ids), "posiciones diferentes", check_submission(frame, ids))
        if role == "training":
            print("Grupos con etiquetas distintas", repeated.groupby(KEY)[TARGET].nunique().gt(1).sum())
            clients = frame[CLIENT].nunique()
            for scenario, rows, count, ones in scenarios(frame):
                totals = [f"{n:,}".replace(",", ".") for n in (rows, count, clients - count)]
                rate = f"{ones / rows:.2%}".replace(".", ",") if rows else "Sin filas"
                print("| " + " | ".join([scenario, *totals, rate]) + " |")


if __name__ == "__main__":
    main()
