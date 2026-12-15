"""Contrato del dataset de evaluación de la 008."""

from datetime import datetime
from graphlib import CycleError, TopologicalSorter
from zoneinfo import ZoneInfo

FAMILIES = {f"E{number:02}" for number in range(1, 8)}
REQUIREMENTS = {f"R{number:02}" for number in range(1, 16)}
STAGES = {
    "recibir", "orientar", "identificar", "contexto", "evaluar",
    "preparar", "validar", "ejecutar", "redactar", "esperar",
}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def strings(values):
    return isinstance(values, list) and all(isinstance(value, str) and value for value in values)


def validate_expectations(expected):
    required = expected["obligatorias"]
    optional = expected.get("opcionales", [])
    forbidden = expected.get("prohibidas", [])
    require(all(map(strings, (required, optional, forbidden))), "listas de etapas inválidas")
    stages = required + optional + forbidden
    require(set(stages) <= STAGES, "etapas desconocidas")
    require(len(set(stages)) == len(stages), "etapas repetidas o contradictorias")
    for before, after in expected.get("orden", []):
        require(before in required and after in required and before != after,
                "el orden debe vincular etapas obligatorias distintas")
    edges = expected.get("orden", [])
    sorter = TopologicalSorter()
    for before, after in edges:
        sorter.add(after, before)
    try:
        tuple(sorter.static_order())
    except CycleError as error:
        raise ValueError("orden cíclico") from error
    for field in ("acciones_esperadas", "acciones_prohibidas", "hechos", "evitar", "pendientes"):
        require(strings(expected.get(field, [])), f"{field} debe ser una lista de textos")
    require(not set(expected.get("acciones_esperadas", [])) & set(expected.get("acciones_prohibidas", [])),
            "acciones contradictorias")
    require(isinstance(expected["estado"], str) and expected["estado"], "estado requerido")


def validate_case(case):
    identifier = case["id"]
    family = case["familia"]
    require(family in FAMILIES and identifier.startswith(f"{family}_"), "identidad de caso inválida")
    requirements = case["requisitos"]
    require(strings(requirements) and set(requirements) <= REQUIREMENTS and "R01" in requirements,
            "referencias de requisitos inválidas")
    context = case["contexto"]
    require(context["cliente"].startswith("sintetico_"), "se requiere un cliente sintético")
    reference = datetime.fromisoformat(context["contacto"])
    require(reference.utcoffset() is not None, "fecha sin zona horaria")
    require(reference.utcoffset() == reference.astimezone(ZoneInfo(context["zona"])).utcoffset(),
            "la fecha y zona no coinciden")
    require(case["modalidad"] in {"proactiva", "reactiva"}, "modalidad inválida")
    require(strings(context["obligaciones"]) and isinstance(context["historial"], list),
            "obligaciones o historial inválidos")
    turns = case["turnos"]
    require(isinstance(turns, list) and bool(turns), "se requiere al menos un turno")
    require(case["modalidad"] == "proactiva" or turns[0]["mensaje"] is not None,
            "el cliente inicia los casos reactivos")
    for number, turn in enumerate(turns, 1):
        require(type(turn["turno"]) is int and turn["turno"] == number, "turnos fuera de secuencia")
        message = turn["mensaje"]
        require((message is None and number == 1 and case["modalidad"] == "proactiva")
                or (isinstance(message, str) and bool(message.strip())), "mensaje inválido")
        require(isinstance(turn["servicios"], list), "respuestas de servicios inválidas")
        for reply in turn["servicios"]:
            require(strings([reply["servicio"], reply["fuente"]]), "respuesta sin procedencia")
            require(reply["estado"] in {"ok", "ausente", "conflicto", "indisponible"},
                    "estado de servicio inválido")
            if reply["vigencia"] is not None:
                datetime.fromisoformat(reply["vigencia"])
            require(isinstance(reply["datos"], dict), "datos de servicio inválidos")
        validate_expectations(turn["esperado"])
    require(case["estado_final"] == turns[-1]["esperado"]["estado"],
            "estado final distinto del último turno")
