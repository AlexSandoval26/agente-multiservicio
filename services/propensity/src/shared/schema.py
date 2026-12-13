"""Columnas, claves y conciliación de obligaciones entre etapas."""

CLIENT = "nit_enmascarado"
OBLIGATION = "num_oblig_enmascarado"
TARGET = "var_rpta_alt"
EVENT = "tipo_var_rpta_alt"
PERIOD = "fecha_var_rpta_alt"
KEY = [CLIENT, OBLIGATION, PERIOD]
ORIGINAL = "num_oblig_orig_enmascarado"
NULL_TEXTS = ("NULL", "null", "NaN", "nan", "None", "none", "N/A", "NA", "\\N")


def submission_ids(frame):
    return frame[CLIENT] + "#" + frame[ORIGINAL] + "#" + frame[OBLIGATION]


def check_submission(frame, ids):
    keys = submission_ids(frame)
    if not keys.is_unique or not ids.is_unique or set(keys) != set(ids):
        raise ValueError("La correspondencia entre OOT y la plantilla debe ser uno a uno.")
    return int((keys.to_numpy() != ids.to_numpy()).sum())
