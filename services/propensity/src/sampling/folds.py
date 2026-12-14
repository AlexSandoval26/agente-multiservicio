"""Validación interna sobre la selección de entrenamiento exclusivamente."""

import numpy as np
from sklearn.model_selection import GroupKFold, KFold, StratifiedGroupKFold, StratifiedKFold

from contracts.population import GROUP_FOLDS
from sampling.selection import clients, stable_order
from shared.schema import PERIOD


class CrossValidator:
    def __init__(self, config):
        self.config = config

    def split(self, keys, y):
        mode = self.config["strategy"]
        if mode == "none":
            return
        n = self.config["folds"]
        if mode == "temporal":
            months = sorted(keys[PERIOD].unique())
            if len(months) <= n:
                raise ValueError("Meses insuficientes tras el muestreo.")
            for month in months[-n:]:
                yield np.flatnonzero(keys[PERIOD] < month), np.flatnonzero(keys[PERIOD] == month)
            return
        order = stable_order(keys)
        groups = None
        if mode in GROUP_FOLDS:
            groups = clients(keys).iloc[order].to_numpy()
            if len(np.unique(groups)) < n:
                raise ValueError("Clientes insuficientes para los pliegues.")
        if len(y) < n or (mode.startswith("stratified") and y.value_counts().min() < n):
            raise ValueError("Filas o clases insuficientes para los pliegues.")
        methods = {"kfold": KFold, "stratified_kfold": StratifiedKFold,
                   "group_kfold": GroupKFold, "stratified_group_kfold": StratifiedGroupKFold}
        splitter = methods[mode](n_splits=n, shuffle=True, random_state=self.config["seed"])
        for fit, valid in splitter.split(order, y.iloc[order], groups):
            yield np.sort(order[fit]), np.sort(order[valid])
