"""API y demostración local del primer flujo de conversación."""

import os
import sqlite3
from pathlib import Path
from uuid import uuid4

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints
from typing import Annotated

from adapters.mcp_accounts import ContextUnavailable, MCPAccounts
from adapters.synthetic import DEFAULT_CASE_ID, SERVICE, SUPPORTED_CASES, SyntheticAccounts, evaluation_case
from conversation.flow import build_flow
from conversation.store import Conversations, TurnConflict
from models.intent import demo_interpret, openrouter

DEFAULT_DB = SERVICE.parents[1] / "reports/008-agente-conversacional/conversaciones.sqlite"


class Message(BaseModel):
    id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    mensaje: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def create_store(path, interpret, *, case=None, accounts=None, require_model=False):
    if accounts is None:
        accounts = SyntheticAccounts(case)
    return Conversations(path, accounts, build_flow(accounts, interpret, require_model=require_model))


class ProfileSelection(BaseModel):
    cliente: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] | None = None


class Opening(ProfileSelection):
    id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


def create_app(store, *, demo=False, scenarios=None, proactive=None, profiles=None, mcp_store=None, cutoff=0.7):
    api = FastAPI(title="Gestión de cobranza")
    scenarios = scenarios or {}
    profiles = dict(profiles or {})
    if proactive is not None:
        profiles.setdefault(proactive.accounts.customer, proactive)

    def choose_profile(customer):
        if customer is None:
            return proactive
        selected = profiles.get(customer)
        if selected is not None:
            return selected
        if mcp_store is None:
            raise HTTPException(404, "Perfil sintético no disponible")
        try:
            snapshot = mcp_store.accounts.overview(customer)
        except ContextUnavailable:
            raise HTTPException(503, "MCP no devolvió un lote sintético disponible") from None
        if not snapshot.get("obligaciones"):
            raise HTTPException(404, "El ID no tiene obligaciones en el lote sintético de MCP")
        return mcp_store

    @api.post("/escenarios/{case}/conversaciones", status_code=201)
    def start_case(case: str):
        selected = scenarios.get(case)
        if selected is None:
            raise HTTPException(404, "Escenario no disponible")
        return {"conversacion": selected.start()}

    @api.post("/conversaciones/proactivas", status_code=201)
    def start_proactive(opening: Opening):
        selected = choose_profile(opening.cliente)
        if selected is None:
            raise HTTPException(503, "Demostración proactiva no configurada")
        try:
            return selected.open_proactive(opening.id, cutoff, opening.cliente)
        except TurnConflict as error:
            raise HTTPException(409, str(error)) from None
        except sqlite3.OperationalError:
            raise HTTPException(503, "El servicio de conversación no está disponible") from None

    @api.post("/revisiones/proactivas", status_code=201)
    def review_proactive(review: Opening):
        selected = choose_profile(review.cliente)
        if selected is None:
            raise HTTPException(503, "Demostración proactiva no configurada")
        try:
            return selected.review_proactive(review.id, cutoff, review.cliente)
        except TurnConflict as error:
            raise HTTPException(409, str(error)) from None
        except sqlite3.OperationalError:
            raise HTTPException(503, "El servicio de conversación no está disponible") from None

    @api.post("/conversaciones", status_code=201)
    def start(selection: ProfileSelection | None = None):
        selected = choose_profile(selection.cliente) if selection and selection.cliente else store
        return {"conversacion": selected.start(selection.cliente if selection else None)}

    @api.post("/conversaciones/{session}/turnos")
    def turn(session: str, message: Message):
        try:
            candidates = [store, *scenarios.values(), *profiles.values()]
            if mcp_store is not None:
                candidates.append(mcp_store)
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

    async def start_call(path, payload=None):
        try:
            return await call(path, payload)
        except httpx.HTTPStatusError as error:
            detail = error.response.json().get("detail")
            raise gr.Error(detail if isinstance(detail, str) else "No se pudo iniciar la sesión.") from None

    labels = {
        "sintetico_sondeo": "Cliente de prueba · varias obligaciones",
        "sintetico_sin_sondeo": "Cliente de prueba · score bajo",
    }
    mcp_choices = [(labels.get(customer, customer), customer) for customer in profiles]
    reactive = [("Consulta de saldo · dos tarjetas", DEFAULT_CASE_ID), *mcp_choices, *scenarios.keys()]
    modes = ["Reactivo", "Proactivo"] if profiles or mcp_store is not None else ["Reactivo"]

    def chat_reset():
        return None, [], gr.update(value="", interactive=False), gr.update(interactive=False), ""

    def mode_changed(mode):
        choices = mcp_choices if mode == "Proactivo" else reactive if mode == "Reactivo" else []
        return (gr.update(choices=choices, value=None, interactive=mode in modes),
                gr.update(interactive=False), *chat_reset())

    def profile_changed(profile):
        return gr.update(interactive=bool(profile)), *chat_reset()

    async def start_demo(mode, profile):
        profile = (profile or "").strip()
        if not profile or mode not in modes:
            raise gr.Error("Selecciona la modalidad y un perfil sintético.")
        if mode == "Proactivo":
            result = await start_call("/conversaciones/proactivas", {"id": uuid4().hex, "cliente": profile})
            history = [{"role": "assistant", "content": result["respuesta"]}] if result["respuesta"] else []
            descriptions = {
                "contexto_indisponible": "MCP no devolvió contexto sintético disponible. Puedes iniciar una consulta.",
                "elegibilidad_indisponible": "No se pudo verificar la elegibilidad. Puedes iniciar una consulta.",
                "sin_candidatas": "Ninguna obligación pasó el filtro de sondeo. Puedes iniciar una consulta.",
                "empate_sin_criterio": "La prioridad quedó pendiente de revisión. Puedes iniciar una consulta.",
            }
            status = "El agente abrió el sondeo." if history else descriptions.get(
                result.get("motivo"), "El agente se abstuvo. Puedes iniciar una consulta.",
            )
        else:
            if profile == DEFAULT_CASE_ID:
                result = await start_call("/conversaciones")
            elif profile in scenarios:
                result = await start_call(f"/escenarios/{profile}/conversaciones")
            else:
                result = await start_call("/conversaciones", {"cliente": profile})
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
        model = result.get("modelo", {})
        if model.get("estado_http") == 429:
            status = ("OpenRouter reportó un límite de uso. Se usó la interpretación local."
                      if model.get("respaldo_local") else "OpenRouter reportó un límite de uso. Puedes reintentar.")
        return (gr.update(value="", interactive=active),
                [*history, {"role": "user", "content": message}, {"role": "assistant", "content": result["respuesta"]}],
                session, gr.update(interactive=active), status)

    with gr.Blocks(title="Gestión de cobranza", analytics_enabled=False) as interface:
        gr.Markdown("# Gestión de cobranza\nDemostración con perfiles sintéticos.")
        session = gr.State()
        with gr.Row():
            mode = gr.Radio(choices=modes, label="Modalidad")
            profile = gr.Dropdown(choices=reactive, value=None, label="ID del cliente", interactive=False,
                                  allow_custom_value=True)
        start_button = gr.Button("Iniciar sesión", interactive=False)
        status = gr.Markdown("")
        chat = gr.Chatbot(label="Conversación")
        message = gr.Textbox(label="Mensaje", placeholder="¿Cuánto debo en mi tarjeta?", interactive=False)
        send = gr.Button("Enviar", variant="primary", interactive=False)
        outputs = [session, chat, message, send, status]
        mode.input(mode_changed, mode, [profile, start_button, *outputs], concurrency_id="sesion")
        profile.input(profile_changed, profile, [start_button, *outputs], concurrency_id="sesion")
        start_button.click(start_demo, [mode, profile], outputs, api_name="iniciar_sesion", concurrency_id="sesion")
        for trigger, name in ((send.click, "enviar"), (message.submit, "enviar_mensaje")):
            trigger(send_demo, [message, chat, session], [message, chat, session, send, status],
                    api_name=name, concurrency_id="sesion")
    return gr.mount_gradio_app(api, interface, path="/demo", show_error=False)


def app():
    path = Path(os.environ.get("AGENT_DB", DEFAULT_DB))
    interpret = demo_interpret if os.environ.get("AGENT_DEMO_MODEL") == "simulado" else openrouter()
    scenarios = {case: create_store(path.with_name(f"{path.stem}-{case}.sqlite"), interpret, case=evaluation_case(case))
                 for case in SUPPORTED_CASES if case != DEFAULT_CASE_ID}
    url = os.environ.get("AGENT_DEMO_MCP")
    profiles = {}
    mcp_store = None
    if url:
        day = os.environ.get("AGENT_DEMO_DATE", "2024-01-15")
        mcp_store = create_store(path.with_name(f"{path.stem}-mcp.sqlite"), interpret,
                                 accounts=MCPAccounts(url, None, day))
        for customer, suffix in (("sintetico_sondeo", "proactivo"), ("sintetico_sin_sondeo", "sin-sondeo")):
            accounts = MCPAccounts(url, customer, day)
            profiles[customer] = create_store(path.with_name(f"{path.stem}-{suffix}.sqlite"), interpret, accounts=accounts)
    cutoff = float(os.environ.get("AGENT_DEMO_CUTOFF", "0.7"))
    if not 0 <= cutoff <= 1:
        raise ValueError("El corte de sondeo sintético debe pertenecer a [0,1].")
    return create_app(create_store(path, interpret), demo=True, scenarios=scenarios, profiles=profiles,
                      proactive=profiles.get("sintetico_sondeo"), mcp_store=mcp_store, cutoff=cutoff)
