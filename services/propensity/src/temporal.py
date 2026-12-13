"""R05. Cobertura mensual y fechas auxiliares frente al mes de cada fila."""

from collections import Counter

import pandas as pd

from quality import NULL_TEXTS
from relationships import month
from response import PERIOD

AUXILIARY = ("fecha_pago_minima", "fecha_pago_maxima", "f_vinc", "f_ult_mantenimiento")
COLUMNS = (PERIOD, "fecha_corte", "year", "month", "ingestion_day", *AUXILIARY)


def calendar(text, daily=False):
    # Validar una vez por fecha distinta y conservar el peso de cada fila.
    dates = pd.Series(text.unique(), dtype="string")
    cleaned = dates.str.strip()
    if daily:
        cleaned = cleaned.str.replace(r"\.0$", "", regex=True)
        cleaned = cleaned.where(cleaned.str.fullmatch(r"\d{8}"))
    return text.map(dict(zip(dates, month(cleaned)))).astype("string")


def temporal(path, columns, chunk_size):
    selected = [key for key in COLUMNS if key in columns]
    key = next((k for k in (PERIOD, "fecha_corte") if k in columns), None)
    if not key and not {"year", "month"}.issubset(selected):
        return None
    months, invalid, checks = Counter(), 0, {}
    for frame in pd.read_csv(path, usecols=selected, dtype="string", keep_default_na=False, chunksize=chunk_size):
        raw = frame[key] if key else frame["year"] + frame["month"].str.zfill(2)
        period = calendar(raw)
        months.update(period.value_counts().to_dict())
        invalid += int(period.isna().sum())
        if "ingestion_day" in frame:
            frame["ingestion_day"] = raw + frame["ingestion_day"].str.zfill(2)
        for name in (*AUXILIARY, "ingestion_day"):
            if name not in frame:
                continue
            text = frame[name]
            missing = text.str.strip().isin(("", *NULL_TEXTS))
            observed = calendar(text, daily=True)
            counts = checks.setdefault(name, Counter())
            counts.update({
                "missing_or_marker": int(missing.sum()),
                "invalid": int((observed.isna() & ~missing).sum()),
                "valid": int(observed.notna().sum()),
                "after_month": int((observed > period).sum()),
            })
    return {"period": key or "year + month", "months": dict(sorted(months.items())),
            "invalid_period": invalid, "dates": checks}
