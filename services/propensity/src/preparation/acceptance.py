"""Historia de eventos conocidos, sin inferir respuestas en meses ausentes."""

import pandas as pd

from shared.schema import CLIENT, EVENT, OBLIGATION, ORIGINAL, PERIOD, TARGET

COMPONENT = "acceptance-history:v1"
ACCEPT = "aceptacion_previa"
MONTHS = "meses_oferta_conocida"
RATE = "tasa_meses_aceptacion"
LAST = "meses_desde_aceptacion"
CROSS = "aceptacion_otras_obligaciones"
INTEREST = "interes_previo"
REJECT = "rechazo_previo"
APPLIED = "aplicacion_previa"
DELAY = "aceptacion_previa_m2"
FIELDS = [ACCEPT, MONTHS, RATE, LAST, CROSS, INTEREST, REJECT, APPLIED, DELAY]
CODES = ["a_uno_tipo_1", "b_uno_tipo_2", "c_uno_tipo_3", "d_cero_tipo_1", "e_cero_tipo_2"]


def classify(raw):
    code = raw[EVENT]
    if not code.isin(CODES).all() or not code.isin(CODES[:3]).eq(raw[TARGET].astype(int)).all():
        raise ValueError("Respuesta desconocida o contradictoria con la etiqueta.")
    return raw.assign(known=code.isin(CODES[:4]), accepted=code.isin(CODES[:2]),
                      interest=code.eq(CODES[2]), rejected=code.eq(CODES[3]), applied=code.eq(CODES[0]))


def state(yes, known):
    return yes.gt(0).astype(float).where(known.gt(0))


def at_cut(keys, past, month):
    identifiers = keys.ID.str.split("#", expand=True)
    client, original, current = (identifiers[i] for i in range(3))
    columns = ["known", "accepted", "interest", "rejected", "applied"]
    monthly = past.groupby([CLIENT, PERIOD])[columns].max().reset_index()
    sums = monthly.groupby(CLIENT)[columns].sum().reindex(client).set_axis(keys.index)
    out = pd.DataFrame(index=keys.index)
    out[MONTHS] = sums.known.astype(float)
    out[ACCEPT] = state(sums.accepted, sums.known)
    out[RATE] = sums.accepted / sums.known.where(sums.known.gt(0))
    for field, flag in [(INTEREST, "interest"), (REJECT, "rejected"), (APPLIED, "applied")]:
        out[field] = state(sums[flag], sums.known)
    period = pd.Period(month, freq="M")
    last = monthly[monthly.accepted].groupby(CLIENT)[PERIOD].max()
    ages = {m: period.ordinal - pd.Period(m, freq="M").ordinal for m in last.unique()}
    out[LAST] = client.map(last).map(ages).astype(float)
    older = monthly[monthly[PERIOD] < (period - 1).strftime("%Y%m")].groupby(CLIENT)[columns].sum()
    out[DELAY] = state(client.map(older.accepted), client.map(older.known))

    # Para indicadores de existencia, restar todas las filas propias antes del OR.
    flags = ["known", "accepted"]
    totals = past.groupby(CLIENT)[flags].sum().reindex(client, fill_value=0).set_axis(keys.index)
    for key, values, name in [(OBLIGATION, current, "same"), (ORIGINAL, original, "original")]:
        pairs = pd.MultiIndex.from_arrays([client, values])
        own = past.groupby([CLIENT, key])[flags].sum().reindex(pairs, fill_value=0).set_axis(keys.index)
        out[name] = state(own.accepted, own.known)
        if key == OBLIGATION:
            other = totals - own
            out[CROSS] = state(other.accepted, other.known)
    return out.astype(float)


def history(keys, events):
    if not keys.index.is_unique:
        raise ValueError("Índice de objetivos repetido.")
    blocks = [at_cut(group, events.loc[events[PERIOD] < month], month)
              for month, group in keys.groupby(PERIOD)]
    return pd.concat(blocks, verify_integrity=True).loc[keys.index]
