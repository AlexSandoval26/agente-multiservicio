"""Preparar conjuntos mensuales para modelado e inferencia, sin entrenar."""

import argparse
import hashlib
import json
import platform
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from features import monthly_features, pair_keys, read_history
from inventory import fingerprint
from population import KEY, ORIGINAL, check_submission, submission_ids
from quality import NULL_TEXTS
from response import PERIOD, TARGET

SPLITS = {
    "train": ["202308", "202309", "202310"],
    "validation": ["202311"],
    "test": ["202312"],
    "oot": ["202401"],
}
SOURCES = {
    "development": "*_trtest.csv",
    "oot": "*_oot.csv",
    "history": "*maestra_cuotas_pagos_mes_hist*.csv",
    "template": "sample_submission.csv",
}


def find_sources(root):
    paths = {}
    for role, pattern in SOURCES.items():
        matches = list(root.rglob(pattern))
        if len(matches) != 1:
            raise ValueError(f"Se requiere exactamente un archivo {pattern}.")
        paths[role] = matches[0]
    return paths


def read_targets(path, periods, template=None):
    columns = KEY + [ORIGINAL]
    if template is None:
        columns.append(TARGET)
    elif TARGET in pd.read_csv(path, nrows=0).columns:
        raise ValueError("Enero debe venir sin etiqueta.")
    frame = pd.read_csv(path, usecols=columns, dtype="string", keep_default_na=False)
    if set(frame[PERIOD]) != set(periods):
        raise ValueError(f"Periodos inesperados o incompletos en {path.name}.")
    original = frame[ORIGINAL].str.strip()
    if original.isin(("", *NULL_TEXTS)).any() or original.str.contains("#", regex=False).any():
        raise ValueError("Obligación original inválida.")
    frame["pair"] = pair_keys(frame)
    frame["ID"] = submission_ids(frame)
    if frame.duplicated(["ID", PERIOD]).any():
        raise ValueError("Clave ampliada repetida en la base objetivo.")
    if template is None:
        if not frame[TARGET].isin(["0", "1"]).all():
            raise ValueError("Etiqueta de desarrollo fuera del dominio binario.")
        return frame[["ID", PERIOD, "pair", TARGET]]

    ids = pd.read_csv(template, usecols=["ID"], dtype="string", keep_default_na=False)["ID"]
    check_submission(frame, ids)
    return frame.set_index("ID").loc[ids, [PERIOD, "pair"]].reset_index()


def build_split(frame, history):
    blocks = [monthly_features(group["pair"], period, history)
              for period, group in frame.groupby(PERIOD)]
    features = pd.concat(blocks, verify_integrity=True).loc[frame.index]
    if features.abs().eq(float("inf")).any().any():
        raise ValueError("Valores infinitos en las variables calculadas.")
    output = pd.concat([frame[["ID", PERIOD]], features], axis=1)
    if TARGET in frame:
        output[TARGET] = frame[TARGET]
    return output, features.columns.tolist()


def write_splits(development, january, history, directory):
    outputs = {}
    predictors = None
    for name, periods in SPLITS.items():
        frame = january if name == "oot" else development[development[PERIOD].isin(periods)]
        data, columns = build_split(frame, history)
        if predictors is not None and predictors != columns:
            raise ValueError("Predictores diferentes entre particiones.")
        predictors = columns
        path = directory / f"{name}.csv"
        data.to_csv(path, index=False)
        outputs[name] = {
            **fingerprint(path, directory),
            "rows": len(data),
            "months": data[PERIOD].value_counts().sort_index().to_dict(),
            "missing": data[columns].isna().sum().to_dict(),
            "without_observed_payments_6m": int(data["meses_pago_observado_6m"].eq(0).sum()),
        }
        if TARGET in data:
            outputs[name]["labels"] = data[TARGET].value_counts().sort_index().to_dict()
    if sum(info["rows"] for info in outputs.values()) != len(development) + len(january):
        raise ValueError("Las particiones no conservan la población.")
    return predictors, outputs


def version_id(report):
    """El orden de las claves JSON y la ruta de salida no definen la versión."""
    content = {key: value for key, value in report.items() if key != "version"}
    encoded = json.dumps(content, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def verify(directory):
    report = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if (not isinstance(report, dict) or report.get("version") != directory.name
            or version_id(report) != directory.name or set(report.get("outputs", {})) != set(SPLITS)):
        raise ValueError("El manifiesto no corresponde a la versión solicitada.")
    for split, expected in report["outputs"].items():
        actual = fingerprint(directory / f"{split}.csv", directory)
        if any(expected.get(key) != value for key, value in actual.items()):
            raise ValueError(f"Falló la verificación de {split}.csv.")
    return report


def publish(directory, output, report):
    report["version"] = version_id(report)
    destination = output / report["version"]
    if destination.exists():
        return verify(destination)
    manifest = directory / "manifest.json"
    manifest.write_text(json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
                        encoding="utf-8")
    # El temporal y la versión comparten sistema de archivos. Publicar todo a la vez.
    directory.rename(destination)
    return verify(destination)


def prepare(source, output, chunk_size=100_000):
    if chunk_size < 1:
        raise ValueError("El tamaño de bloque debe ser positivo.")
    if output.resolve().is_relative_to(source.resolve()):
        raise ValueError("La salida debe quedar fuera de las fuentes.")
    paths = find_sources(source)
    inputs = {role: fingerprint(path, source) for role, path in paths.items()}
    periods = [p for split, months in SPLITS.items() if split != "oot" for p in months]
    development = read_targets(paths["development"], periods)
    january = read_targets(paths["oot"], SPLITS["oot"], paths["template"])
    pairs = pd.Index(pd.concat([development["pair"], january["pair"]]).unique())
    for frame in (development, january):
        frame["pair"] = pairs.get_indexer(frame["pair"])
    history, stats = read_history(paths["history"], pairs, chunk_size)
    service = Path(__file__).resolve().parent.parent
    modules = ("prepare", "features", "population", "response", "relationships", "quality", "inventory")
    code = [service / "src" / f"{name}.py" for name in modules]
    code.extend(service / name for name in ("uv.lock", "pyproject.toml", ".python-version"))
    report = {
        "python": platform.python_version(), "pandas": pd.__version__,
        "inputs": inputs, "history": stats,
        "code_sha256": {p.relative_to(service).as_posix(): fingerprint(p, service)["sha256"] for p in code},
    }
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as tmp:
        directory = Path(tmp) / "dataset"
        directory.mkdir()
        report["predictors"], report["outputs"] = write_splits(development, january, history, directory)
        if inputs != {role: fingerprint(path, source) for role, path in paths.items()}:
            raise ValueError("Las fuentes cambiaron durante la preparación.")
        return publish(directory, output, report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/prepared"))
    parser.add_argument("--chunk-size", type=int, default=100_000)
    parser.add_argument("--verify", type=Path, help="Verificar una versión local sin prepararla de nuevo.")
    args = parser.parse_args()
    try:
        report = verify(args.verify) if args.verify else prepare(args.input, args.output, args.chunk_size)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps({"version": report["version"],
                      "rows": {k: v["rows"] for k, v in report["outputs"].items()}}))


if __name__ == "__main__":
    main()
