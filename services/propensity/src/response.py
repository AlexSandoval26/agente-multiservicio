"""R04. Frecuencias literales de la respuesta por fila, sin unir fuentes."""

from collections import Counter, defaultdict

import pandas as pd

from relationships import month

TARGET = "var_rpta_alt"
EVENT = "tipo_var_rpta_alt"
PERIOD = "fecha_var_rpta_alt"
GROUPS = (EVENT, PERIOD, "producto", "rango_mora", "cant_alter_posibles", "marca_alt_apli")


def balance(counts):
    valid = counts["0"] + counts["1"]
    return {
        "rows": sum(counts.values()), "zero": counts["0"], "one": counts["1"],
        "outside_domain": sum(counts.values()) - valid,
        "one_rate": counts["1"] / valid if valid else None,
    }


def response(path, fields, chunk_size):
    columns = pd.read_csv(path, nrows=0).columns
    if not {TARGET, EVENT, PERIOD}.issubset(columns):
        raise ValueError("Falta la respuesta, su tipo o el mes de gestión.")
    groups = {key: defaultdict(Counter) for key in GROUPS if key in columns}
    counts = Counter()
    chunks = pd.read_csv(path, usecols=[TARGET, *groups], dtype="string",
                         keep_default_na=False, chunksize=chunk_size)
    for frame in chunks:
        counts.update(frame[TARGET].value_counts().to_dict())
        frame[PERIOD] = month(frame[PERIOD]).fillna("Sin mes válido")
        for key, values in groups.items():
            for (value, target), count in frame.groupby([key, TARGET]).size().items():
                values[value][target] += int(count)

    crosses = {key: {v: balance(c) for v, c in sorted(values.items())} for key, values in groups.items()}
    events = crosses[EVENT]
    return {
        "balance": balance(counts), "crosses": crosses,
        "definitions": {key: fields.get(key, {}).get("comment", "") for key in (TARGET, *groups)},
        "review": {
            "interest_with_one": events.get("c_uno_tipo_3", {}).get("one", 0),
            "unknown_offer_with_zero": events.get("e_cero_tipo_2", {}).get("zero", 0),
        },
    }
