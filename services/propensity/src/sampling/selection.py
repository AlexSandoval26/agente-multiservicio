"""Posiciones reproducibles por fila o cliente dentro de una partición."""

import numpy as np
import pandas as pd

from contracts.population import GROUP_SAMPLERS
from shared.schema import PERIOD


def clients(keys):
    return keys["ID"].str.split("#", n=1).str[0]


def stable_order(keys):
    return keys.reset_index(drop=True).sort_values([PERIOD, "ID"]).index.to_numpy()


def stratified(strata, size, rng):
    """Asignación proporcional por restos mayores con desempate aleatorio."""
    codes, levels = pd.factorize(strata, sort=True)
    counts = np.bincount(codes)
    expected = counts * size / len(codes)
    quotas = np.floor(expected).astype(int)
    priority = np.lexsort((rng.random(len(levels)), quotas - expected))
    quotas[priority[:size - quotas.sum()]] += 1
    order = np.lexsort((rng.random(len(codes)), codes))
    starts = np.cumsum(counts) - counts
    return order[np.arange(len(order)) - starts[codes[order]] < quotas[codes[order]]]


class Sampler:
    def __init__(self, config):
        self.config = config

    def positions(self, keys, y):
        if not len(keys) or not keys.index.equals(y.index):
            raise ValueError("Población vacía o desalineada.")
        name = self.config["strategy"]
        if name == "full":
            return np.arange(len(keys))
        rng = np.random.default_rng(self.config["seed"])
        grouped = name in GROUP_SAMPLERS
        if grouped:
            client = clients(keys)
            units = y.groupby(client, sort=True).agg(["size", "sum"])
            count = len(units)
        else:
            order = stable_order(keys)
            count = len(order)
        size = round(count * self.config["fraction"])
        if not size:
            raise ValueError("La fracción produce una muestra vacía.")
        if name == "stratified_grouped":
            # Clientes con la misma cantidad de filas y positivos comparten estrato.
            chosen = stratified(pd.MultiIndex.from_frame(units), size, rng)
        elif name == "stratified":
            chosen = stratified(y.iloc[order], size, rng)
        else:
            chosen = rng.choice(count, size, replace=False)
        if grouped:
            return np.flatnonzero(client.isin(units.index[chosen]))
        return np.sort(order[chosen])
