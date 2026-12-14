"""Grafo de un turno de consulta de saldo."""

from datetime import UTC, datetime
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from models.intent import Intent, ModelFailure


class TurnState(TypedDict, total=False):
    conversation: str
    execution: str
    turn: int
    customer: str
    message: str
    choices: list[str]
    selected: str | None
    events: list[dict]
    intent: Intent
    model: dict
    status: str
    balance: dict
    response: str


def build_flow(accounts, interpret):
    def stage(name, step):
        def run(state):
            update = step(state)
            evidence = update.pop("evidence", [f"turno:{state['turn']}:{name}"])
            error = update.pop("error", None)
            event = {
                "conversacion": state["conversation"], "ejecucion": state["execution"],
                "turno": state["turn"], "etapa": name, "intento": 1,
                "fecha": datetime.now(UTC).isoformat(),
                "estado": "fallida" if error else ("en_espera" if name == "esperar" else "completada"),
                "evidencia": evidence,
            }
            if error:
                event["motivo"] = error
            update["events"] = [*state["events"], event]
            return update

        return run

    def orient(state):
        try:
            intent, metadata = interpret(state["message"], state["choices"], state["selected"])
        except ModelFailure as failure:
            return {"status": "modelo_no_disponible", "model": failure.metadata, "error": str(failure)}
        if intent.accion == "otra":
            return {"status": "solicitud_fuera_de_alcance", "model": metadata}
        return {"intent": intent, "model": metadata}

    def identify(state):
        available = accounts.list_accounts(state["customer"])
        choices = [ref for ref in state["choices"] if ref in available] or list(available)
        position = state["intent"].posicion
        selected = state["selected"] if state["selected"] in choices else None
        if position is not None:
            selected = choices[position - 1] if 1 <= position <= len(choices) else None
        elif state["intent"].accion == "seleccionar":
            selected = None
        elif len(choices) == 1:
            selected = choices[0]
        status = "consultar" if selected else ("espera_obligacion" if choices else "sin_obligaciones")
        return {
            "choices": choices, "selected": selected, "status": status,
            "evidence": [f"listado_sintetico:{len(choices)}"],
        }

    def get_balance(state):
        balance = accounts.balance(state["customer"], state["selected"])
        if not balance:
            return {"status": "saldo_no_disponible", "evidence": ["saldo_sintetico:ausente"]}
        return {"status": "saldo_informado", "balance": balance, "evidence": [balance["evidencia"]]}

    def prepare(state):
        status = state["status"]
        if status == "espera_obligacion":
            options = " o ".join(f"tarjeta {index}" for index, _ in enumerate(state["choices"], 1))
            response = f"¿Cuál deseas consultar, {options}?"
        elif status == "saldo_informado":
            return {"response": balance_text(state)}
        else:
            response = {
                "sin_obligaciones": "No hay obligaciones disponibles para esta consulta.",
                "saldo_no_disponible": "El saldo de esa tarjeta no está disponible.",
                "modelo_no_disponible": "No pude interpretar tu mensaje en este momento. Puedes intentarlo de nuevo.",
                "solicitud_fuera_de_alcance": "En esta demostración puedo ayudarte a consultar el saldo de tus tarjetas.",
            }[status]
        return {"response": response}

    def balance_text(state):
        balance = state["balance"]
        number = state["choices"].index(balance["obligacion"]) + 1
        return f"El saldo de la tarjeta {number} es {balance['importe']} {balance['moneda']} al {balance['corte']}."

    def validate(state):
        if state["status"] == "saldo_informado":
            valid = state["balance"]["obligacion"] == state["selected"] and state["response"] == balance_text(state)
            if not valid:
                return {
                    "status": "saldo_no_disponible", "response": "No pude verificar el saldo de esa tarjeta.",
                    "error": "respuesta_sin_respaldo",
                }
        return {}

    graph = StateGraph(TurnState)
    for name, step in (
        ("recibir", lambda state: {}), ("orientar", orient), ("identificar", identify),
        ("contexto", get_balance), ("preparar", prepare), ("validar", validate),
        ("esperar", lambda state: {}),
    ):
        graph.add_node(name, stage(name, step))
    graph.add_edge(START, "recibir")
    graph.add_edge("recibir", "orientar")
    graph.add_conditional_edges("orientar", lambda state: "preparar" if state.get("status") else "identificar",
                                ["preparar", "identificar"])
    graph.add_conditional_edges("identificar", lambda state: "contexto" if state["status"] == "consultar" else "preparar",
                                ["contexto", "preparar"])
    graph.add_edge("contexto", "preparar")
    graph.add_edge("preparar", "validar")
    graph.add_edge("validar", "esperar")
    graph.add_edge("esperar", END)
    return graph.compile()
