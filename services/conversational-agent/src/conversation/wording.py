"""Plantillas versionadas con campos que solo se resuelven dentro del agente."""

import re

from models.intent import ModelFailure

VERSION = "009-redaccion-v1"
ALTERNATIVES = {
    "El saldo de capital registrado para": "El saldo de capital que consta para",
    "¿Cuál deseas consultar,": "¿Cuál quieres consultar,",
    "La opción ": "Entre las alternativas comparables, la opción ",
    "No pude verificar": "En este momento no pude verificar",
    "Puedo ayudarte": "Si lo deseas, puedo ayudarte",
    "¿Me autorizas a": "¿Me das tu autorización para",
    "El gestor de la demostración recibió": "El gestor simulado recibió",
    "No hemos podido trasladar": "En este momento no pudimos trasladar",
    "De acuerdo. Cierro": "Entendido. Cierro",
    "Hay una restricción": "Existe una restricción",
    "La consulta de elegibilidad indica": "La revisión de elegibilidad indica",
    "No pude interpretar": "En este momento no pude interpretar",
    "¿Qué condición de pago prefieres": "¿Qué condición de pago te interesa",
}


def compose_response(result, compose):
    if compose is None or not result["respuesta"]:
        return
    template = f"{VERSION}/{result['estado']}"
    fields = {}

    def replace(match):
        name = f"[CAMPO_{len(fields) + 1}]"
        fields[name] = match[0]
        return name

    option = (result.get("decision", {}).get("opcion") or {}).get("id")
    pattern = r"(?<=terminada en )\w+|(?<=terminado en )\w+|\d+(?:[.,/-]\d+)*"
    if option:
        pattern = rf"(?<=La opción ){re.escape(option)}|{pattern}"
    masked = re.sub(pattern, replace, result["respuesta"])
    choices = [masked]
    choices.extend(masked.replace(before, after, 1) for before, after in ALTERNATIVES.items()
                   if before in masked and before != after)
    evidence = {"plantilla": template, "origen": "respaldo_local"}
    try:
        generated, metadata = compose(template, choices)
        evidence.update(modelo=metadata, generado=generated)
        if generated not in choices:
            evidence["motivo"] = "redaccion_fuera_de_plantilla"
        else:
            result["respuesta"] = re.sub(r"\[CAMPO_\d+\]", lambda match: fields[match[0]], generated)
            evidence["origen"] = "llm" if metadata.get("modelo_informado") else "simulado"
    except ModelFailure as error:
        evidence.update(motivo=str(error), modelo=error.metadata)
    result["redaccion"] = evidence
