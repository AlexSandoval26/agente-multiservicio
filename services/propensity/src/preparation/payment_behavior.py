"""Medir cobertura de cuotas por obligación sin consultar la etiqueta."""

from collections import Counter

import numpy as np
import pandas as pd

from preparation.features import CUTOFF, DUE, HISTORY, PAYMENT, clean_months, pair_keys
from shared.schema import CLIENT, PERIOD

COMPONENT = "payment-behavior:v1"
FULL = "frecuencia_cuota_cubierta_6m"
PARTIAL = "frecuencia_pago_parcial_6m"
STREAK = "racha_sin_cubrir_6m"
SPREAD = "dispersion_pago_relativo_6m"
CHANGE = "cambio_pago_relativo_6m"
OTHER = "cobertura_otras_obligaciones_6m"
COUNT = "cantidad_otras_obligaciones_6m"
AVAILABLE = "disponibilidad_otras_obligaciones_6m"
SIGNALS = [FULL, PARTIAL, STREAK, SPREAD, CHANGE, OTHER]
FLAGS = ["porc_pago", "marca_pago", "ajustes_banco"]


def inspect_payments(frame, stats):
    """Contrastar pagos con las marcas del mismo corte, sin usarlas como variables."""
    due, pay = frame[DUE], frame[PAYMENT]
    valid = due.gt(0) & pay.ge(0)
    ratio = pay / due.where(valid)
    pct = pd.to_numeric(frame.porc_pago, errors="coerce")
    comparable = valid & pct.notna()
    stats["comparable"] += int(valid.sum())
    stats["negative_payment"] += int(pay.lt(0).sum())
    stats["nonpositive_due"] += int(due.le(0).sum())
    stats["overpaid"] += int(ratio.gt(1).sum())
    stats["pct_present"] += int(comparable.sum())
    stats["pct_consistent"] += int((comparable & (100 * ratio - pct).abs().le(.5)).sum())
    for name, mask in [("NO_PAGO", pay.eq(0)), ("PAGO_MENOS", ratio.between(0, 1, inclusive="neither")),
                       ("IGUAL", pay.eq(due)), ("PAGO_MAS", pay.gt(due))]:
        tagged = valid & frame.marca_pago.eq(name)
        stats[name] += int(tagged.sum())
        stats[name + "_consistent"] += int((tagged & mask).sum())
    stats["adjustment_flag"] += int((valid & frame.ajustes_banco.ne("NO")).sum())
    return pct.astype(float)


def index_month(block, stats):
    duplicate = block.pair.duplicated(keep=False)
    stats["ambiguous_rows"] += int(duplicate.sum())
    unique = block.loc[~duplicate]
    per_client = unique.groupby("client")[PAYMENT].agg(["count", "nunique", "max"])
    multiple = per_client["count"].gt(1)
    stats["multiple_client_months"] += int(multiple.sum())
    stats["distinct_payments"] += int(per_client["nunique"].gt(1).sum())
    stats["same_positive"] += int((multiple & per_client["max"].gt(0) & per_client["nunique"].eq(1)).sum())
    ratio = unique[PAYMENT] / unique[DUE].where(unique[DUE].gt(0) & unique[PAYMENT].ge(0))
    ratios = ratio.where(np.isfinite(ratio))
    if "pct" in unique:
        # En clientes con varios pagos distintos, contrastar el porcentaje de cada obligación.
        multi = unique.client.isin(per_client.index[per_client["nunique"].gt(1)])
        checked = multi & ratios.notna() & unique.pct.notna()
        stats["multiple_pct_checked"] += int(checked.sum())
        stats["multiple_pct_consistent"] += int((checked & (ratios * 100 - unique.pct).abs().le(.5)).sum())
    observed = block.drop_duplicates("pair").groupby("client").size().rename("seen")
    totals = pd.DataFrame(dict(valid=ratios.notna(), covered=ratios.ge(1))).groupby(unique.client).sum()
    totals = totals.join(observed, how="outer").fillna(0)
    own = pd.DataFrame({"ratio": ratios, "pair": block.pair}).drop_duplicates("pair")
    return own.set_index("pair").ratio, totals


def read_payments(path, customers, start, stop, chunk_size=50000):
    """Todas las obligaciones de los clientes seleccionados, incluso fuera de la muestra."""
    pieces = {}
    stats = Counter()
    for frame in pd.read_csv(path, usecols=HISTORY + FLAGS, dtype="string", keep_default_na=False,
                             chunksize=chunk_size):
        month = frame[CUTOFF].str.slice(0, 6)
        keep = month.ge(start) & month.lt(stop) & frame[CLIENT].isin(customers)
        frame = frame.loc[keep].copy()
        if frame.empty:
            continue
        frame["pair"] = pair_keys(frame)
        clean = clean_months(frame, stats)
        pct = inspect_payments(frame, stats)
        clean = clean.assign(client=frame[CLIENT], pct=pct)
        for period, subset in clean.groupby("month"):
            pieces.setdefault(period, []).append(subset.drop(columns="month"))
    history = {}
    for period in sorted(pieces):
        history[period] = index_month(pd.concat(pieces.pop(period), ignore_index=True), stats)
    return history, dict(stats)


def calculate(ratios):
    ratios = ratios.astype(float)
    valid = ratios.notna()
    support = valid.sum(axis=1)
    full = ratios.ge(1).sum(axis=1)
    zero = ratios.eq(0).sum(axis=1)
    partial = support - full - zero
    denominator = support.where(support.gt(0))
    recent = ratios.iloc[:, 0]
    prior = ratios.iloc[:, 1:].median(axis=1)
    dispersion = ratios.sub(ratios.median(axis=1), axis=0).abs().median(axis=1)
    streak = ratios.lt(1).cumprod(axis=1).sum(axis=1)
    # El primer hueco o el extremo de la ventana censura la racha observada.
    before_gap = valid.cumprod(axis=1).sum(axis=1)
    out = pd.DataFrame(dict(support=support, full=full, zero=zero, partial=partial,
                            censored=streak.eq(before_gap) & recent.notna()))
    out[FULL] = full / denominator
    out[PARTIAL] = partial / denominator
    out[STREAK] = streak.where(recent.notna())
    out[SPREAD] = dispersion.where(support.ge(2))
    out[CHANGE] = recent - prior
    return out


def behavior(keys, history):
    parts = []
    for period, group in keys.groupby(PERIOD):
        identifiers = group.ID.str.split("#", expand=True)
        client = identifiers[0]
        pair = client + "#" + identifiers[2]
        other = pd.DataFrame(0., index=group.index, columns=["valid", "covered", "seen"])
        ratios = pd.DataFrame(index=group.index)
        distinct = set()
        for lag in range(1, 7):
            month = pd.Period(period, freq="M") - lag
            if month not in history:
                ratios[lag] = np.nan
                continue
            values, totals = history[month]
            distinct.update(values.index[values.notna()])
            ratios[lag] = pair.map(values).astype(float)
            other += totals.reindex(client).set_axis(group.index).fillna(0)
            other["seen"] -= pair.isin(values.index).astype(int)
        out = calculate(ratios)
        denom = other.valid - out.support
        covered = other.covered - out.full
        out[OTHER] = covered / denom.where(denom.gt(0))
        out["other_support"] = denom
        counts = Counter(key.partition("#")[0] for key in distinct)
        out[COUNT] = client.map(dict(counts)).fillna(0).astype(int) - out.support.gt(0).astype(int)
        out[AVAILABLE] = denom.gt(0).astype(int)
        if not (out[COUNT].between(0, denom) & out[COUNT].gt(0).eq(denom.gt(0))).all():
            raise ValueError("Cantidad de obligaciones inconsistente.")
        out["other_seen"] = other.seen
        if not (covered.between(0, denom) & denom.le(other.seen)).all():
            raise ValueError("La exclusión de la obligación actual no concilia.")
        parts.append(out)
    return pd.concat(parts, verify_integrity=True).loc[keys.index]
