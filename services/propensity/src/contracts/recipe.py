"""Contratos de las recetas. Las ramas son secuencias sin referencias hacia atrás."""

import math
import re
import tomllib
from dataclasses import dataclass
from typing import Protocol

import pandas as pd


class Transformer(Protocol):
    def fit_transform(self, X: pd.DataFrame, y=None) -> pd.DataFrame: ...
    def transform(self, X: pd.DataFrame) -> pd.DataFrame: ...


class Estimator(Protocol):
    def fit(self, X, y): ...
    def predict_proba(self, X): ...


@dataclass(frozen=True)
class Branch:
    name: str
    columns: tuple[str, ...]
    steps: tuple[str, ...]


@dataclass(frozen=True)
class Recipe:
    config: dict
    branches: tuple[Branch, ...]


# nombre y versión → tipo de entrada, tipo de salida
TYPES = {
    "identity:v1": ("numeric", "numeric"),
    "log:v1": ("numeric", "numeric"),
    "median:v1": ("numeric", "complete"),
    "scale:v1": ("complete", "complete"),
    "bins:v1": ("numeric", "interval"),
    "onehot:v1": ("interval", "complete"),
    "woe:v1": ("interval", "complete"),
    "woe:v2": ("interval", "complete"),
}
PARAMETERS = {"logistic:v1": {"C": float}, "constant:v1": {},
              "random-forest:v1": {"n_estimators": int, "max_depth": int},
              "lightgbm:v1": {"n_estimators": int, "num_leaves": int, "learning_rate": float},
              "catboost:v1": {"iterations": int, "depth": int, "learning_rate": float},
              "xgboost:v1": {"n_estimators": int, "max_depth": int, "learning_rate": float}}


def load(path):
    with path.open("rb") as stream:
        return tomllib.load(stream)


WOE_KEYS = {"strategy", "folds", "alpha"}


def validate_woe(config):
    strategy = config.get("strategy", "cross_fit")
    folds, alpha = config.get("folds"), config.get("alpha")
    if type(alpha) not in (int, float) or not math.isfinite(alpha):
        raise ValueError("WoE requiere un alpha finito.")
    if strategy == "cross_fit":
        if type(folds) is not int or folds < 2 or alpha <= 0:
            raise ValueError("WoE por grupos requiere folds >= 2 y alpha positivo.")
    elif strategy in ("classic", "smoothed"):
        valid_alpha = alpha == 0 if strategy == "classic" else alpha > 0
        if folds is not None or not valid_alpha:
            raise ValueError("WoE de tabla completa requiere alpha compatible y omitir folds.")
    else:
        raise ValueError("Estrategia WoE desconocida.")
    return dict(config, strategy=strategy)


def validate(config, predictors):
    required = {"recipe", "dataset", "hypothesis", "reference", "model", "seed", "branches"}
    if not required <= config.keys() or config.keys() - required - {"params"} - WOE_KEYS:
        raise ValueError("Receta incompleta o con campos desconocidos.")
    for key in required - {"seed", "branches"}:
        if not isinstance(config[key], str) or not config[key].strip():
            raise ValueError(f"Campo inválido: {key}")
    if not re.fullmatch(r"[a-z0-9-]+:v[1-9]\d*", config["recipe"]):
        raise ValueError("Receta sin nombre y versión.")
    model = config["model"]
    if model not in PARAMETERS or not isinstance(config["branches"], dict) or not config["branches"]:
        raise ValueError("Modelo desconocido o ramas vacías.")
    if type(config["seed"]) is not int or not 0 <= config["seed"] < 2**31:
        raise ValueError("Semilla inválida.")
    params = config.get("params", {})
    if not isinstance(params, dict):
        raise ValueError("Se requiere una tabla de parámetros.")
    for key, value in params.items():
        kind = PARAMETERS[model].get(key)
        if not kind or type(value) not in (int, kind) or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{model}: parámetro inválido {key}")
    branches = []
    used = set()
    for name, branch in config["branches"].items():
        if (not isinstance(branch, dict) or not re.fullmatch("[a-z][a-z0-9]*", name)
                or set(branch) not in ({"columns", "steps"}, {"columns", "steps", "woe"})):
            raise ValueError(f"{name}: declarar solo columnas y pasos secuenciales.")
        cols = predictors if branch["columns"] == "*" else branch["columns"]
        if not isinstance(cols, list) or not all(isinstance(c, str) for c in cols):
            raise ValueError(f"{name}: lista de columnas inválida.")
        if not cols or len(set(cols)) != len(cols) or (
                set(cols) - set(predictors) or used.intersection(cols)):
            raise ValueError(f"{name}: columnas ausentes o duplicadas.")
        used.update(cols)
        steps = branch["steps"]
        if not isinstance(steps, list) or not steps:
            raise ValueError(f"{name}: faltan pasos.")
        if "woe:v2" in steps:
            options = branch.get("woe")
            if (not isinstance(options, dict) or set(options) != WOE_KEYS | {"missing_strategy"}
                    or options["strategy"] != "cross_fit"
                    or options["missing_strategy"] not in ("neutral", "observed", "smoothed")
                    or WOE_KEYS & config.keys()):
                raise ValueError("WoE v2 requiere política y ajuste cruzado por rama.")
            validate_woe(options)
        elif "woe" in branch:
            raise ValueError("Opciones locales sin WoE v2.")
        current = "numeric"
        for step in steps:
            if not isinstance(step, str) or step not in TYPES or TYPES[step][0] != current:
                raise ValueError(f"{name}: paso incompatible {step}")
            current = TYPES[step][1]
        if current == "interval" or (current != "complete" and model == "logistic:v1"):
            raise ValueError(f"{name}: salida incompatible con {model}")
        branches.append(Branch(name, tuple(cols), tuple(steps)))
    if any("woe:v1" in b.steps for b in branches):
        if any("woe:v2" in b.steps for b in branches):
            raise ValueError("No mezclar WoE global y por rama.")
        config = validate_woe(config)
    elif WOE_KEYS & config.keys():
        raise ValueError("Parámetros WoE sin ese paso.")
    return Recipe(config, tuple(branches))
