"""Grafo de un turno de consulta de saldo."""

from datetime import UTC, datetime
import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from models.intent import Intent, ModelFailure, local_interpret
from adapters.mcp_accounts import ContextUnavailable
from conversation.messages import render
from conversation.policy import decide_eligibility


class TurnState(TypedDict, total=False):
    conversation: str
    execution: str
    turn: int
    customer: str
    message: str
    choices: list[str]
    suffixes: dict[str, str | None]
    selected: str | None
    events: list[dict]
    intent: Intent
    model: dict
    status: str
    balance: dict
    response: str
    decision: dict
    mode: str
    consent_requested: bool
    eligibility: dict
    history: list[dict]


def build_flow(accounts, interpret, *, require_model=False):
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
            action = update.pop("event_action", None)
            if action:
                event["accion"] = action
            if error:
                event["motivo"] = error
            update["events"] = [*state["events"], event]
            return update

        return run

    def orient(state):
        sondeo = state.get("mode") == "sondeo"
        mode = "sondeo_con_autorizacion" if sondeo and state.get("consent_requested") else state.get("mode")
        try:
            intent, metadata = interpret(state["message"], state["choices"], state["selected"],
                                         history=state.get("history", ()), mode=mode)
        except ModelFailure as failure:
            if require_model or sondeo:
                return {"status": "modelo_no_disponible", "model": failure.metadata, "error": str(failure)}
            local, _ = local_interpret(state["message"], state["choices"], state["selected"])
            if local.accion not in {"consultar_saldo", "seleccionar", "negociar", "menor_cuota"}:
                return {"status": "modelo_no_disponible", "model": failure.metadata, "error": str(failure)}
            intent, metadata = local, {**failure.metadata, "respaldo_local": True}
        if sondeo:
            if intent.accion == "aceptar_traslado":
                negated = re.search(r"\b(?:no|nunca|jamás)\b", state["message"], re.I)
                if negated:
                    return {"status": "espera_aclaracion_sondeo", "model": metadata}
                status = "traslado_pendiente" if state.get("consent_requested") else "espera_autorizacion"
                return {"status": status, "model": metadata}
            if intent.accion in {"interes", "rechazar", "otra"}:
                status = {"interes": "espera_autorizacion", "rechazar": "sondeo_rechazado",
                          "otra": "espera_aclaracion_sondeo"}[intent.accion]
                return {"status": status, "model": metadata}
        if intent.accion in {"otra", "interes", "aceptar_traslado", "rechazar"}:
            return {"status": "solicitud_fuera_de_alcance", "model": metadata}
        mode = state.get("mode")
        if intent.accion in {"negociar", "menor_cuota"}:
            mode = "negociar"
        elif intent.accion == "consultar_saldo":
            mode = "saldo"
        return {"intent": intent, "model": metadata, "mode": mode or "saldo"}

    def identify(state):
        try:
            available = accounts.list_accounts(state["customer"])
        except ContextUnavailable:
            return {"status": "saldo_no_disponible", "error": "contexto_indisponible"}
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
            "choices": choices, "suffixes": available, "selected": selected, "status": status,
            "evidence": [f"obligaciones_disponibles:{len(choices)}"],
        }

    def get_balance(state):
        if state["mode"] == "negociar":
            eligibility = accounts.eligibility(state["customer"], state["selected"])
            return {"eligibility": eligibility, "evidence": [eligibility.get("evidencia") or "sin_evidencia"]}
        try:
            balance = accounts.balance(state["customer"], state["selected"])
        except ContextUnavailable:
            return {"status": "saldo_no_disponible", "error": "contexto_indisponible"}
        if not balance:
            return {"status": "saldo_no_disponible", "evidence": ["saldo_sintetico:ausente"]}
        return {"status": "saldo_informado", "balance": balance, "evidence": [balance["evidencia"]]}

    def assess(state):
        status, decision = decide_eligibility(state["eligibility"], state["intent"].accion == "menor_cuota")
        return {"status": status, "decision": decision,
                "evidence": [decision["evidencia"] or "elegibilidad_sin_verificar"]}

    def prepare(state):
        return {"response": render(state)}

    def validate(state):
        valid = state["response"] == render(state)
        if state["status"] == "saldo_informado":
            valid = valid and state["balance"]["obligacion"] == state["selected"]
        if not valid:
            return {"status": "saldo_no_disponible", "response": "No pude verificar la respuesta.",
                    "error": "respuesta_sin_respaldo"}
        if state.get("decision"):
            return {"event_action": state["decision"]["accion"],
                    "evidence": [state["decision"]["evidencia"] or "elegibilidad_sin_verificar"]}
        return {}

    graph = StateGraph(TurnState)
    for name, step in (
        ("recibir", lambda state: {}), ("orientar", orient), ("identificar", identify),
        ("contexto", get_balance), ("evaluar", assess), ("preparar", prepare), ("validar", validate),
        ("esperar", lambda state: {}),
    ):
        graph.add_node(name, stage(name, step))
    graph.add_edge(START, "recibir")
    graph.add_edge("recibir", "orientar")
    graph.add_conditional_edges("orientar", lambda state: "preparar" if state.get("status") else "identificar",
                                ["preparar", "identificar"])
    graph.add_conditional_edges("identificar", lambda state: "contexto" if state["status"] == "consultar" else "preparar",
                                ["contexto", "preparar"])
    graph.add_conditional_edges("contexto", lambda state: "evaluar" if state["mode"] == "negociar" else "preparar",
                                ["evaluar", "preparar"])
    graph.add_edge("evaluar", "preparar")
    graph.add_edge("preparar", "validar")
    graph.add_edge("validar", "esperar")
    graph.add_edge("esperar", END)
    return graph.compile()
