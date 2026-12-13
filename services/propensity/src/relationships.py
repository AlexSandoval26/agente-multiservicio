"""Claves mensuales candidatas y cruces diagnósticos, sin unir datos completos."""

import pandas as pd

CLIENT = "nit_enmascarado"
OBLIGATION = "num_oblig_enmascarado"


def month(values):
    text = values.astype("string").str.strip()
    dates = pd.to_datetime(text.where(text.str.fullmatch(r"\d{6}")), format="%Y%m", errors="coerce")
    daily = pd.to_datetime(text.where(text.str.fullmatch(r"\d{8}")), format="%Y%m%d", errors="coerce")
    return dates.fillna(daily).dt.strftime("%Y%m").astype("string")


def candidate_keys(frame):
    date = next((name for name in ("fecha_var_rpta_alt", "fecha_corte") if name in frame), None)
    if date and {CLIENT, OBLIGATION}.issubset(frame.columns):
        keys = frame[[CLIENT, OBLIGATION]].copy()
        keys["month"] = month(frame[date])
        invalid = int((frame[date].str.strip().ne("") & keys["month"].isna()).sum())
    elif {CLIENT, "year", "month"}.issubset(frame.columns):
        keys = frame[[CLIENT]].copy()
        text = frame["year"] + frame["month"].str.zfill(2)
        keys["month"] = month(text)
        invalid = int((frame[["year", "month"]].ne("").all(axis=1) & keys["month"].isna()).sum())
    elif "ID" in frame:
        keys, invalid = frame[["ID"]].copy(), 0
    else:
        return pd.DataFrame(index=frame.index), 0
    return keys, invalid


def valid_keys(keys):
    return keys.notna().all(axis=1) & keys.apply(lambda col: col.str.strip().ne("")).all(axis=1)


def target_keys(path, chunk_size):
    columns = pd.read_csv(path, nrows=0).columns
    if "fecha_var_rpta_alt" not in columns:
        return None
    required = [CLIENT, OBLIGATION, "fecha_var_rpta_alt"]
    if not set(required).issubset(columns):
        raise ValueError("La base de respuesta carece de identificadores para los cruces candidatos.")
    chunks = pd.read_csv(path, usecols=required, dtype="string", keep_default_na=False, chunksize=chunk_size)
    parts = [candidate_keys(chunk)[0] for chunk in chunks]
    return pd.concat(parts, ignore_index=True)


def assess_join(left, right_counts, right_columns, lag):
    keys = left[right_columns].copy()
    dates = pd.to_datetime(keys["month"], format="%Y%m", errors="coerce")
    keys["month"] = (dates.dt.to_period("M") - lag).dt.strftime("%Y%m").astype("string")
    valid = keys.loc[valid_keys(keys)]
    matches = pd.Series([right_counts.get(key, 0) for key in valid.itertuples(index=False, name=None)], index=valid.index, dtype="int64")
    matched = matches.gt(0)
    if not matched.any():
        cardinality = "sin_coincidencias"
    else:
        left_many = valid.loc[matched].duplicated().any()
        right_many = matches.loc[matched].gt(1).any()
        cardinality = ("muchos" if left_many else "uno") + ":" + ("muchos" if right_many else "uno")
    joined_rows = int(matches.clip(lower=1).sum()) + len(keys) - len(valid)
    return {
        "months_before_target": lag, "key_columns": right_columns,
        "left_rows": len(keys), "invalid_left_keys": len(keys) - len(valid),
        "matched_left_rows": int(matched.sum()), "unmatched_valid_left_rows": int((~matched).sum()),
        "coverage": float(matched.sum() / len(keys)) if len(keys) else None,
        "matched_cardinality": cardinality, "inner_join_rows": int(matches.sum()),
        "left_join_rows": joined_rows,
        "left_join_expansion": joined_rows / len(keys) if len(keys) else None,
    }
