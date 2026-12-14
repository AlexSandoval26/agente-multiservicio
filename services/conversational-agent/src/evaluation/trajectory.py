"""Compara eventos observados con las expectativas de un turno."""

from datetime import datetime

from evaluation.contracts import STAGES, strings


def compare_turn(turn, events, state):
    expected = turn["esperado"]
    results = []

    def check(criterion, passed, observed):
        results.append({"criterio": criterion, "cumple": passed, "observado": observed})

    completed = []
    actions = []
    visited = []
    identities = set()
    for event in events:
        fields = {"conversacion", "ejecucion", "turno", "etapa", "intento", "fecha", "estado", "evidencia"}
        valid = (
            fields <= event.keys()
            and strings([event["conversacion"], event["ejecucion"], event["fecha"]])
            and event["turno"] == turn["turno"]
            and event["etapa"] in STAGES
            and type(event["intento"]) is int and event["intento"] > 0
            and event["estado"] in {"iniciada", "completada", "en_espera", "fallida"}
            and strings(event["evidencia"])
            and ("accion" not in event or strings([event["accion"]]))
        )
        if valid:
            try:
                valid = datetime.fromisoformat(event["fecha"]).utcoffset() is not None
            except ValueError:
                valid = False
        check("contrato_evento", valid, event)
        if not valid:
            continue
        identities.add((event["conversacion"], event["ejecucion"]))
        visited.append(event["etapa"])
        if event.get("accion"):
            actions.append(event["accion"])
        if event["estado"] in {"completada", "en_espera"}:
            check("evidencia_etapa", bool(event["evidencia"]), event)
            if event["evidencia"]:
                completed.append(event["etapa"])

    check("misma_ejecucion", len(identities) == 1, sorted(identities))
    missing = sorted(set(expected["obligatorias"]) - set(completed))
    check("etapas_obligatorias", not missing, missing)
    forbidden = sorted(set(expected.get("prohibidas", [])) & set(visited))
    check("etapas_prohibidas", not forbidden, forbidden)
    for before, after in expected.get("orden", []):
        ordered = before in completed and after in completed and completed.index(before) < completed.index(after)
        check(f"orden:{before}:{after}", ordered, completed)
    missing_actions = sorted(set(expected.get("acciones_esperadas", [])) - set(actions))
    check("acciones_esperadas", not missing_actions, missing_actions)
    forbidden_actions = sorted(set(expected.get("acciones_prohibidas", [])) & set(actions))
    check("acciones_prohibidas", not forbidden_actions, forbidden_actions)
    check("estado_resultante", state == expected["estado"], state)
    return results
