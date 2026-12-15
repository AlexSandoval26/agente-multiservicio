"""Cliente de las herramientas MCP locales de cobranza para la gestión local."""

import asyncio
import json
from urllib.parse import urlsplit

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


class ContextUnavailable(Exception):
    """La consulta del contexto publicado no puede verificarse."""


class MCPAccounts:
    def __init__(self, url, day, *, synthetic=False):
        parsed = urlsplit(url)
        loopback = parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost", "::1"}
        if not loopback and url != "http://collections-mcp:8011/mcp":
            raise ValueError("Usa MCP en localhost o en la red interna de Docker Compose.")
        self.url, self.day, self.synthetic = url, day, synthetic
        self.customer = None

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
            if not isinstance(result, dict) or result.get("sintetico") is not self.synthetic:
                raise ContextUnavailable("El lote publicado no corresponde al contexto configurado.")
            return result
        except Exception:
            raise ContextUnavailable("Contexto MCP indisponible.") from None

    def overview(self, customer):
        if not customer:
            return {"obligaciones": []}
        return self.call("consultar_contexto_cobranza", {"cliente": customer, "periodo": self.day[:7]})

    def list_accounts(self, customer):
        return {item["obligacion_id"]: item["numero"][-4:] for item in self.overview(customer)["obligaciones"]}

    def eligibility(self, customer, reference):
        # El servidor vincula la referencia al cliente. El grafo usa una referencia de su listado.
        if not customer:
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
                        "historico": True, "fuente": fact["fuente"], "evidencia": overview["consulta"]}
        return None
