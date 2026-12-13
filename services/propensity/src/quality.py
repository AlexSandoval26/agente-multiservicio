"""R02: calidad y cruces candidatos; salidas agregadas sin modificar fuentes."""

from collections import Counter
import platform
import resource
import sys

import pandas as pd

from inventory import fingerprint, read_dictionary
from relationships import assess_join, candidate_keys, target_keys, valid_keys

NULL_TEXTS = ("NULL", "null", "NaN", "nan", "None", "none", "N/A", "NA", "\\N")
INTEGER = r"[+-]?\d+"
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"


def read_chunks(path, chunk_size):
    return pd.read_csv(path, dtype="string", keep_default_na=False, chunksize=chunk_size)


def row_hashes(frame):
    return pd.util.hash_pandas_object(frame, index=False)


def exact_duplicates(path, hashes, chunk_size):
    repeated = {value for value, count in hashes.items() if count > 1}
    hashes.clear()
    counts = Counter()
    if repeated:
        for frame in read_chunks(path, chunk_size):
            candidates = frame.loc[row_hashes(frame).isin(repeated)]
            counts.update(candidates.itertuples(index=False, name=None))
    return {
        "extra_rows": sum(count - 1 for count in counts.values()),
        "groups": sum(count > 1 for count in counts.values()),
        "member_rows": sum(count for count in counts.values() if count > 1),
    }


def profile(path, declared, chunk_size):
    blanks, markers, invalid_types = Counter(), Counter(), Counter()
    hashes, key_counts = Counter(), Counter()
    rows, missing_keys, invalid_periods, max_chunk_bytes = 0, 0, 0, 0
    key_columns = []
    for frame in read_chunks(path, chunk_size):
        rows += len(frame)
        max_chunk_bytes = max(max_chunk_bytes, int(frame.memory_usage(deep=True).sum()))
        hashes.update(row_hashes(frame).tolist())
        for name, column in frame.items():
            text = column.str.strip()
            blank = text.isna() | text.eq("")
            marker = text.isin(NULL_TEXTS)
            blanks[name] += int(blank.sum())
            markers[name] += int(marker.sum())
            family = declared.get(name, {}).get("type", "").lower().split("(")[0]
            pattern = INTEGER if family in ("bigint", "int", "tinyint") else NUMBER if family in ("double", "decimal") else None
            if pattern:
                invalid_types[name] += int((~blank & ~marker & ~text.str.fullmatch(pattern)).sum())
        keys, invalid = candidate_keys(frame)
        invalid_periods += invalid
        key_columns = keys.columns.tolist()
        if key_columns:
            valid = valid_keys(keys)
            missing_keys += int((~valid).sum())
            key_counts.update(keys.loc[valid].itertuples(index=False, name=None))
    duplicates = exact_duplicates(path, hashes, chunk_size)
    return {
        "rows": rows, "max_chunk_dataframe_bytes": max_chunk_bytes,
        "blank_counts": dict(blanks), "blank_rates": {name: count / rows if rows else None for name, count in blanks.items()},
        "null_text_counts": dict(markers), "invalid_numeric_representation_counts": dict(invalid_types),
        "duplicate_rows": duplicates, "key_columns": key_columns,
        "key_metrics": {
            "excluded_rows": missing_keys if key_columns else rows,
            "invalid_period_rows": invalid_periods, "distinct_valid_keys": len(key_counts),
            "extra_rows": sum(count - 1 for count in key_counts.values()),
            "duplicate_groups": sum(count > 1 for count in key_counts.values()),
            "max_rows_per_key": max(key_counts.values(), default=0),
        },
    }, key_counts


def quality(source, chunk_size):
    workbooks = sorted(source.rglob("Metadata.xlsx"))
    csvs = sorted(source.rglob("*.csv"))
    if len(workbooks) != 1 or not csvs:
        raise ValueError("Se requieren CSV extraídos y un único Metadata.xlsx.")
    dictionary = read_dictionary(workbooks[0])
    targets = {path: keys for path in csvs if (keys := target_keys(path, chunk_size)) is not None}
    tables, joins = [], []
    for path in csvs:
        print(f"R02: {path.name}", file=sys.stderr)
        sheets = [name for name in dictionary if name in path.stem]
        declared = dictionary[sheets[0]] if len(sheets) == 1 else {}
        manifest = fingerprint(path, source)
        table, counts = profile(path, declared, chunk_size)
        tables.append({**manifest, **table})
        if path not in targets and "month" in table["key_columns"]:
            for target, keys in targets.items():
                for lag in (0, 1):
                    joins.append({
                        "left": target.relative_to(source).as_posix(), "right": manifest["file"],
                        **assess_join(keys, counts, table["key_columns"], lag),
                    })
        del counts
    return {
        "requirement": "R02", "scope": "Calidad y cruces candidatos; R03–R06 pendientes.",
        "python": platform.python_version(), "pandas": pd.__version__, "chunk_size": chunk_size,
        "sampling": "ninguno; se recorren todas las filas", "dictionary": fingerprint(workbooks[0], source),
        "peak_process_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "definitions": [
            "Vacíos: celdas vacías o con espacios; textos de posible nulo se cuentan aparte, sin recodificar.",
            "Duplicados completos: comparación literal global; hashes solo seleccionan candidatos y se verifican con todas las columnas.",
            "Claves candidatas: cliente, obligación y mes; cliente y mes para perfiles; ID para submission. Identificadores como texto.",
            "Los periodos se normalizan a mes validando fechas; claves incompletas o inválidas no participan en cruces.",
            "La representación numérica se comprueba léxicamente; no valida rangos, precisión ni reglas de negocio.",
            "Cruces por mes objetivo y mes previo: diagnóstico de cobertura y expansión, sin crear un dataset unido.",
            "La cardinalidad corresponde a claves coincidentes; no confirma disponibilidad temporal ni claves de negocio.",
        ],
        "null_text_candidates": list(NULL_TEXTS), "tables": tables, "joins": joins,
        "summary": {
            "csv_files": len(tables),
            "tables_with_duplicate_rows": sum(table["duplicate_rows"]["extra_rows"] > 0 for table in tables),
            "tables_with_duplicate_keys": sum(table["key_metrics"]["extra_rows"] > 0 for table in tables),
            "columns_with_blanks": sum(count > 0 for table in tables for count in table["blank_counts"].values()),
            "null_text_cells": sum(count for table in tables for count in table["null_text_counts"].values()),
            "invalid_numeric_representations": sum(count for table in tables for count in table["invalid_numeric_representation_counts"].values()),
            "join_checks": len(joins),
            "joins_with_expansion": sum(join["left_join_rows"] > join["left_rows"] for join in joins),
        },
    }


def label(path):
    return path.split("/")[-1].removeprefix("prueba_op_").removesuffix(".csv").replace("_enmascarado_completa", "").replace("_enmascarado", "")


def markdown(report):
    lines = [
        "# Calidad y relaciones — R02", "",
        "| Tabla | Filas | Vacíos | Textos de nulo candidatos | Representación numérica por revisar | Duplicados completos extra | Filas extra por clave |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for table in report["tables"]:
        cells = [
            label(table["file"]), table["rows"], sum(table["blank_counts"].values()),
            sum(table["null_text_counts"].values()), sum(table["invalid_numeric_representation_counts"].values()),
            table["duplicate_rows"]["extra_rows"], table["key_metrics"]["extra_rows"],
        ]
        lines.append("| " + " | ".join(map(str, cells)) + " |")
    lines += ["", "| Base | Fuente | Meses antes | Cobertura | Cardinalidad coincidente | Filas adicionales |", "| --- | --- | ---: | ---: | --- | ---: |"]
    for join in report["joins"]:
        coverage = f"{join['coverage']:.2%}" if join["coverage"] is not None else "Sin filas"
        extra = join["left_join_rows"] - join["left_rows"]
        lines.append(f"| {label(join['left'])} | {label(join['right'])} | {join['months_before_target']} | {coverage} | {join['matched_cardinality']} | {extra} |")
    return "\n".join([*lines, "", *["- " + item for item in report["definitions"]], "", "- Conteos por columna y evidencia detallada: `quality.json`. R03–R06 pendientes.", ""])
