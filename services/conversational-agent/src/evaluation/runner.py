"""Ejecuta casos y compara eventos, decisiones y el texto entregado."""

from conversation.messages import render
from evaluation.trajectory import compare_turn


def verify_answer(case, turn, result):
    expected = turn["esperado"]
    status = expected["estado"]
    choices = case["contexto"]["obligaciones"]
    services = {reply["servicio"]: reply for reply in turn["servicios"]}
    state = {"status": status, "choices": choices}
    facts_match = True
    if status == "saldo_informado":
        reply = services["saldo"]
        balance = {**reply["datos"], "corte": reply["vigencia"][:10]}
        state["balance"] = balance
        observed = result.get("saldo", {})
        facts_match = all(observed.get(key) == value for key, value in balance.items())
    if status == "restriccion_explicada":
        state["decision"] = {"motivo": services["elegibilidad"]["datos"]["motivo"]}
        facts_match = result.get("decision", {}).get("motivo") == state["decision"]["motivo"]
    if status == "propuesto":
        terms = services["simulacion"]["datos"]
        option = expected["opcion"]
        state["decision"] = {"opcion": {"id": option, "cuota": terms["cuotas"][option], "moneda": terms["moneda"]}}
        facts_match = result.get("decision", {}).get("opcion") == state["decision"]["opcion"]
    expected_text = render(state)
    return [
        {"criterio": "datos_decision", "cumple": facts_match},
        {"criterio": "mensaje_entregado", "cumple": result["respuesta"] == expected_text,
         "esperado": expected_text, "observado": result["respuesta"]},
    ]


def evaluate(store, case, *, require_model=False):
    session = store.start()
    reports = []
    for turn in case["turnos"]:
        identifier = str(turn["turno"])
        result = store.turn(session, identifier, turn["mensaje"])
        events = store.events(session, identifier)
        criteria = compare_turn(turn, events, result["estado"])
        criteria.extend(verify_answer(case, turn, result))
        if require_model:
            model = result.get("modelo", {})
            eligible = bool(model.get("modelo_informado") and model.get("json_valido") is True
                            and not model.get("respaldo_local"))
            criteria.append({"criterio": "inferencia_real", "cumple": eligible, "observado": model})
        reports.append({"resultado": result, "eventos": events, "criterios": criteria})
    return {
        "caso": case["id"], "version": case["version"], "turnos": reports,
        "requiere_modelo_real": require_model,
        "cumple": all(criterion["cumple"] for report in reports for criterion in report["criterios"]),
    }
