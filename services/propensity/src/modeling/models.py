"""Estimadores binarios con semilla explícita."""

from sklearn.ensemble import RandomForestClassifier
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from xgboost import XGBClassifier

from contracts.recipe import Estimator


def estimator(config) -> Estimator:
    params = config.get("params", {})
    seed = config["seed"]
    if config["model"] == "constant:v1":
        return DummyClassifier(strategy="constant", constant=1)
    if config["model"] == "logistic:v1":
        return LogisticRegression(random_state=seed, max_iter=1000, **params)
    if config["model"] == "catboost:v1":
        from catboost import CatBoostClassifier

        return CatBoostClassifier(random_seed=seed, thread_count=1, verbose=False,
                                  allow_writing_files=False, **params)
    if config["model"] == "lightgbm:v1":
        from lightgbm import LGBMClassifier

        return LGBMClassifier(random_state=seed, n_jobs=1, verbosity=-1, **params)
    if config["model"] == "random-forest:v1":
        return RandomForestClassifier(random_state=seed, n_jobs=1, **params)
    if config["model"] == "xgboost:v1":
        return XGBClassifier(random_state=seed, n_jobs=1, **params)
    raise ValueError("Modelo desconocido.")
