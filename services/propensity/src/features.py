"""Variables mensuales de cuotas y pagos compartidas por desarrollo y enero."""

from collections import Counter

import pandas as pd

from quality import NULL_TEXTS
from relationships import CLIENT, OBLIGATION

CUTOFF = "fecha_corte"
PAYMENT = "pago_total"
DUE = "valor_cuota_mes"
FIRST = "fecha_pago_minima"
LAST = "fecha_pago_maxima"
HISTORY = [CLIENT, OBLIGATION, CUTOFF, DUE, PAYMENT, FIRST, LAST]


def pair_keys(frame):
    for name in (CLIENT, OBLIGATION):
        text = frame[name].str.strip()
        if text.isin(("", *NULL_TEXTS)).any() or text.str.contains("#", regex=False).any():
            raise ValueError("Clave de cliente u obligación inválida.")
    return frame[CLIENT] + "#" + frame[OBLIGATION]


def dates(values, cutoff=False):
    """Validar una vez cada fecha distinta. Un corte AAAAMM representa fin de mes."""
    unique = pd.Series(values.unique(), dtype="string")
    text = unique.str.strip().str.replace(r"\.0$", "", regex=True)
    result = pd.to_datetime(text.where(text.str.fullmatch(r"\d{8}")), format="%Y%m%d", errors="coerce")
    if cutoff:
        months = pd.to_datetime(text.where(text.str.fullmatch(r"\d{6}")), format="%Y%m", errors="coerce")
        result = result.fillna(months + pd.offsets.MonthEnd(0))
    return values.map(dict(zip(unique, result)))


def clean_months(frame, stats):
    cut = dates(frame[CUTOFF], cutoff=True)
    if cut.isna().any():
        raise ValueError("Fecha de corte histórica inválida.")
    for col in (DUE, PAYMENT):
        amount = pd.to_numeric(frame[col], errors="coerce").astype(float)
        frame[col] = amount.where(amount.abs() < float("inf"))

    first, last = dates(frame[FIRST]), dates(frame[LAST])
    late = (first > cut) | (last > cut)
    missing = ("", *NULL_TEXTS)
    undated = frame[FIRST].str.strip().isin(missing) & frame[LAST].str.strip().isin(missing)
    usable = ((first <= last) & ~late) | (undated & frame[PAYMENT].eq(0))
    frame[PAYMENT] = frame[PAYMENT].where(usable)
    stats["rows"] += len(frame)
    stats["late_dates"] += int(late.sum())
    stats["missing_or_excluded_payments"] += int(frame[PAYMENT].isna().sum())
    stats["missing_dues"] += int(frame[DUE].isna().sum())
    frame["month"] = cut.dt.to_period("M")
    return frame[["pair", "month", DUE, PAYMENT]]


def read_history(path, pairs, chunk_size):
    """Codificar los pares objetivo para conservar solo su historial en memoria."""
    stats = Counter()
    parts = []
    for frame in pd.read_csv(path, usecols=HISTORY, dtype="string", keep_default_na=False,
                             chunksize=chunk_size):
        frame["pair"] = pairs.get_indexer(pair_keys(frame))
        cleaned = clean_months(frame, stats)
        parts.append(cleaned.loc[cleaned["pair"] >= 0])
    history = pd.concat(parts, ignore_index=True)
    # Resolver ambigüedades después de reunir bloques, incluso si las filas están separadas.
    duplicate = history.duplicated(["pair", "month"], keep=False)
    stats["matched_rows"] = len(history)
    stats["ambiguous_rows"] = int(duplicate.sum())
    stats["ambiguous_keys"] = len(history[duplicate].drop_duplicates(["pair", "month"]))
    months = {month: rows.set_index("pair")[[DUE, PAYMENT]]
              for month, rows in history[~duplicate].groupby("month")}
    if any(not rows.index.is_unique for rows in months.values()):
        raise ValueError("Se encontraron claves históricas repetidas después del filtrado.")
    return months, dict(stats)


def monthly_features(pairs, period, history):
    """Alinear por par y por mes calendario, conservando huecos y el orden objetivo."""
    target = pd.Period(period, freq="M")
    payments, dues = {}, {}
    for lag in range(1, 7):
        source = history.get(target - lag)
        if source is None:
            payments[lag] = dues[lag] = pd.Series(float("nan"), index=pairs.index)
        else:
            payments[lag] = pairs.map(source[PAYMENT])
            dues[lag] = pairs.map(source[DUE])

    pay = pd.DataFrame(payments)
    due = pd.DataFrame(dues)
    result = pd.DataFrame(index=pairs.index)
    result["cuota_1m"] = due[1]
    result["pago_1m"] = pay[1]
    result["pago_relativo_1m"] = pay[1] / due[1].where(due[1] > 0)
    result["cambio_cuota_1m"] = due[1] - due[2]
    result["cambio_pago_3m"] = pay[1] - pay[3]
    for window in (3, 6):
        block = pay.loc[:, :window]
        observed = block.count(axis=1)
        result[f"meses_pago_observado_{window}m"] = observed
        result[f"pago_medio_{window}m"] = block.mean(axis=1)
        result[f"frecuencia_pago_positivo_{window}m"] = block.gt(0).sum(axis=1) / observed.where(observed > 0)
        result[f"cuota_media_{window}m"] = due.loc[:, :window].mean(axis=1)
    positive = pay.gt(0)
    result["meses_desde_pago_positivo_6m"] = positive.idxmax(axis=1).where(positive.any(axis=1))
    return result
