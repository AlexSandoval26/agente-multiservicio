"""API y demostración local del primer flujo de conversación."""

import os
import sqlite3
from pathlib import Path
from uuid import uuid4

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints
from typing import Annotated

from adapters.synthetic import SERVICE, SyntheticAccounts
from conversation.flow import build_flow
from conversation.store import Conversations, TurnConflict
from models.intent import openrouter

DEFAULT_DB = SERVICE.parents[1] / "reports/008-agente-conversacional/conversaciones.sqlite"


class Message(BaseModel):
    id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    mensaje: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def create_store(path, interpret, *, case=None):
    accounts = SyntheticAccounts(case)
    return Conversations(path, accounts, build_flow(accounts, interpret))


def create_app(store, *, demo=False):
    api = FastAPI(title="Consulta de saldo")

    @api.post("/conversaciones", status_code=201)
    def start():
        return {"conversacion": store.start()}

    @api.post("/conversaciones/{session}/turnos")
    def turn(session: str, message: Message):
        try:
            return store.turn(session, message.id, message.mensaje)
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
        return result["conversacion"], [], ""

    async def send_demo(message, history, session):
        if not message.strip():
            return "", history, session
        if session is None:
            session, _, _ = await start_demo()
        try:
            result = await call(f"/conversaciones/{session}/turnos", {"id": uuid4().hex, "mensaje": message})
        except httpx.HTTPStatusError:
            raise gr.Error("No se pudo enviar el mensaje.") from None
        return "", [*history, {"role": "user", "content": message},
                    {"role": "assistant", "content": result["respuesta"]}], session

    with gr.Blocks(title="Consulta de saldo", analytics_enabled=False) as interface:
        gr.Markdown("# Consulta de saldo\nDemostración con datos sintéticos.")
        session = gr.State()
        reset = gr.Button("Nueva conversación")
        chat = gr.Chatbot(label="Conversación")
        message = gr.Textbox(label="Mensaje", placeholder="¿Cuánto debo en mi tarjeta?")
        send = gr.Button("Enviar", variant="primary")
        reset.click(start_demo, outputs=[session, chat, message], api_name="nueva_conversacion")
        for trigger, name in ((send.click, "enviar"), (message.submit, "enviar_mensaje")):
            trigger(send_demo, [message, chat, session], [message, chat, session], api_name=name)
    return gr.mount_gradio_app(api, interface, path="/demo", show_error=False)


def app():
    path = Path(os.environ.get("AGENT_DB", DEFAULT_DB))
    return create_app(create_store(path, openrouter()), demo=True)
