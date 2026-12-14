"""Asignación temporal y selección compartida por las recetas de una ejecución."""

import hashlib
from copy import deepcopy
from dataclasses import dataclass

import numpy as np
import pandas as pd

from catalog.datasets import Dataset
from contracts.population import default_profile, validate_profile
from pipelines.cache import digest
from preparation.datasets import SPLITS
from sampling.folds import CrossValidator
from sampling.selection import Sampler, clients
from shared.schema import PERIOD

SELECTOR_VERSION = "v1"


def key_digest(keys):
    # El orden forma parte de la huella. Las claves individuales nunca se publican.
    sha = hashlib.sha256()
    for month, identifier in keys[[PERIOD, "ID"]].itertuples(index=False, name=None):
        block = (month + identifier).encode()
        sha.update(len(block).to_bytes(8, "big"))
        sha.update(block)
    return sha.hexdigest()


def take(data, positions):
    return tuple(part.iloc[positions].reset_index(drop=True) for part in data)


def population_counts(data):
    X, y, keys = data
    view = pd.DataFrame({"client": clients(keys), "positive": y,
                         "observed": X["meses_pago_observado_6m"].gt(0)})

    def counts(frame):
        n = len(frame)
        positives = int(frame.positive.sum())
        return dict(rows=n, clients=int(frame.client.nunique()), ones=positives,
                    zeros=n - positives, rate=positives / n if n else None,
                    observed=int(frame.observed.sum()))

    return counts(view), {month: counts(block) for month, block in view.groupby(keys[PERIOD])}


def contrast(base, sample):
    return dict(before=base, after=sample, row_fraction=sample["rows"] / base["rows"],
                client_fraction=sample["clients"] / base["clients"],
                rate_change=sample["rate"] - base["rate"] if sample["rows"] else None)


def summary(before, after):
    base, months = population_counts(before)
    selected, selected_months = ((base, months) if before is after else population_counts(after))
    stats = contrast(base, selected)
    stats["sha256"] = key_digest(after[2])
    empty = dict(rows=0, clients=0, ones=0, zeros=0, rate=None, observed=0)
    stats["months"] = {month: contrast(counts, selected_months.get(month, empty))
                       for month, counts in months.items()}
    return stats


class DataSplitter:
    def __init__(self, dataset):
        self.dataset = dataset
        self.loaded = {}

    def select(self, months):
        parts = []
        for role in ("train", "validation"):
            if set(months).isdisjoint(SPLITS[role]):
                continue
            if role not in self.loaded:
                self.loaded[role] = self.dataset.read(role)
            data = self.loaded[role]
            keep = data[2][PERIOD].isin(months)
            parts.append(data if keep.all() else take(data, np.flatnonzero(keep)))
        if not parts:
            raise ValueError("No hay meses de desarrollo.")
        if len(parts) == 1:
            return parts[0]
        return tuple(pd.concat(items, ignore_index=True) for items in zip(*parts))


@dataclass
class Population:
    dataset: Dataset
    profile: dict
    train: tuple[pd.DataFrame, pd.Series, pd.DataFrame]
    validation: tuple[pd.DataFrame, pd.Series, pd.DataFrame] | None
    folds: list[tuple[np.ndarray, np.ndarray]]
    info: dict

    @property
    def internal(self):
        return self.profile["cross_validation"]["strategy"] != "none"

    @property
    def persistent(self):
        return (not self.internal and self.profile["split"] == SPLITS and
                all(option["strategy"] == "full" for option in self.profile["sampling"].values()))

    def pairs(self):
        if not self.internal:
            yield self.train, self.validation
        for fit, valid in self.folds:
            yield take(self.train, fit), take(self.train, valid)


def select(dataset, profile=None):
    cfg = validate_profile(default_profile(dataset.name) if profile is None else deepcopy(profile), dataset.name)
    splitter = DataSplitter(dataset)
    cv = cfg["cross_validation"]
    info = dict(selector=SELECTOR_VERSION, version=dataset.directory.name, profile=cfg, folds=[])

    def sample(role):
        source = splitter.select(cfg["split"][role])
        sampler = Sampler(cfg["sampling"][role])
        positions = sampler.positions(source[2], source[1])
        result = source if len(positions) == len(source[1]) else take(source, positions)
        info[role] = summary(source, result)
        return result

    train = sample("train")
    validation = sample("validation") if cv["strategy"] == "none" else None
    folds = list(CrossValidator(cv).split(train[2], train[1]))
    result = Population(dataset, cfg, train, validation, folds, info)
    for number, (fit, valid) in enumerate(result.pairs(), 1):
        if set(fit[1]) != {0, 1} or set(valid[1]) != {0, 1}:
            raise ValueError(f"División {number}: se requieren ambas clases en ajuste y evaluación.")
        if result.internal:
            info["folds"].append(dict(fold=number, train=summary(fit, fit), validation=summary(valid, valid)))
    if result.internal:
        info["train_hash"] = digest([f["train"]["sha256"] for f in info["folds"]])
        info["evaluation_hash"] = digest([f["validation"]["sha256"] for f in info["folds"]])
    else:
        info["train_hash"] = info["train"]["sha256"]
        info["evaluation_hash"] = info["validation"]["sha256"]
    info["protocol"] = digest([SELECTOR_VERSION, cv, cfg["split"]["validation"] if validation else None])
    return result
