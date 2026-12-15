"""Cliente de las herramientas MCP locales de cobranza para la demostración."""

import asyncio
import json
from urllib.parse import urlsplit

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


class ContextUnavailable(Exception):
    """La consulta del contexto sintético no puede verificarse."""


class MCPAccounts:
    def __init__(self, url, customer, day):
        parsed = urlsplit(url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("La demostración MCP usa un servicio en localhost.")
        if not customer.startswith("sintetico_"):
            raise ValueError("La demostración requiere un cliente sintético.")
        self.url, self.customer, self.day = url, customer, day

    async def _call(self, tool, arguments):
        async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
            async with streamable_http_client(self.url, http_client=client) as (reader, writer, _):
                async with ClientSession(reader, writer) as session:
                    await session.initialize()
                    result = await session.call_tool(tool, arguments)
                    if result.isError or len(result.content) != 1:
                        raise ContextUnavailable("Herramienta MCP indisponible.")
                    return json.loads(result.content[0].text)

    def call(self, tool, arguments):
        async def bounded():
            return await asyncio.wait_for(self._call(tool, arguments), timeout=10)

        try:
            result = asyncio.run(bounded())
            if not isinstance(result, dict) or result.get("sintetico") is not True:
                raise ContextUnavailable("El lote de contexto sintético no está disponible.")
            return result
        except Exception:
            raise ContextUnavailable("Contexto MCP sintético indisponible.") from None

    def overview(self, customer):
        if customer != self.customer:
            return {"obligaciones": []}
        return self.call("consultar_contexto_cobranza", {"cliente": customer, "periodo": self.day[:7]})

    def list_accounts(self, customer):
        return tuple(item["obligacion_id"] for item in self.overview(customer)["obligaciones"])

    def eligibility(self, customer, reference):
        # El servidor vincula la referencia al cliente. El grafo usa una referencia de su listado.
        if customer != self.customer:
            return {"estado": "sin_verificar"}
        try:
            result = self.call("consultar_elegibilidad", {
                "cliente": customer, "obligacion_id": reference, "fecha": self.day,
            })
        except ContextUnavailable:
            return {"estado": "indisponible"}
        return {**result, "evidencia": result["consulta"]}

    def balance(self, customer, reference):
        overview = self.overview(customer)
        for item in overview["obligaciones"]:
            if item["obligacion_id"] != reference:
                continue
            fact = item["hechos"].get("saldo_capital")
            if fact:
                return {"obligacion": reference, "importe": fact["valor"], "corte": fact["corte"],
                        "historico": True, "evidencia": overview["consulta"]}
        return None
