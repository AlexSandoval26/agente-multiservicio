"""Escenarios de entrenamiento. Solo conteos agregados, sin modificar etiquetas."""

import json
from pathlib import Path

import pandas as pd

from inventory import fingerprint
from relationships import CLIENT, OBLIGATION
from response import EVENT, PERIOD, TARGET

KEY = [CLIENT, OBLIGATION, PERIOD]
ORIGINAL = "num_oblig_orig_enmascarado"


def scenarios(frame):
    accepted = frame[EVENT].isin(["a_uno_tipo_1", "b_uno_tipo_2"])
    rejected = frame[EVENT].eq("d_cero_tipo_1")
    known = accepted | rejected
    if not frame.loc[known, TARGET].eq(accepted[known].astype(int).astype(str)).all():
        raise ValueError("Revisar correspondencia entre evento y etiqueta.")
    for name, mask in [
        ("Etiqueta suministrada", frame[TARGET].isin(["0", "1"])),
        ("Sin oferta desconocida", known | frame[EVENT].eq("c_uno_tipo_3")),
        ("Aceptación o rechazo explícitos", known),
    ]:
        rows = frame.loc[mask]
        yield name, len(rows), rows[CLIENT].nunique(), int(rows[TARGET].eq("1").sum())


def submission_ids(frame):
    return frame[CLIENT] + "#" + frame[ORIGINAL] + "#" + frame[OBLIGATION]


def check_submission(frame, ids):
    keys = submission_ids(frame)
    if not keys.is_unique or not ids.is_unique or set(keys) != set(ids):
        raise ValueError("La correspondencia entre OOT y la plantilla debe ser uno a uno.")
    return int((keys.to_numpy() != ids.to_numpy()).sum())


def main():
    output = Path("data/eda")
    report = json.loads((output / "findings.json").read_text())
    quality = json.loads((output / "quality.json").read_text())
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
