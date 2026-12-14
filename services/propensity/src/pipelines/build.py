"""Composición y procedencia de los pasos ajustados."""

import platform

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

from contracts.recipe import Recipe, WOE_KEYS
from modeling.models import estimator
from pipelines.cache import Step, digest
from shared.provenance import code_hashes
from transformations.features import make_step


def grouped(X, y, keys):
    if not X.index.equals(y.index) or not X.index.equals(keys.index):
        raise ValueError("Etiquetas y claves desalineadas.")
    groups = pd.factorize(keys["ID"].str.split("#", n=1).str[0])[0]
    index = pd.MultiIndex.from_arrays([range(len(X)), groups], names=["row", "group"])
    return X.set_axis(index), y.set_axis(index)


def build(recipe: Recipe, dataset, directory, run, *, selection=None, fold=None):
    cfg = recipe.config
    source = code_hashes("pipelines/cache.py", "pipelines/build.py", "contracts/recipe.py",
                         "transformations/features.py", "validation/feature_stats.py",
                         "catalog/datasets.py", "validation/analysis.py")
    context = dict(selection=selection, fold=fold, version=dataset.directory.name,
                   train=dataset.manifest["outputs"]["train"]["sha256"], split="train",
                   python=platform.python_version(), code=source, seed=cfg["seed"])
    branches = []
    for branch in recipe.branches:
        key = digest([context, branch.columns])
        steps = []
        for pos, name in enumerate(branch.steps):
            options = {k: cfg[k] for k in WOE_KEYS & cfg.keys()} if name == "woe:v1" else {}
            if name == "woe:v2":
                options = cfg["branches"][branch.name]["woe"]
            key = digest([key, name, options])
            steps.append((f"{pos}-{name}", Step(make_step(name, options if name == "woe:v2" else cfg), key, directory, run)))
        branches.append((branch.name, Pipeline(steps), list(branch.columns)))
    return Pipeline([("features", ColumnTransformer(branches)), ("model", estimator(cfg))])


def origins(model):
    return [dict(branch=branch, step=name, key=step.key, source=step.origin_,
                 reused=step.origin_ != step.run, columns=step.schema_)
            for branch, pipe, _ in model["features"].transformers_ if branch != "remainder"
            for name, step in pipe.steps]
