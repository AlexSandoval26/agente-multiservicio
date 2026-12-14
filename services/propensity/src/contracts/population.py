"""Configuración de población independiente de la receta del estimador."""

from copy import deepcopy

from preparation.datasets import SPLITS

GROUP_SAMPLERS = ("grouped", "stratified_grouped")
GROUP_FOLDS = ("group_kfold", "stratified_group_kfold")


def default_profile(dataset):
    return dict(dataset=dataset, split=deepcopy(SPLITS), cross_validation={"strategy": "none"},
                sampling={role: {"strategy": "full"} for role in ("train", "validation", "test")})


def check_fields(table, expected, section):
    if not isinstance(table, dict) or set(table) != set(expected):
        raise ValueError(f"{section}: se esperan los campos {sorted(expected)}.")


def check_seed(config, section):
    if type(config["seed"]) is not int or not 0 <= config["seed"] < 2**32:
        raise ValueError(f"{section}: semilla inválida.")


def check_split(split):
    check_fields(split, SPLITS, "split")
    if split["test"] != SPLITS["test"] or split["oot"] != SPLITS["oot"]:
        raise ValueError("Prueba e inferencia tienen periodos reservados.")
    allowed = SPLITS["train"] + SPLITS["validation"]
    for role in ("train", "validation"):
        months = split[role]
        if not isinstance(months, list) or not months or any(m not in allowed for m in months):
            raise ValueError(f"{role}: periodo ausente o reservado.")
    sequence = split["train"] + split["validation"]
    if sequence != sorted(set(sequence)):
        raise ValueError("Periodos repetidos, solapados o fuera de orden.")


def check_sampler(config, role):
    name = config.get("strategy") if isinstance(config, dict) else None
    if name == "full":
        return check_fields(config, {"strategy"}, role)
    if role == "test" or name not in ("random", "stratified", *GROUP_SAMPLERS):
        raise ValueError(f"{role}: estrategia de muestreo inválida.")
    fields = {"strategy", "seed", "fraction"}
    if name in GROUP_SAMPLERS:
        fields.add("group_by")
        if config.get("group_by") != "cliente":
            raise ValueError(f"{role}: se requiere agrupar por cliente.")
    check_fields(config, fields, role)
    check_seed(config, role)
    if type(config["fraction"]) not in (int, float) or not 0 < config["fraction"] <= 1:
        raise ValueError(f"{role}: fraction debe estar en (0, 1].")


def check_cv(config, months):
    name = config.get("strategy") if isinstance(config, dict) else None
    if name == "none":
        return check_fields(config, {"strategy"}, "cross_validation")
    if name not in ("kfold", "stratified_kfold", *GROUP_FOLDS, "temporal"):
        raise ValueError("Estrategia de validación interna inválida.")
    fields = {"strategy", "folds"}
    if name in GROUP_FOLDS:
        fields.add("group_by")
        if config.get("group_by") != "cliente":
            raise ValueError("La validación agrupada requiere group_by = cliente.")
    if name != "temporal":
        fields.add("seed")
    check_fields(config, fields, "cross_validation")
    if type(config["folds"]) is not int or config["folds"] < (1 if name == "temporal" else 2):
        raise ValueError("Cantidad de pliegues inválida.")
    if name == "temporal":
        if config["folds"] >= len(months):
            raise ValueError("Meses insuficientes para validación temporal.")
    else:
        check_seed(config, "cross_validation")


def validate_profile(profile, dataset):
    default = default_profile(dataset)
    check_fields(profile, default, "population")
    if profile["dataset"] != dataset:
        raise ValueError("La receta y el perfil deben usar el mismo dataset.")
    check_split(profile["split"])
    check_fields(profile["sampling"], default["sampling"], "sampling")
    for role, config in profile["sampling"].items():
        check_sampler(config, role)
    check_cv(profile["cross_validation"], profile["split"]["train"])
    return profile
