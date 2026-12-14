"""Estimadores binarios con semilla explícita."""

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
    return XGBClassifier(random_state=seed, n_jobs=1, **params)
