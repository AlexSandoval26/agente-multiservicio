"""Estadísticas descriptivas por obligación y mes. Solo devuelve agregados."""

import math

import numpy as np
import pandas as pd

DISCRETE = ("meses_", "frecuencia_pago_")


def intervals(values):
    """Ajustar solo con entrenamiento. Reservar siempre faltantes y ceros."""
    observed = values.dropna()
    if pd.api.types.is_string_dtype(values.dtype):
        levels = sorted(observed.unique().tolist())
        return {"levels": levels, "labels": ["Sin dato", "Cero", *levels, "Otros"]}
    nonzero = observed[observed != 0]
    labels = ["Sin dato", "Cero"]
    if values.name.startswith(DISCRETE) or nonzero.nunique() <= 1:
        levels = sorted(nonzero.unique().tolist())
        return {"levels": levels, "labels": labels + [f"{v:.8g}" for v in levels] + ["Otros"]}
    cuts = np.unique(np.quantile(nonzero, np.arange(1, 10) / 10))
    cuts = cuts[cuts < nonzero.max()].tolist()
    limits = ["−∞", *[f"{v:.8g}" for v in cuts], "+∞"]
    bands = [f"({a}, {b}]" for a, b in zip(limits, limits[1:])]
    return {"cuts": cuts, "labels": labels + bands}


def assign(values, scheme):
    if "levels" in scheme:
        levels = scheme["levels"]
        codes = pd.Index(levels).get_indexer(values)
        codes[codes < 0] = len(levels)
    else:
        codes = np.searchsorted(scheme["cuts"], values, side="left")
    if pd.api.types.is_string_dtype(values.dtype):
        return np.where(values.isna(), 0, codes + 2)
    return np.where(values.isna(), 0, np.where(values == 0, 1, codes + 2))


def describe(values, scheme):
    observed = values.dropna()
    counts = np.bincount(assign(values, scheme), minlength=len(scheme["labels"]))
    if counts.sum() != len(values) or counts[0] != len(values) - len(observed):
        raise ValueError("Las frecuencias no concilian con las filas.")
    distinct = observed.nunique()
    result = {
        "observed": len(observed), "distinct": distinct,
        "status": "vacía" if not distinct else "constante" if distinct == 1 else "variable",
        "counts": counts.tolist(), "shares": (counts / len(values)).tolist(),
    }
    if distinct and not pd.api.types.is_string_dtype(values.dtype):
        low, q1, median, q3, high = observed.quantile([0, .25, .5, .75, 1]).tolist()
        result.update(min=low, q1=q1, median=median, q3=q3, max=high, iqr=q3 - q1,
                      variance=float(observed.var(ddof=0)), std=float(observed.std(ddof=0)))
    else:
        result.update(dict.fromkeys(["min", "q1", "median", "q3", "max", "iqr", "variance", "std"]))
    return result


def divergence(reference, current):
    """PSI en logaritmos naturales y divergencia Jensen-Shannon en bits."""
    psi, js = [], []
    for p, q in zip(reference, current, strict=True):
        if p == q:
            psi.append(0.0)
            js.append(0.0)
            continue
        psi.append((p - q) * math.log(p / q) if p and q else None)
        mean = (p + q) / 2
        js.append(sum(x * math.log2(x / mean) for x in (p, q) if x) / 2)
    return {
        "psi": None if None in psi else sum(psi), "js": sum(js),
        "psi_by_bin": psi, "js_by_bin": js,
        "reason": "PSI infinito por intervalos exclusivos de un grupo" if None in psi else None,
    }


def correlations(values, target):
    x = values.dropna()
    y = target.loc[x.index]
    result = {"pairs": len(x), "excluded": len(values) - len(x), "point": None, "spearman": None}
    if x.nunique() < 2:
        result["reason"] = "Sin variación o sin datos observados"
    elif y.nunique() < 2:
        result["reason"] = "Una sola clase entre pares observados"
    else:
        result["point"] = float(x.corr(y))
        result["spearman"] = float(x.rank().corr(y.rank()))
    return result


def association(values, target, scheme, counts):
    """WoE positivo indica mayor peso relativo en la clase 1."""
    codes = assign(values, scheme)
    ones = np.bincount(codes[target.to_numpy() == 1], minlength=len(counts)).tolist()
    totals = [len(target) - sum(ones), sum(ones)]
    result = {
        **correlations(values, target), "ones": ones,
        "rates": [k / n if n else None for k, n in zip(ones, counts)],
        "woe": [], "woe_status": [], "iv": None, "mi": None,
    }
    if not all(totals):
        result.update(reason="Una sola clase", woe=[None] * len(counts), woe_status=["Una clase"] * len(counts))
        return result
    iv = mi = 0.0
    for n, k in zip(counts, ones):
        for count, total in zip([n - k, k], totals):
            if count:
                mi += count / len(target) * math.log2(count * len(target) / (n * total))
        if not n:
            status, woe = "Vacío", None
        elif k == 0 or k == n:
            status, woe = ("+∞" if k else "−∞"), None
            result["iv_reason"] = "IV infinito por separación en un intervalo"
        else:
            p0, p1 = (n - k) / totals[0], k / totals[1]
            status, woe = "ok", math.log(p1 / p0)
            iv += (p1 - p0) * woe
        result["woe"].append(woe)
        result["woe_status"].append(status)
    result["mi"] = mi
    if "iv_reason" not in result:
        result["iv"] = iv
    return result


def vif(frame):
    """Regresión auxiliar centrada y escalada. El centrado equivale a incluir intercepto."""
    active = [name for name in frame if frame[name].nunique() > 1]
    sample = frame[active].dropna()
    reasons = {name: "Sin variación o sin datos" for name in frame if name not in active}
    values = dict.fromkeys(frame.columns)
    usable = [name for name in active if sample[name].nunique() > 1]
    for name in active:
        if name not in usable:
            reasons[name] = "Sin variación en filas completas" if len(sample) else "Sin filas completas"
    if usable:
        x = sample[usable].to_numpy(dtype=float)
        x = (x - x.mean(axis=0)) / x.std(axis=0)
        full_rank = np.linalg.matrix_rank(x)
        for i, name in enumerate(usable):
            if len(x) <= len(usable):
                reasons[name] = "Muestra insuficiente"
                continue
            others = np.delete(x, i, axis=1)
            y = x[:, i]
            coef, _, rank, _ = np.linalg.lstsq(others, y, rcond=None)
            residual = y - others @ coef
            if rank == full_rank:
                reasons[name] = "Dependencia lineal exacta (VIF infinito)"
            else:
                values[name] = float((y @ y) / (residual @ residual))
    return {"values": values, "reasons": reasons, "rows": len(sample), "coverage": len(sample) / len(frame),
            "omitted": [name for name in frame if name not in usable]}


def redundancy(frame):
    present = frame.notna().astype("int64")
    result = {"pairs": (present.T @ present).to_dict(), "vif": vif(frame)}
    for method in ("pearson", "spearman"):
        matrix = frame.corr(method=method)
        result[method] = matrix.astype(object).where(matrix.notna(), None).to_dict()
    result["undefined"] = "Faltan pares o variación en los pares disponibles"
    return result
