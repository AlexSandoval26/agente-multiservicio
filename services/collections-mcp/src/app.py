"""API y herramientas MCP locales de consulta de obligaciones."""
import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi_mcp import FastApiMCP

from consultas.servicio import consultar
from shared.base import preparar, ruta_base, ruta_fallos


def crear_app():
    @asynccontextmanager
    async def lifespan(app):
        app.state.clave_auditoria = preparar(ruta_base())
        try:
            yield
        finally:
            await interno.aclose()
            await adaptador._http_transport.shutdown()

    api = FastAPI(title="Consultas de cobranza", lifespan=lifespan)
    # Estos loggers incluyen la ruta con las claves del cliente en cada llamada.
    logging.getLogger("uvicorn.access").disabled = True
    logging.getLogger("httpx").setLevel(logging.WARNING)

    def atender(req, **parametros):
        codigo, body = consultar(ruta_base(), ruta_fallos(), api.state.clave_auditoria,
                                 req.scope.get("interfaz", "http"), **parametros)
        return JSONResponse(body, status_code=codigo)

    @api.get("/clientes/{cliente}/obligaciones", operation_id="listar_obligaciones")
    def listar_obligaciones(cliente: str, request: Request):
        """Lista las obligaciones puntuadas en el último lote del cliente indicado."""
        return atender(request, cliente=cliente)

    @api.get("/obligaciones/{obligacion_id}/propension",
             operation_id="consultar_propension")
    def consultar_propension(obligacion_id: str, request: Request):
        """Consulta el score mensual usando el identificador obtenido al listar obligaciones."""
        return atender(request, obligacion_id=obligacion_id)

    async def desde_mcp(scope, receive, send):
        await api(dict(scope, interfaz="mcp"), receive, send)

    interno = httpx.AsyncClient(transport=httpx.ASGITransport(app=desde_mcp), base_url="http://localhost")
    adaptador = FastApiMCP(api, http_client=interno, headers=[],
                           include_operations=["listar_obligaciones", "consultar_propension"])
    adaptador.mount_http()
    return api


app = crear_app()
