"""Búsqueda acotada de la 005."""
import re
from itertools import product

from contracts.recipe import load
from shared.provenance import SERVICE

LIMIT = dict(references=9, tuning=12, confirmation=5)
LEVEL = dict(lightgbm="num_leaves", catboost="depth", xgboost="max_depth")


def settings():
    cfg = load(SERVICE / "optimization.toml")
    if (cfg["seed"] != 42 or cfg["budget"] != sum(LIMIT.values())
            or list(cfg["controls"]) != ["111", "124", "125"]
            or len(set(cfg["controls"].values())) != 3
            or any(not re.fullmatch("[a-f0-9]{32}", r) for r in cfg["controls"].values())
            or set(cfg["grid"]) != set(LEVEL)):
        raise ValueError("Configuración incompatible con la 005.")
    for grid in cfg["grid"].values():
        if (len(grid["complexity"]) != 2 or len(grid["trees"]) != 3
                or len(set(grid["complexity"])) != 2
                or len(set(zip(grid["trees"], grid["rates"], strict=True))) != 3
                or any(type(n) is not int or n <= 0 for n in grid["complexity"] + grid["trees"])
                or any(not 0 < rate <= 1 for rate in grid["rates"])):
            raise ValueError("Se requieren seis variantes distintas.")
    return cfg


def variants(base, cfg):
    algorithm = base["model"].split(":")[0]
    count = "iterations" if algorithm == "catboost" else "n_estimators"
    grid = cfg["grid"][algorithm]
    pairs = zip(grid["trees"], grid["rates"], strict=True)
    for level, (trees, rate) in product(grid["complexity"], pairs):
        params = {LEVEL[algorithm]: level, count: trees, "learning_rate": rate}
        name = base["recipe"].split(":")[0]
        yield dict(base, recipe=f"{name}-{level}-{trees}-{round(rate*10000)}:v1",
                   params=params, reference=base["recipe"],
                   hypothesis=f"Medir F1 y brecha al variar complejidad y aprendizaje con {params}.")
