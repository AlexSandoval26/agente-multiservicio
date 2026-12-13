"""R03: distribuciones completas por fila original; sin limpieza ni muestreo."""

from collections import Counter
from importlib.metadata import version
import math
import platform
import resource
import sys

import pandas as pd

from exploration.inventory import read_dictionary
from exploration.quality import read_chunks
from shared.provenance import fingerprint
from shared.schema import NULL_TEXTS

NUMERIC = {"bigint", "int", "tinyint", "double", "decimal"}
EXCLUDED = {
    **dict.fromkeys(("nit_enmascarado", "num_oblig_orig_enmascarado", "num_oblig_enmascarado", "ID"), "identificador"),
    **dict.fromkeys(("fecha_var_rpta_alt", "fecha_corte", "fecha_pago_minima", "fecha_pago_maxima", "f_vinc", "f_ult_mantenimiento", "year", "month", "ingestion_day"), "fecha o componente temporal; T07"),
    **dict.fromkeys(("var_rpta_alt", "tipo_var_rpta_alt"), "respuesta; T06"),
}


def numeric_summary(parts):
    values = pd.concat(parts, ignore_index=True) if parts else pd.Series(dtype="float64")
    if values.empty:
        return {"finite_count": 0, "statistics": None, "histogram": None}
    q1, median, q3 = values.quantile([0.25, 0.5, 0.75], interpolation="linear")
    lower, upper = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
    bins = 1 if values.min() == values.max() else math.ceil(math.log2(len(values))) + 1
    groups, edges = pd.cut(values, bins=bins, labels=False, retbins=True, include_lowest=True)
    counts = groups.value_counts().reindex(range(len(edges) - 1), fill_value=0)
    return {
        "finite_count": len(values),
        "statistics": {
            "minimum": float(values.min()), "q1": float(q1), "median": float(median), "q3": float(q3),
            "maximum": float(values.max()), "mean": float(values.mean()),
            "std_sample": float(values.std(ddof=1)) if len(values) > 1 else None,
            "iqr_lower_fence": float(lower), "iqr_upper_fence": float(upper),
            "iqr_outlier_count": int(((values < lower) | (values > upper)).sum()),
        },
        "histogram": {"edges": edges.tolist(), "counts": counts.astype(int).tolist()},
    }


def profile(path, declared, chunk_size):
    columns = pd.read_csv(path, nrows=0).columns.tolist()
    excluded = {name: EXCLUDED.get(name, "sin tipo documentado") for name in columns if name in EXCLUDED or name not in declared}
    names = [name for name in columns if name not in excluded]
    numeric = {name for name in names if declared[name]["type"].lower().split("(")[0] in NUMERIC}
    parts = {name: [] for name in numeric}
    categories = {name: Counter() for name in names if name not in numeric}
    status = {name: Counter() for name in names}
    rows = 0
    for frame in read_chunks(path, chunk_size):
        rows += len(frame)
        for name in names:
            raw = frame[name].fillna("")
            text = raw.str.strip()
            blank, marker = text.eq(""), text.isin(NULL_TEXTS)
            status[name].update({"blank_count": int(blank.sum()), "null_text_count": int(marker.sum())})
            if name in numeric:
                parsed = pd.to_numeric(text.where(~blank & ~marker), errors="coerce")
                nonfinite = parsed.isin([float("inf"), float("-inf")])
                valid = parsed.notna() & ~nonfinite
                status[name].update({
                    "unparseable_count": int((~blank & ~marker & parsed.isna()).sum()),
                    "nonfinite_count": int(nonfinite.sum()),
                })
                if valid.any():
                    parts[name].append(parsed.loc[valid].astype("float64").reset_index(drop=True))
            else:
                categories[name].update(raw.value_counts().to_dict())
    variables = []
    for name in names:
        item = {"name": name, "declared_type": declared[name]["type"], **dict(status[name])}
        if name in numeric:
            item.update({"kind": "numeric", **numeric_summary(parts.pop(name))})
        else:
            frequencies = sorted(categories.pop(name).items(), key=lambda item: (-item[1], item[0]))
            item.update({"kind": "categorical", "frequencies": [{"value": value, "count": int(count)} for value, count in frequencies]})
        variables.append(item)
    return {"rows": rows, "variables": variables, "excluded_columns": excluded}


def fields_for(path, dictionary):
    matches = [fields for name, fields in dictionary.items() if name in path.stem]
    return matches[0] if len(matches) == 1 else {}


def distributions(source, chunk_size):
    workbooks, csvs = sorted(source.rglob("Metadata.xlsx")), sorted(source.rglob("*.csv"))
    if len(workbooks) != 1 or not csvs:
        raise ValueError("Se requieren CSV extraídos y un único Metadata.xlsx.")
    dictionary = read_dictionary(workbooks[0])
    tables = []
    for path in csvs:
        print(f"R03: {path.name}", file=sys.stderr)
        declared = fields_for(path, dictionary)
        manifest = fingerprint(path, source)
        tables.append({**manifest, **profile(path, declared, chunk_size)})
    variables = [variable for table in tables for variable in table["variables"]]
    return {
        "requirement": "R03", "scope": "Distribuciones univariadas.",
        "python": platform.python_version(), "packages": {name: version(name) for name in ("pandas", "plotly", "openpyxl")},
        "dictionary": fingerprint(workbooks[0], source), "tables": tables, "chunk_size": chunk_size,
        "sampling": "ninguno; estadísticas y frecuencias sobre todas las filas originales",
        "peak_process_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "definitions": [
            "Unidad descriptiva: fila original por fuente; no cliente único, sin deduplicación ni uniones.",
            "Tipos de análisis según diccionario. Identificadores, fechas y respuesta quedan excluidos explícitamente.",
            "Numéricas: resúmenes float64 solo sobre valores convertibles y finitos; los demás se cuentan por separado.",
            "Cuartiles exactos con interpolación lineal; desviación estándar muestral (ddof=1).",
            "Extremos exploratorios: fuera de Q1−1,5×IQR o Q3+1,5×IQR; se cuentan y conservan, no son reglas de negocio.",
            "Histogramas con regla de Sturges y límites de pandas.cut; una clase para variables constantes.",
            "Categóricas: frecuencias literales completas, incluidos vacíos y marcadores de nulo candidatos.",
            "Gráficos: veinte categorías principales y resto agrupado solo visualmente; HTML local sin CDN.",
        ],
        "iqr_reference": "https://www.itl.nist.gov/div898/handbook/eda/section3/boxplot.htm",
        "summary": {
            "csv_files": len(tables), "numeric_variables": sum(v["kind"] == "numeric" for v in variables),
            "categorical_variables": sum(v["kind"] == "categorical" for v in variables),
            "charts": sum(bool(v.get("finite_count") or v.get("frequencies")) for v in variables),
            "numeric_variables_with_iqr_outliers": sum(bool(v.get("statistics") and v["statistics"]["iqr_outlier_count"]) for v in variables),
        },
    }
