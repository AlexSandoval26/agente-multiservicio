"""Recorrido sobre TCP usando Uvicorn y el cliente oficial de MCP."""
import asyncio
import json
import socket

import httpx
import uvicorn
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app import crear_app
from carga.lotes import publicar
from consultas.registro import historial


def test_localhost(entrega, entorno):
    db, log = entorno
    publicar(db, *entrega())
    asyncio.run(asyncio.wait_for(llamar(), 20))
    eventos = historial(db, log, {})
    assert [(e["interfaz"], e["resultado"]) for e in eventos] == [
        ("http", "listado"), ("mcp", "score_encontrado")]


async def llamar():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        server = uvicorn.Server(uvicorn.Config(crear_app(), log_config=None, access_log=False))
        proceso = asyncio.create_task(server.serve(sockets=[sock]))
        try:
            while not server.started:
                if proceso.done():
                    await proceso
                    raise RuntimeError("El servidor terminó durante el arranque.")
                await asyncio.sleep(0.02)
            async with httpx.AsyncClient() as client:
                response = await client.get(url + "/clientes/cliente-demo/obligaciones")
                response.raise_for_status()
                ref = response.json()["obligaciones"][0]
                async with streamable_http_client(url + "/mcp", http_client=client) as (reader, writer, _):
                    async with ClientSession(reader, writer) as session:
                        await session.initialize()
                        result = await session.call_tool("consultar_propension", {
                            "obligacion_id": ref["obligacion_id"]})
                        assert not result.isError
                        score = json.loads(result.content[0].text)
                        assert (score["score"], score["clase"], score["periodo"], score["version"]) == (
                            0.777, 1, "2024-01", "1")
        finally:
            server.should_exit = True
            await proceso
