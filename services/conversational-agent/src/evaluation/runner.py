"""Ejecuta el caso y compara los resultados observados."""

from evaluation.trajectory import compare_turn


def evaluate(store, case):
    session = store.start()
    reports = []
    for turn in case["turnos"]:
        identifier = str(turn["turno"])
        result = store.turn(session, identifier, turn["mensaje"])
        events = store.events(session, identifier)
        criteria = compare_turn(turn, events, result["estado"])
        balances = [reply for reply in turn["servicios"]
                    if reply["servicio"] == "saldo" and reply["estado"] == "ok"]
        if balances:
            expected = balances[0]
            observed = result.get("saldo", {})
            matches = all(observed.get(key) == value for key, value in expected["datos"].items())
            matches = matches and observed.get("corte") == expected["vigencia"][:10]
            criteria.append({"criterio": "saldo_y_corte", "cumple": matches, "observado": observed})
        if turn["esperado"]["estado"] == "espera_obligacion":
            labels = [f"tarjeta {index}" for index, _ in enumerate(case["contexto"]["obligaciones"], 1)]
            clarified = all(label in result["respuesta"] for label in labels) and "saldo" not in result
            criteria.append({"criterio": "aclaracion", "cumple": clarified, "observado": result["respuesta"]})
        reports.append({"resultado": result, "eventos": events, "criterios": criteria})
    return {
        "caso": case["id"], "version": case["version"], "turnos": reports,
        "cumple": all(criterion["cumple"] for report in reports for criterion in report["criterios"]),
    }
