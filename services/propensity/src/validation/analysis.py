"""Validación descriptiva de las variables preparadas. No ajusta un modelo."""

import json
import platform
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import plotly
from plotly.offline import get_plotlyjs

from preparation.datasets import SPLITS, verify
from preparation.features import monthly_features
from shared.provenance import code_hashes
from shared.report_paths import VALIDATION_TEMPLATE
from shared.schema import PERIOD, TARGET
from validation.feature_stats import DISCRETE, association, describe, divergence, intervals, redundancy

VALIDATION = SPLITS["validation"][0]
MONTHS = SPLITS["train"] + [VALIDATION]


def read_split(directory, report, split):
    if split not in ("train", "validation", "oot"):
        raise ValueError("Partición fuera del análisis.")
    names = report["predictors"]
    info = report["outputs"][split]
    expected = ["ID", PERIOD, *names] + ([] if split == "oot" else [TARGET])
    frame = pd.read_csv(directory / f"{split}.csv", dtype={"ID": "string", PERIOD: "string"})
    if frame.columns.tolist() != expected or frame[[PERIOD, "ID"]].isna().any().any():
        raise ValueError(f"Esquema o claves inválidas en {split}.")
    if not frame["ID"].str.fullmatch(r"[^#]+#[^#]+#[^#]+").all() or frame.duplicated(["ID", PERIOD]).any():
        raise ValueError(f"Clave inválida o repetida en {split}.")
    months = frame[PERIOD].value_counts().to_dict()
    if len(frame) != info["rows"] or months != info["months"] or set(months) != set(SPLITS[split]):
        raise ValueError(f"Filas o periodos incorrectos en {split}.")
    if frame[names].isna().sum().to_dict() != info["missing"] or np.isinf(frame[names].to_numpy(dtype=float)).any():
        raise ValueError(f"Valores o faltantes inválidos en {split}.")
    if TARGET in frame:
        if not frame[TARGET].isin([0, 1]).all():
            raise ValueError("Etiqueta no binaria.")
        if frame[TARGET].astype(str).value_counts().to_dict() != info["labels"]:
            raise ValueError("La respuesta difiere del manifiesto.")
    return frame


def population(frame):
    result = {"rows": len(frame), "clients": int(frame["ID"].str.split("#", n=1).str[0].nunique())}
    if TARGET in frame:
        ones = int(frame[TARGET].sum())
        result.update(ones=ones, zeros=len(frame) - ones, rate=ones / len(frame))
    return result


def compare(periods, base, month):
    return {"base": base, "month": month,
            **divergence(periods[base]["shares"], periods[month]["shares"])}


def recommend(periods, drift, vif_reason):
    """Contrastar en los meses el mismo par de intervalos elegido en entrenamiento."""
    train, valid = periods["train"], periods[VALIDATION]
    review = "Revisar o transformar"
    if train["distinct"] == valid["distinct"] == 1 and train["min"] == valid["min"]:
        if not train["counts"][0] and not valid["counts"][0]:
            return {"action": "Considerar para exclusión", "reason": "Misma constante sin faltantes en ambas particiones."}
    if vif_reason:
        return {"action": review, "reason": vif_reason}
    if any(s["iv"] is None or s["point"] is None for s in periods.values()):
        return {"action": review, "reason": "Asociación no evaluable o separación en al menos un periodo."}
    if any(d["psi"] is None for d in drift):
        return {"action": review, "reason": "Hay intervalos sin observaciones en una de las poblaciones."}
    # El primer intervalo representa ausencia de dato. No usarlo como señal de importe.
    rates = train["rates"]
    candidates = [i for i, rate in enumerate(rates) if i and rate is not None]
    low, high = min(candidates, key=rates.__getitem__), max(candidates, key=rates.__getitem__)
    gaps = {key: s["rates"][high] - s["rates"][low] for key, s in periods.items()}
    result = {"action": review, "low": low, "high": high, "gaps": gaps}
    if min(gaps.values()) <= 0:
        result["reason"] = "El contraste entre los intervalos extremos de respuesta se anula o se invierte."
    elif any(min(s[key] for s in periods.values()) < 0 < max(s[key] for s in periods.values())
             for key in ("point", "spearman")):
        result["reason"] = "Cambia el signo de al menos una correlación entre periodos."
    else:
        result.update(action="Conservar para experimentar",
                      reason="Se mantiene el orden de las tasas extremas de entrenamiento en los cuatro meses.")
    return result


def mark_duplicates(features, frames):
    """Desempatar copias exactas por orden del manifiesto, sin eliminar columnas."""
    previous = []
    for name, feature in features.items():
        for other in previous:
            if all(frames[k][name].equals(frames[k][other]) for k in ("train", VALIDATION)):
                feature["recommendation"] = {
                    "action": "Considerar para exclusión",
                    "reason": f"Copia exacta de {other} en entrenamiento y validación, incluidos los faltantes.",
                }
                break
        else:
            previous.append(name)


def analyze(directory):
    report = verify(directory)
    names = report["predictors"]
    expected = monthly_features(pd.Series([0]), VALIDATION, {}).columns.tolist()
    if names != expected:
        raise ValueError("Predictores incompatibles con la preparación.")
    train = read_split(directory, report, "train")
    frames = {"train": train, **{month: group for month, group in train.groupby(PERIOD)},
              VALIDATION: read_split(directory, report, "validation")}
    redundant = redundancy(train[names])
    result = {
        "version": report["version"], "predictors": names, "months": MONTHS,
        "population": {k: population(v) for k, v in frames.items()},
        "settings": {"reference": "train", "quantiles": "deciles lineales sin ceros ni nulos",
                     "discrete_prefixes": DISCRETE, "ddof": 0, "smoothing": False,
                     "bits": ["js", "mi"], "natural_log": ["psi", "iv", "woe"],
                     "target": TARGET, "unit": "obligación y mes"},
        "redundancy": redundant, "features": {},
    }
    for name in names:
        scheme = intervals(train[name])
        periods = {}
        for key, frame in frames.items():
            summary = describe(frame[name], scheme)
            summary.update(association(frame[name], frame[TARGET], scheme, summary["counts"]))
            periods[key] = summary
        drift = [compare(periods, "train", month) for month in MONTHS]
        drift.extend(compare(periods, a, b) for a, b in zip(MONTHS, MONTHS[1:]))
        decision = recommend(periods, drift, redundant["vif"]["reasons"].get(name))
        result["features"][name] = {"bins": scheme, "periods": periods, "drift": drift,
                                    "recommendation": decision}
    mark_duplicates(result["features"], frames)

    # Enero queda aislado de la selección y de los resultados de desarrollo.
    oot = read_split(directory, report, "oot")
    result["oot"] = {"period": SPLITS["oot"][0], "population": population(oot), "features": {}}
    for name, feature in result["features"].items():
        stats = describe(oot[name], feature["bins"])
        stats["drift"] = divergence(feature["periods"]["train"]["shares"], stats["shares"])
        result["oot"]["features"][name] = stats
    return result


def provenance():
    hashes = code_hashes(
        "validate_features.py", "validation/analysis.py", "validation/feature_stats.py",
        VALIDATION_TEMPLATE, "preparation/datasets.py", "preparation/features.py",
        "shared/report_paths.py",
    )
    return {"python": platform.python_version(), "numpy": np.__version__,
            "pandas": pd.__version__, "plotly": plotly.__version__,
            "sha256": hashes}


def publish(result, root):
    result["environment"] = provenance()
    content = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
    template = VALIDATION_TEMPLATE.read_text(encoding="utf-8")
    html = template.replace("__DATA__", content.replace("<", r"\u003c")).replace("__PLOTLY__", get_plotlyjs())
    root.mkdir(parents=True, exist_ok=True)
    destination = root / result["version"]
    with TemporaryDirectory(dir=root) as temp:
        stage, previous = Path(temp) / "stage", Path(temp) / "previous"
        stage.mkdir()
        (stage / "metrics.json").write_text(content + "\n", encoding="utf-8")
        (stage / "report.html").write_text(html, encoding="utf-8")
        if destination.exists():
            contents = {path.name for path in destination.iterdir()}
            if contents != {"metrics.json", "report.html"} or not all(p.is_file() for p in destination.iterdir()):
                raise ValueError("El directorio de salida contiene archivos ajenos o incompletos.")
            destination.rename(previous)
        try:
            stage.rename(destination)
        except OSError:
            if previous.exists():
                previous.rename(destination)
            raise
    return destination
