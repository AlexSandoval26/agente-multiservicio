"""Perfil histórico por cliente. Las funciones de cruce no reciben etiquetas."""

import numpy as np
import pandas as pd

from sampling.selection import clients
from shared.schema import CLIENT, NULL_TEXTS, PERIOD

COMPONENT = "customer-profile-history:v1"
TENURE = "antiguedad_vinculacion"
RATIO = "egresos_sobre_ingresos"
AVAILABLE = "perfil_disponible"
FEATURES = (TENURE, RATIO)
DATE = "fecha_perfil"
FIELDS = [CLIENT, "year", "month", "ingestion_day", "f_vinc", "f_ult_mantenimiento",
          "total_ing", "egresos_mes", "tipo_cli", "segm"]


def parse_date(values):
    text = values.str.replace(r"\.0+$", "", regex=True)
    return pd.to_datetime(text.where(text.str.fullmatch(r"\d{8}")), format="%Y%m%d", errors="coerce")


def amounts(values):
    numeric = pd.to_numeric(values, errors="coerce").astype(float)
    return numeric.where(np.isfinite(numeric) & numeric.ge(0))


def prepare_profiles(raw):
    data = raw[FIELDS].apply(lambda col: col.astype("string").str.strip())
    data = data.replace(["", *NULL_TEXTS], pd.NA)
    data[DATE] = parse_date(data.year + data.month.str.zfill(2) + data.ingestion_day.str.zfill(2))
    linked = parse_date(data.f_vinc)
    updated = parse_date(data.f_ult_mantenimiento)
    invalid = (data[CLIENT].isna() | data[DATE].isna() | linked.gt(data[DATE]) |
               updated.gt(data[DATE]) | (data.f_ult_mantenimiento.notna() & updated.isna()))
    clean = data.loc[~invalid].drop_duplicates().copy()
    conflict = clean.duplicated([CLIENT, DATE], keep=False)
    quality = dict(rows=len(data), invalid=int(invalid.sum()),
                   repeated=len(data) - int(invalid.sum()) - len(clean),
                   conflicting=int(conflict.sum()))
    clean = clean.loc[~conflict].copy()
    if clean.empty:
        raise ValueError("No hay perfiles con fecha y clave válidas.")
    clean["linked"] = linked.loc[clean.index]
    income = amounts(clean.total_ing)
    expense = amounts(clean.egresos_mes)
    ratio = expense / income.where(income.gt(0))
    clean[RATIO] = ratio.where(np.isfinite(ratio))
    quality.update(income_zero=int(income.eq(0).sum()), expense_zero=int(expense.eq(0).sum()),
                   ratio_over_one=int(clean[RATIO].gt(1).sum()),
                   invalid_link=int((clean.f_vinc.notna() & clean.linked.isna()).sum()))
    for name, values in (("total_ing", income), ("egresos_mes", expense), ("ratio", clean[RATIO])):
        quality[name] = dict(missing=int(values.isna().sum()),
                             quantiles={str(q): float(value) for q, value in
                                        values.dropna().quantile([0, .5, .99, 1]).items()
                                        if pd.notna(value)})
    return clean.sort_values(DATE), quality


def snapshot(history, month, window=6):
    """Una foto por cliente. Un dato ausente no se rellena desde otra foto."""
    cutoff = pd.to_datetime(month, format="%Y%m")
    start = cutoff - pd.DateOffset(months=window)
    eligible = history.loc[history[DATE].ge(start) & history[DATE].lt(cutoff)]
    last = eligible.drop_duplicates(CLIENT, keep="last").set_index(CLIENT)
    link = last.linked
    # Meses completos al inicio del mes objetivo.
    age = (cutoff.year - link.dt.year) * 12 + cutoff.month - link.dt.month
    result = last[[RATIO, "segm", "tipo_cli"]].copy()
    result[TENURE] = age - (link.dt.day > cutoff.day).astype(int)
    result["lag"] = (cutoff.year - last[DATE].dt.year) * 12 + cutoff.month - last[DATE].dt.month
    return result


def attach(keys, snapshots):
    blocks = []
    for month, group in keys.groupby(PERIOD, sort=False):
        block = snapshots[month].reindex(clients(group)).set_axis(group.index)
        blocks.append(block)
    frame = pd.concat(blocks).reindex(keys.index)
    frame[AVAILABLE] = frame.lag.notna().astype(int)
    if not keys.index.is_unique or len(frame) != len(keys) or not frame.index.equals(keys.index):
        raise ValueError("Perfil desalineado.")
    return frame


def coverage(keys, features, population):
    rows = []
    for month, group in keys.groupby(PERIOD):
        block = features.loc[group.index]
        ids = clients(group)
        for unit, view in [("filas", block), ("clientes", block.loc[~ids.duplicated()])]:
            has = view[AVAILABLE].eq(1)
            row = dict(population=population, month=month, unit=unit, total=len(view),
                       absent=int((~has).sum()), lag_counts={str(int(k)): int(v)
                       for k, v in view.lag.value_counts().items()})
            for window in (1, 3, 6):
                row[f"available_{window}m"] = int(view.lag.le(window).sum())
            for name in (*FEATURES, "segm", "tipo_cli"):
                row[name] = dict(observed=int(view[name].notna().sum()),
                                 missing_in_profile=int((has & view[name].isna()).sum()))
            rows.append(row)
    return rows
