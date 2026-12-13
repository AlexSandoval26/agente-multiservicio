"""Inventario R01: estructura completa y tipos inferidos por bloques, sin valores."""

import hashlib
import platform
from importlib.metadata import version

import pandas as pd


def fingerprint(path, root):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"file": path.relative_to(root).as_posix(), "bytes": path.stat().st_size, "sha256": digest}


def read_dictionary(path):
    sheets = pd.read_excel(path, sheet_name=None, dtype=str, keep_default_na=False, engine="openpyxl")
    result = {}
    for name, frame in sheets.items():
        if not {"name", "type", "comment"}.issubset(frame.columns):
            raise ValueError(f"Hoja {name}: faltan encabezados name, type o comment.")
        frame = frame[frame["name"].str.strip().ne("")]
        if frame["name"].duplicated().any():
            raise ValueError(f"Hoja {name}: nombres de campos repetidos.")
        result[name] = frame.set_index("name")[["type", "comment"]].to_dict("index")
    return result


def type_status(declared, observed):
    if not declared:
        return "sin_tipo_declarado"
    if not observed:
        return "sin_observaciones"
    family = declared.lower().split("(")[0]
    prefixes = {
        "bigint": ("int", "uint"), "int": ("int", "uint"), "tinyint": ("int", "uint"),
        "double": ("int", "uint", "float"), "decimal": ("int", "uint", "float"),
        "string": ("str", "object"), "varchar": ("str", "object"), "char": ("str", "object"),
    }.get(family)
    if prefixes and all(dtype.lower().startswith(prefixes) for dtype in observed):
        return "familia_coincidente"
    return "por_revisar"


def inspect_csv(path, dictionary, chunk_size):
    columns = pd.read_csv(path, nrows=0).columns.tolist()
    observed = {column: set() for column in columns}
    rows, max_chunk_bytes = 0, 0
    for chunk in pd.read_csv(path, chunksize=chunk_size, low_memory=False):
        rows += len(chunk)
        max_chunk_bytes = max(max_chunk_bytes, int(chunk.memory_usage(deep=True).sum()))
        if len(chunk):
            for column, dtype in chunk.dtypes.items():
                observed[column].add(str(dtype))
    candidates = [sheet for sheet in dictionary if sheet in path.stem]
    sheet = candidates[0] if len(candidates) == 1 else None
    declared = dictionary[sheet] if sheet else {}
    return {
        "rows": rows, "column_count": len(columns), "max_chunk_dataframe_bytes": max_chunk_bytes,
        "dictionary_candidates": candidates, "dictionary_sheet": sheet,
        "missing_columns": sorted(set(declared) - set(columns)) if sheet else None,
        "extra_columns": sorted(set(columns) - set(declared)) if sheet else None,
        "columns": [{
            "name": column, "observed_dtypes": sorted(observed[column]),
            "declared_type": declared.get(column, {}).get("type"),
            "type_status": type_status(declared.get(column, {}).get("type"), observed[column]),
        } for column in columns],
    }


def inventory(source, chunk_size):
    csvs = sorted(source.rglob("*.csv"))
    workbooks = sorted(source.rglob("Metadata.xlsx"))
    if not csvs or len(workbooks) != 1:
        raise ValueError("Se requieren CSV extraídos y un único Metadata.xlsx.")
    dictionary = read_dictionary(workbooks[0])
    tables = [{**fingerprint(path, source), **inspect_csv(path, dictionary, chunk_size)} for path in csvs]
    return {
        "requirement": "R01", "scope": "Solo inventario; R02–R06 pendientes.",
        "python": platform.python_version(), "pandas": version("pandas"),
        "dictionary": {**fingerprint(workbooks[0], source), "sheets": dictionary},
        "chunk_size": chunk_size, "sampling": "ninguno; se recorren todas las filas",
        "limitations": [
            "Asociación con hojas por nombre; no acredita significado de negocio.",
            "Familias inferidas por Pandas; no validan rangos, formatos ni todas las conversiones.",
            "Columnas ausentes son diferencias estructurales; no implican un error de la fuente.",
            "Memoria del DataFrame por bloque; no representa el pico de RAM del proceso.",
        ],
        "summary": {
            "csv_files": len(tables), "dictionary_sheets": len(dictionary),
            "matched_tables": sum(table["dictionary_sheet"] is not None for table in tables),
            "tables_with_missing_columns": sum(bool(table["missing_columns"]) for table in tables),
            "columns_to_review": sum(column["type_status"] == "por_revisar" for table in tables for column in table["columns"]),
        },
        "tables": tables,
    }


def markdown(report):
    lines = ["# Inventario — R01", "", "| CSV | Filas | Columnas | Hoja asignada |", "| --- | ---: | ---: | --- |"]
    for table in report["tables"]:
        lines.append(f"| {table['file']} | {table['rows']} | {table['column_count']} | {table['dictionary_sheet'] or 'Sin asignar'} |")
    return "\n".join([*lines, "", *["- " + item for item in report["limitations"]], "", "- R02–R06 pendientes; detalle y diferencias en `inventory.json`.", ""])
