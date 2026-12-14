"""Transformaciones por columna sobre tablas con índice de fila y grupo."""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from validation.feature_stats import assign, intervals


class Bins(TransformerMixin, BaseEstimator):
    def fit(self, X, y=None):
        self.rules_ = {c: intervals(X[c]) for c in X}
        return self

    def transform(self, X):
        return pd.DataFrame({c: assign(X[c], rule) for c, rule in self.rules_.items()}, index=X.index)


class SeparationError(ValueError):
    """Una clase ausente impide estimar el WoE clásico."""


class WoE(TransformerMixin, BaseEstimator):
    def __init__(self, folds, alpha, strategy="cross_fit", missing_strategy=None):
        self.missing_strategy = missing_strategy
        self.strategy = strategy
        self.folds = folds
        self.alpha = alpha

    def fit(self, X, y):
        if set(y) != {0, 1}:
            raise ValueError("WoE requiere ambas clases en cada ajuste.")
        self.maps_ = {}
        tables = {}
        self.tables_ = {"train": tables}
        for col in X:
            raw = pd.crosstab(X[col], y)
            if self.strategy == "classic" and (raw == 0).any().any():
                code = raw.index[(raw == 0).any(axis=1)][0]
                raise SeparationError(f"WoE clásico inviable en {col}, categoría {code} con una sola clase.")
            counts = raw + self.alpha
            shares = counts / counts.sum()
            weights = np.log(shares[1] / shares[0])
            calculated = weights.copy()
            support = raw.drop(index=0, errors="ignore").sum(axis=1)
            k = float(support.median()) if not support.empty else 0.
            if self.missing_strategy and 0 in weights:
                if self.missing_strategy == "neutral" or support.empty:
                    weights.loc[0] = 0.
                elif self.missing_strategy == "smoothed":
                    n = raw.loc[0].sum()
                    weights.loc[0] *= n / (n + k)
            self.maps_[col] = weights.to_dict()
            observed = raw / raw.sum()
            descriptive = (observed[1] - observed[0]) * (
                np.log(observed[1].where(observed[1] > 0)) - np.log(observed[0].where(observed[0] > 0)))
            tables[col] = raw.rename(columns={0: "zeros", 1: "ones"}).assign(
                woe=weights, iv_applied=(shares[1] - shares[0]) * weights, iv_raw=descriptive)
            if self.missing_strategy:
                tables[col]["woe_calculated"] = calculated
                tables[col].attrs.update(reference_rate=float(y.mean()), k=k)
        return self

    def transform(self, X):
        return pd.DataFrame({c: X[c].map(table).fillna(0.) for c, table in self.maps_.items()})

    def fit_transform(self, X, y):
        self.fit(X, y)
        if self.strategy != "cross_fit":
            return self.transform(X)
        groups = X.index.get_level_values("group")
        result = pd.DataFrame(index=X.index, columns=X.columns, dtype=float)
        splits = GroupKFold(self.folds).split(X, groups=groups)
        for number, (fit, holdout) in enumerate(splits, 1):
            encoder = WoE(self.folds, self.alpha, missing_strategy=self.missing_strategy).fit(X.iloc[fit], y.iloc[fit])
            self.tables_[f"fold_{number}"] = encoder.tables_["train"]
            result.iloc[holdout] = encoder.transform(X.iloc[holdout]).to_numpy()
        return result


def log_amounts(X):
    values = X.copy()
    for col in X:
        if col.startswith(("pago_medio_", "cuota_media_")) or col in ("pago_1m", "cuota_1m"):
            values[col] = np.log1p(X[col].clip(lower=0)).where(X[col] >= 0, X[col])
    return values


def make_step(name, config):
    factories = {
        "identity:v1": FunctionTransformer,
        "log:v1": lambda: FunctionTransformer(log_amounts),
        "median:v1": lambda: SimpleImputer(strategy="median", keep_empty_features=True),
        "scale:v1": StandardScaler,
        "bins:v1": Bins,
        "onehot:v1": lambda: OneHotEncoder(handle_unknown="ignore", sparse_output=False),
        "woe:v2": lambda: WoE(**config),
        "woe:v1": lambda: WoE(config.get("folds"), config["alpha"], config["strategy"]),
    }
    step = factories[name]()
    if name in ("median:v1", "scale:v1", "onehot:v1"):
        step.set_output(transform="pandas")
    return step
