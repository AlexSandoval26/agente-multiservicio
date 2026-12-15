"""API y chat local de gestión de cobranza."""

import os
import sqlite3
from datetime import date
from pathlib import Path
from typing import Annotated
from uuid import uuid4

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints

from adapters.mcp_accounts import ContextUnavailable, MCPAccounts
from conversation.flow import build_flow
from conversation.store import Conversations, TurnConflict
from models.intent import openrouter

DEFAULT_DB = Path(__file__).resolve().parents[3] / "reports/008-agente-conversacional/agente-historico.sqlite"


class Message(BaseModel):
    id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    mensaje: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def create_store(path, interpret, *, case=None, accounts=None, require_model=False, compose=None):
    if accounts is None:
        from adapters.synthetic import SyntheticAccounts

        accounts = SyntheticAccounts(case)
    return Conversations(path, accounts, build_flow(accounts, interpret, require_model=require_model), compose=compose)


class ProfileSelection(BaseModel):
    cliente: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] | None = None


class Opening(ProfileSelection):
    id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


def create_app(store, *, demo=False, cutoff=0.7):
    api = FastAPI(title="Gestión de cobranza")
    accounts = store.accounts

    def delivered(result):
        return {key: value for key, value in result.items() if key != "redaccion"}

    def customer_for(value):
        customer = value or accounts.customer
        if not customer:
            raise HTTPException(422, "Escribe el ID enmascarado del cliente.")
        if accounts.customer is not None and customer != accounts.customer:
            raise HTTPException(404, "El ID no tiene obligaciones en el lote consultado.")
        return customer

    def run_proactive(operation, request):
        customer = customer_for(request.cliente)
        try:
            return delivered(operation(request.id, cutoff, customer))
        except ContextUnavailable:
            raise HTTPException(503, "MCP no devolvió el contexto publicado.") from None
        except KeyError:
            raise HTTPException(404, "El ID no tiene obligaciones en el lote consultado.") from None
        except TurnConflict as error:
            raise HTTPException(409, str(error)) from None
        except sqlite3.OperationalError:
            raise HTTPException(503, "El servicio de conversación no está disponible.") from None

    @api.post("/conversaciones/proactivas", status_code=201)
    def start_proactive(opening: Opening):
        return run_proactive(store.open_proactive, opening)

    @api.post("/revisiones/proactivas", status_code=201)
    def review_proactive(review: Opening):
        return run_proactive(store.review_proactive, review)

    @api.post("/conversaciones", status_code=201)
    def start(selection: ProfileSelection | None = None):
        customer = customer_for(selection.cliente if selection else None)
        try:
            if not accounts.list_accounts(customer):
                raise HTTPException(404, "El ID no tiene obligaciones en el lote consultado.")
            return {"conversacion": store.start(customer)}
        except ContextUnavailable:
            raise HTTPException(503, "MCP no devolvió el contexto publicado.") from None
        except sqlite3.OperationalError:
            raise HTTPException(503, "El servicio de conversación no está disponible.") from None

    @api.post("/conversaciones/{session}/turnos")
    def turn(session: str, message: Message):
        try:
            return delivered(store.turn(session, message.id, message.mensaje))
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

    modes = ["Reactivo", "Proactivo"]

    def chat_reset(status=""):
        return None, [], gr.update(value="", interactive=False), gr.update(interactive=False), status

    def mode_changed(mode, customer):
        return gr.update(interactive=mode in modes), gr.update(interactive=bool(mode and (customer or "").strip())), *chat_reset()

    def customer_changed(mode, customer):
        return gr.update(interactive=bool(mode and (customer or "").strip())), *chat_reset()

    async def start_demo(mode, customer):
        customer = (customer or "").strip()
        if not customer or mode not in modes:
            return chat_reset("Selecciona la modalidad y escribe el ID enmascarado del cliente.")
        try:
            if mode == "Proactivo":
                result = await call("/conversaciones/proactivas", {"id": uuid4().hex, "cliente": customer})
            else:
                result = await call("/conversaciones", {"cliente": customer})
        except httpx.HTTPStatusError as error:
            if error.response.status_code == 404:
                return chat_reset("El ID no tiene obligaciones en el lote consultado.")
            if error.response.status_code == 503:
                return chat_reset("No se pudo consultar el lote publicado. Comprueba que MCP esté en ejecución.")
            if error.response.status_code == 422:
                return chat_reset("Revisa el formato del ID del cliente.")
            raise
        if mode == "Proactivo":
            history = [{"role": "assistant", "content": result["respuesta"]}] if result["respuesta"] else []
            descriptions = {
                "elegibilidad_indisponible": "No se pudo verificar la elegibilidad. Puedes iniciar una consulta.",
                "sin_candidatas": "Ninguna obligación pasó el filtro de sondeo. Puedes iniciar una consulta.",
                "empate_sin_criterio": "La prioridad quedó pendiente de revisión. Puedes iniciar una consulta.",
            }
            status = "El agente abrió el sondeo." if history else descriptions.get(
                result.get("motivo"), "El agente se abstuvo. Puedes iniciar una consulta.",
            )
        else:
            history, status = [], "Escribe una pregunta para iniciar la conversación."
        return result["conversacion"], history, gr.update(value="", interactive=True), gr.update(interactive=True), status

    async def send_demo(message, history, session):
        if not message.strip():
            return gr.update(value=""), history, session, gr.update(), gr.update()
        if session is None:
            raise gr.Error("Primero inicia una sesión con la modalidad y el perfil elegidos.")
        try:
            result = await call(f"/conversaciones/{session}/turnos", {"id": uuid4().hex, "mensaje": message})
        except httpx.HTTPStatusError as error:
            if error.response.status_code == 409:
                raise gr.Error("Esta gestión está cerrada. Puedes iniciar otra sesión.") from None
            raise gr.Error("No se pudo enviar el mensaje.") from None
        active = not result.get("sesion_cerrada", result["estado"] in {"transferencia_recibida", "sondeo_rechazado"})
        status = "" if active else "Sesión del agente cerrada."
        return (gr.update(value="", interactive=active),
                [*history, {"role": "user", "content": message}, {"role": "assistant", "content": result["respuesta"]}],
                session, gr.update(interactive=active), status)

    with gr.Blocks(title="Gestión de cobranza", analytics_enabled=False) as interface:
        period = getattr(accounts, "day", None)
        heading = "# Gestión de cobranza"
        if period:
            heading += f"\n\nPeriodo de consulta · {period[:7]}"
        session = gr.State()
        with gr.Column(elem_id="cobranza-demo", min_width=0):
            gr.Markdown(heading, elem_id="cobranza-encabezado")
            with gr.Column(elem_classes="cobranza-panel", min_width=0):
                gr.Markdown("## Configurar sesión")
                with gr.Row():
                    mode = gr.Radio(choices=modes, label="Modalidad", elem_id="cobranza-modalidad")
                    customer = gr.Textbox(label="ID enmascarado del cliente", interactive=False)
                start_button = gr.Button("Iniciar sesión", variant="primary", interactive=False,
                                         elem_classes="cobranza-accion")
            with gr.Column(elem_classes="cobranza-panel", min_width=0):
                status = gr.Markdown("", elem_id="cobranza-estado")
                chat = gr.Chatbot(label="Conversación", height="clamp(260px, 36vh, 460px)",
                                  placeholder="Sin mensajes en esta sesión")
                message = gr.Textbox(label="Mensaje", placeholder="¿Cuánto debo?", interactive=False)
                send = gr.Button("Enviar", variant="primary", interactive=False, elem_classes="cobranza-accion")
        outputs = [session, chat, message, send, status]
        mode.input(mode_changed, [mode, customer], [customer, start_button, *outputs], concurrency_id="sesion")
        customer.change(customer_changed, [mode, customer], [start_button, *outputs], concurrency_id="sesion")
        start_button.click(start_demo, [mode, customer], outputs, api_name="iniciar_sesion", concurrency_id="sesion")
        for trigger, name in ((send.click, "enviar"), (message.submit, "enviar_mensaje")):
            trigger(send_demo, [message, chat, session], [message, chat, session, send, status],
                    api_name=name, concurrency_id="sesion")
    return gr.mount_gradio_app(api, interface, path="/demo", show_error=False,
                               css_paths=Path(__file__).with_name("presentation") / "demo.css")


def app():
    path = Path(os.environ.get("AGENT_DB", DEFAULT_DB))
    url = os.environ.get("AGENT_MCP_URL", "http://127.0.0.1:8011/mcp")
    day = date.fromisoformat(os.environ.get("AGENT_GESTION_FECHA", "2024-01-15")).isoformat()
    cutoff = float(os.environ.get("AGENT_SONDEO_CORTE", "0.7"))
    if not 0 <= cutoff <= 1:
        raise ValueError("El corte de sondeo debe pertenecer a [0,1].")
    accounts = MCPAccounts(url, day)
    compose = openrouter(wording=True) if os.environ.get("AGENT_LLM_WORDING") == "1" else None
    store = create_store(path, openrouter(redact=True), accounts=accounts, require_model=True, compose=compose)
    return create_app(store, demo=True, cutoff=cutoff)
