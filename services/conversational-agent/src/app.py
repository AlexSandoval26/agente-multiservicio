"""API y demostración local del primer flujo de conversación."""

import os
import sqlite3
from pathlib import Path
from uuid import uuid4

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints
from typing import Annotated

from adapters.mcp_accounts import MCPAccounts
from adapters.synthetic import DEFAULT_CASE_ID, SERVICE, SUPPORTED_CASES, SyntheticAccounts, evaluation_case
from conversation.flow import build_flow
from conversation.store import Conversations, TurnConflict
from models.intent import Intent, openrouter

DEFAULT_DB = SERVICE.parents[1] / "reports/008-agente-conversacional/conversaciones.sqlite"


class Message(BaseModel):
    id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    mensaje: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def create_store(path, interpret, *, case=None, accounts=None):
    if accounts is None:
        accounts = SyntheticAccounts(case)
    return Conversations(path, accounts, build_flow(accounts, interpret))


class Opening(BaseModel):
    id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


def create_app(store, *, demo=False, scenarios=None, proactive=None, cutoff=0.7):
    api = FastAPI(title="Gestión de cobranza")
    scenarios = scenarios or {}

    @api.post("/escenarios/{case}/conversaciones", status_code=201)
    def start_case(case: str):
        selected = scenarios.get(case)
        if selected is None:
            raise HTTPException(404, "Escenario no disponible")
        return {"conversacion": selected.start()}

    @api.post("/conversaciones/proactivas", status_code=201)
    def start_proactive(opening: Opening):
        if proactive is None:
            raise HTTPException(503, "Demostración proactiva no configurada")
        try:
            return proactive.open_proactive(opening.id, cutoff)
        except sqlite3.OperationalError:
            raise HTTPException(503, "El servicio de conversación no está disponible") from None

    @api.post("/revisiones/proactivas", status_code=201)
    def review_proactive(review: Opening):
        if proactive is None:
            raise HTTPException(503, "Demostración proactiva no configurada")
        try:
            return proactive.review_proactive(review.id, cutoff)
        except sqlite3.OperationalError:
            raise HTTPException(503, "El servicio de conversación no está disponible") from None

    @api.post("/conversaciones", status_code=201)
    def start():
        return {"conversacion": store.start()}

    @api.post("/conversaciones/{session}/turnos")
    def turn(session: str, message: Message):
        try:
            candidates = [store, *scenarios.values()]
            if proactive is not None:
                candidates.append(proactive)
            for candidate in candidates:
                if candidate.owns(session):
                    return candidate.turn(session, message.id, message.mensaje)
            raise KeyError(session)
        except KeyError:
            raise HTTPException(404, "Conversación no encontrada") from None
        except TurnConflict as error:
            raise HTTPException(409, str(error)) from None
        except sqlite3.OperationalError:
            raise HTTPException(503, "El servicio de conversación no está disponible") from None

    if not demo:
        return api

    import gradio as gr

    async def call(path, payload=None):
        transport = httpx.ASGITransport(app=api)
        async with httpx.AsyncClient(transport=transport, base_url="http://agent.local") as client:
            response = await client.post(path, json=payload)
            response.raise_for_status()
            return response.json()

    async def start_demo():
        result = await call("/conversaciones")
        return result["conversacion"], [], gr.update(value="", interactive=True), gr.update(interactive=True)

    async def start_case_demo(case):
        result = await call(f"/escenarios/{case}/conversaciones")
        return result["conversacion"], [], gr.update(value="", interactive=True), gr.update(interactive=True)

    async def start_proactive_demo():
        result = await call("/conversaciones/proactivas", {"id": uuid4().hex})
        history = [{"role": "assistant", "content": result["respuesta"]}] if result["respuesta"] else []
        status = "El agente abrió el sondeo." if history else "El agente se abstuvo. Puedes iniciar una consulta."
        return result["conversacion"], history, gr.update(value="", interactive=True), status, gr.update(interactive=True)

    async def send_demo(message, history, session):
        if not message.strip():
            return gr.update(value=""), history, session, gr.update()
        if session is None:
            result = await call("/conversaciones")
            session = result["conversacion"]
        try:
            result = await call(f"/conversaciones/{session}/turnos", {"id": uuid4().hex, "mensaje": message})
        except httpx.HTTPStatusError as error:
            if error.response.status_code == 409:
                raise gr.Error("Esta gestión está cerrada. Puedes iniciar otra conversación.") from None
            raise gr.Error("No se pudo enviar el mensaje.") from None
        active = not result.get("sesion_cerrada", result["estado"] in {"transferencia_recibida", "sondeo_rechazado"})
        return (gr.update(value="", interactive=active),
                [*history, {"role": "user", "content": message}, {"role": "assistant", "content": result["respuesta"]}],
                session, gr.update(interactive=active))

    with gr.Blocks(title="Gestión de cobranza", analytics_enabled=False) as interface:
        gr.Markdown("# Gestión de cobranza\nDemostración con datos sintéticos.")
        session = gr.State()
        reset = gr.Button("Nueva conversación")
        chat = gr.Chatbot(label="Conversación")
        message = gr.Textbox(label="Mensaje", placeholder="¿Cuánto debo en mi tarjeta?")
        send = gr.Button("Enviar", variant="primary")
        reset.click(start_demo, outputs=[session, chat, message, send], api_name="nueva_conversacion")
        if scenarios:
            case = gr.Dropdown(choices=list(scenarios), value=next(iter(scenarios)), label="Caso reactivo")
            gr.Button("Iniciar caso").click(start_case_demo, [case], [session, chat, message, send])
        if proactive is not None:
            status = gr.Markdown("")
            gr.Button("Evaluar sondeo proactivo").click(
                start_proactive_demo, outputs=[session, chat, message, status, send], api_name="sondeo_proactivo",
            )
        for trigger, name in ((send.click, "enviar"), (message.submit, "enviar_mensaje")):
            trigger(send_demo, [message, chat, session], [message, chat, session, send], api_name=name)
    return gr.mount_gradio_app(api, interface, path="/demo", show_error=False)


def demo_interpret(message, choices, selected):
    """Clasificador local para demostrar las rutas sin depender de la cuota del proveedor."""
    text = message.casefold().strip().strip("¿?¡!. ")
    positions = {"primera": 1, "segunda": 2, "tercera": 3}
    words = set(text.split())
    position = next((value for word, value in positions.items() if word in words), None)
    action = "otra"
    if text in {"sí", "si", "acepto", "sí autorizo", "autorizo"}:
        action = "aceptar_traslado"
    elif text in {"no", "no gracias", "no me interesa"}:
        action = "rechazar"
    elif position:
        action = "seleccionar"
    elif "cuota más baja" in text or "menor cuota" in text:
        action = "menor_cuota"
    elif {"negociar", "opciones", "acuerdo", "opción", "alternativas"} & words:
        action = "negociar"
    elif {"saldo", "debo", "deuda"} & words:
        action = "consultar_saldo"
    return Intent(accion=action, posicion=position), {"modelo_solicitado": "simulado"}


def app():
    path = Path(os.environ.get("AGENT_DB", DEFAULT_DB))
    interpret = demo_interpret if os.environ.get("AGENT_DEMO_MODEL") == "simulado" else openrouter()
    scenarios = {case: create_store(path.with_name(f"{path.stem}-{case}.sqlite"), interpret, case=evaluation_case(case))
                 for case in SUPPORTED_CASES if case != DEFAULT_CASE_ID}
    url = os.environ.get("AGENT_DEMO_MCP")
    proactive = None
    if url:
        accounts = MCPAccounts(url, "sintetico_sondeo", os.environ.get("AGENT_DEMO_DATE", "2024-01-15"))
        proactive = create_store(path.with_name(f"{path.stem}-proactivo.sqlite"), interpret, accounts=accounts)
    cutoff = float(os.environ.get("AGENT_DEMO_CUTOFF", "0.7"))
    if not 0 <= cutoff <= 1:
        raise ValueError("El corte de sondeo sintético debe pertenecer a [0,1].")
    return create_app(create_store(path, interpret), demo=True, scenarios=scenarios, proactive=proactive, cutoff=cutoff)
