"""Cruces históricos por obligación o cliente para la revisión final de variables."""

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc

from preparation.features import CUTOFF, HISTORY, PAYMENT, clean_months, dates
from preparation.profiles import DATE, parse_date
from shared.schema import CLIENT, NULL_TEXTS, OBLIGATION, ORIGINAL, PERIOD

MORA = "min_mora max_mora dias_mora_fin vlr_obligacion vlr_vencido saldo_capital endeudamiento".split()
GESTION = ("cant_gestiones cant_gestiones_binario rpc promesas_cumplidas cant_promesas_cumplidas_binario "
           "cant_acuerdo cant_acuerdo_binario cant_alter_posibles").split()
OPCIONES = ("desc_alternativa1 desc_alternativa2 desc_alternativa3 alter_posible1_2 alter_posible2_2 "
            "alter_posible3_2 descripcion_ranking_mejor_ult descripcion_ranking_post_ult "
            "marca_alt_rank marca_alt_apli alternativa_aplicada_agr marca_agrupada_rgo "
            "marca_alternativa marca_alternativa_orig").split()
DEV_CAT = ["rango_mora", "producto_cons", "banca"]
PERFIL_NUM = "total_ing egresos_mes tot_activos tot_pasivos tot_patrimonio".split()
PERFIL_CAT = "tipo_cli ctrl_terc segm subsegm sector subsector act_econom ciiu".split()
MAESTRA_CAT = "producto aplicativo segmento marca_pago ajustes_banco".split()
SCORES = "lote prob_propension prob_alrt_temprana prob_auto_cura".split()


def ids(keys, role):
    parts = keys.ID.str.split("#", expand=True)
    if role == "profile":
        return parts[0]
    if role == "development":
        return keys.ID
    return parts[0] + "#" + parts[2]


def source_key(data, role):
    if role == "profile":
        return data[CLIENT]
    pair = data[CLIENT] + "#" + data[OBLIGATION]
    return data[CLIENT] + "#" + data[ORIGINAL] + "#" + data[OBLIGATION] if role == "development" else pair


def numeric(data, columns):
    for field in columns:
        values = pd.to_numeric(data[field], errors="coerce").astype(float)
        data[field] = values.where(np.isfinite(values))


def read_source(path, role, keys, months, numbers, categories):
    """Proyectar columnas y retener únicamente claves y cortes de desarrollo."""
    extras = {
        "development": [CLIENT, ORIGINAL, OBLIGATION, PERIOD],
        "profile": [CLIENT, "year", "month", "ingestion_day", "f_vinc", "f_ult_mantenimiento"],
        "history": HISTORY,
        "scores": [CLIENT, OBLIGATION, CUTOFF],
    }[role]
    pieces = []
    details = dict(matched=0, invalid_dates=0, ambiguous=0)
    requested = list(dict.fromkeys(extras + numbers + categories))
    target_keys = pa.array(keys, type=pa.large_string())
    for raw in pd.read_csv(path, usecols=requested, dtype="string", keep_default_na=False, chunksize=35000):
        month = (raw[PERIOD] if role == "development" else
                 raw.year + raw.month.str.zfill(2) if role == "profile" else raw[CUTOFF].str.slice(0, 6))
        join = source_key(raw, role)
        keep = month.isin(months) & pc.is_in(pa.array(join, type=pa.large_string()),
                                             value_set=target_keys).to_numpy(zero_copy_only=False)
        raw = raw.loc[keep].copy()
        if raw.empty:
            continue
        raw["key"] = join.loc[keep]
        raw["month"] = month.loc[keep]
        details["matched"] += len(raw)
        if role == "profile":
            raw[DATE] = parse_date(raw["month"] + raw.ingestion_day.str.zfill(2))
            linked, updated = parse_date(raw.f_vinc), parse_date(raw.f_ult_mantenimiento)
            valid = (raw[DATE].notna() & ~linked.gt(raw[DATE]) & ~updated.gt(raw[DATE])
                     & (updated.notna() | raw.f_ult_mantenimiento.isin(("", *NULL_TEXTS))))
            details["invalid_dates"] += int((~valid).sum())
            raw = raw.loc[valid]
        if role == "history":
            raw["pair"] = raw["key"]
            clean = clean_months(raw, {k: 0 for k in
                                 ("rows", "late_dates", "missing_or_excluded_payments", "missing_dues")})
            # La marca de pago requiere los mismos controles que el importe.
            raw["marca_pago"] = raw.marca_pago.where(clean[PAYMENT].notna())
            valid = dates(raw[CUTOFF], cutoff=True).notna()
            raw = raw.loc[valid]
        if role == "scores":
            valid = dates(raw[CUTOFF], cutoff=True).notna()
            details["invalid_dates"] += int((~valid).sum())
            raw = raw.loc[valid]
        raw = raw[["key", "month", *([DATE] if role == "profile" else []), *numbers, *categories]]
        numeric(raw, numbers)
        for field in categories:
            raw[field] = raw[field].str.strip().replace(["", *NULL_TEXTS], pd.NA)
        pieces.append(raw)
    if not pieces:
        raise ValueError(f"Sin coincidencias en {role}.")
    data = pd.concat(pieces, ignore_index=True)
    grain = ["key", DATE if role == "profile" else "month"]
    # Cualquier multiplicidad a la granularidad original queda excluida.
    ambiguous = data.duplicated(grain, keep=False)
    details["ambiguous"] = int(ambiguous.sum())
    return data.loc[~ambiguous], details


def align(keys, role, history, numbers, categories):
    fields = numbers + categories
    parts = []
    for month, target in keys.groupby(PERIOD):
        current = pd.Period(month, freq="M")
        lag_months = [(current - lag).strftime("%Y%m") for lag in range(1, 7)]
        k = ids(target, role)
        if role == "profile":
            before = history.loc[history.month.isin(lag_months)].sort_values(DATE)
            previous = before.drop_duplicates("key", keep="last").set_index("key")
        else:
            previous = history.loc[history.month.eq(lag_months[0])].set_index("key")
        out = previous[fields].reindex(k).set_axis(target.index)
        if role == "development":
            for field in ["dias_mora_fin", "vlr_vencido", "saldo_capital", "endeudamiento",
                          "rpc", "cant_acuerdo", "promesas_cumplidas", "cant_gestiones"]:
                older = [history.loc[history.month.eq(lag)].set_index("key")[field].reindex(k).to_numpy()
                         for lag in lag_months[1:3]]
                series = pd.DataFrame({0: out[field], 1: older[0], 2: older[1]})
                out[field + "_media3"] = series.mean(axis=1)
                if field in MORA:
                    out[field + "_cambio3"] = out[field] - series[[1, 2]].mean(axis=1)
            out["vencido_sobre_saldo"] = out.vlr_vencido / out.saldo_capital.where(out.saldo_capital.gt(0))
        if role == "profile":
            out["pasivos_sobre_activos"] = out.tot_pasivos / out.tot_activos.where(out.tot_activos.gt(0))
            out["ingreso_menos_egresos"] = out.total_ing - out.egresos_mes
        parts.append(out)
    return pd.concat(parts, verify_integrity=True).loc[keys.index].add_prefix(role + "_")
