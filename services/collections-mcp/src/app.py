"""API y herramientas MCP locales de consulta de obligaciones."""
import logging
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated

import httpx
from anyio import ClosedResourceError
from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse
from fastapi_mcp import FastApiMCP

from consultas.servicio import consultar
from consultas.contexto import consultar_contexto
from shared.base import preparar, ruta_base, ruta_fallos


class CierreNormalSSE(logging.Filter):
    """Aísla el registro espurio de desconexión del SDK MCP 1.x (#3833)."""

    def filter(self, record):
        return not (
            record.getMessage() == "Error in standalone SSE writer"
            and record.exc_info
            and isinstance(record.exc_info[1], ClosedResourceError)
        )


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
    logging.getLogger("fastapi_mcp.server").setLevel(logging.CRITICAL)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    sse_logger = logging.getLogger("mcp.server.streamable_http")
    if not any(isinstance(item, CierreNormalSSE) for item in sse_logger.filters):
        sse_logger.addFilter(CierreNormalSSE())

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

    @api.get("/obligaciones/por-numero-actual/{numero}/propension",
             operation_id="consultar_propension_por_numero_actual")
    def por_actual(numero: str, request: Request):
        """Busca por número actual en el último lote. Devuelve candidatas si hay ambigüedad."""
        return atender(request, actual=numero)

    @api.get("/obligaciones/por-numero-original/{numero}/propension",
             operation_id="consultar_propension_por_numero_original")
    def por_original(numero: str, request: Request):
        """Busca por número original en el último lote. Devuelve candidatas si hay ambigüedad."""
        return atender(request, original=numero)

    def atender_contexto(req, operacion, **parametros):
        codigo, body = consultar_contexto(ruta_base(), ruta_fallos(), api.state.clave_auditoria,
                                         req.scope.get("interfaz", "http"), operacion, **parametros)
        return JSONResponse(body, status_code=codigo)

    @api.get("/clientes/{cliente}/contexto-cobranza", operation_id="consultar_contexto_cobranza")
    def contexto(cliente: str, periodo: Annotated[str, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")], request: Request):
        """Consulta el contexto fechado de las obligaciones puntuadas."""
        return atender_contexto(request, "consultar_contexto_cobranza", cliente=cliente, periodo=periodo)

    @api.get("/obligaciones/{obligacion_id}/elegibilidad", operation_id="consultar_elegibilidad")
    def elegibilidad(obligacion_id: str, cliente: str, fecha: date, request: Request):
        """Consulta la elegibilidad de la obligación en el ámbito del cliente y la fecha indicados."""
        return atender_contexto(request, "consultar_elegibilidad", cliente=cliente,
                                obligacion_id=obligacion_id, fecha=fecha.isoformat())

    async def desde_mcp(scope, receive, send):
        await api(dict(scope, interfaz="mcp"), receive, send)

    interno = httpx.AsyncClient(transport=httpx.ASGITransport(app=desde_mcp), base_url="http://localhost")
    adaptador = FastApiMCP(api, http_client=interno, headers=[],
                           include_operations=["listar_obligaciones", "consultar_propension",
                                               "consultar_propension_por_numero_actual",
                                               "consultar_propension_por_numero_original",
                                               "consultar_contexto_cobranza", "consultar_elegibilidad"])
    adaptador.mount_http()
    return api


app = crear_app()
