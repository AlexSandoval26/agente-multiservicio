"""Mensajes del protocolo local. Los hechos provienen de datos verificados."""

TEXT = {
    "sin_obligaciones": "No hay obligaciones disponibles para esta consulta.",
    "saldo_no_disponible": "El saldo de esa obligación no está disponible.",
    "modelo_no_disponible": "No pude interpretar tu mensaje en este momento. Puedes intentarlo de nuevo.",
    "solicitud_fuera_de_alcance": "Puedo ayudarte a consultar tu saldo o revisar opciones de pago.",
    "sondeo_rechazado": "De acuerdo. Cierro esta gestión.",
    "espera_autorizacion": "Un gestor puede revisar qué opciones de pago están disponibles. ¿Autorizas que traslade esta conversación a un gestor? Responde «Sí autorizo» o «No gracias».",
    "espera_aclaracion_sondeo": "¿Autorizas que traslade esta conversación a un gestor? Puedes responder «Sí autorizo» o «No gracias».",
    "traslado_pendiente": "Solicitaré la revisión de un gestor.",
    "espera_preferencia": "¿Qué condición de pago prefieres para comparar las opciones disponibles?",
    "elegibilidad_sin_verificar": "No pude verificar una opción de pago vigente para esta obligación.",
}
RESTRICTIONS = {
    "opcion_reciente": "Hay una restricción por una opción aplicada recientemente.",
    "sin_elegibilidad": "La consulta de elegibilidad indica que no hay opciones autorizadas.",
}


def render(state):
    status = state["status"]
    if status == "espera_obligacion":
        suffixes = state.get("suffixes", {})
        labels = []
        for index, reference in enumerate(state["choices"], 1):
            suffix = suffixes.get(reference)
            labels.append(f"obligación {index} (terminada en {suffix})" if suffix else f"tarjeta {index}")
        options = " o ".join(labels)
        return f"¿Cuál deseas consultar, {options}?"
    if status == "saldo_informado":
        balance = state["balance"]
        number = state["choices"].index(balance["obligacion"]) + 1
        if balance.get("historico"):
            return (f"El saldo de capital registrado para la obligación {number} al {balance['corte']} "
                    f"es {balance['importe']}. Es un dato histórico.")
        return f"El saldo de la tarjeta {number} es {balance['importe']} {balance['moneda']} al {balance['corte']}."
    if status == "propuesto":
        option = state["decision"]["opcion"]
        return (f"La opción {option['id']} tiene la cuota más baja de las opciones vigentes comparables: "
                f"{option['cuota']} {option['moneda']}.")
    if status == "restriccion_explicada":
        return RESTRICTIONS[state["decision"]["motivo"]]
    return TEXT[status]
