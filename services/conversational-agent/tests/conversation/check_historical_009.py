"""Comprueba la API y Gradio con la selección privada de la 009."""

import argparse
import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import httpx

from app import create_app, create_store
from evaluation.historical import CUTOFF, load_profiles
from evaluation.historical_run import HistoricalAccounts
from models.intent import demo_interpret


async def check(args, path):
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    profiles = load_profiles(args.db, manifest)
    publication = manifest["publicacion"]
    version = publication["contexto"], publication["modelo"]
    checks = {}
    for alias in ("dos_saldos", "una_obligacion"):
        entry = manifest["perfiles"][alias]
        accounts = HistoricalAccounts(args.mcp, entry["cliente"], version, "integracion", entry["obligaciones"])
        store = create_store(path / f"{alias}.sqlite", demo_interpret, accounts=accounts,
                             compose=lambda template, choices: (choices[-1], {"simulado": True}))
        api = create_app(store, demo=True, cutoff=CUTOFF)
        async with api.router.lifespan_context(api), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=api), base_url="http://agent.local",
        ) as client:
            session = uuid4().hex

            async def gradio(action, data):
                response = await client.post(f"/demo/gradio_api/run/{action}",
                                             json={"data": data, "session_hash": session})
                return response.raise_for_status().json()["data"]

            if alias == "dos_saldos":
                await gradio("iniciar_sesion", ["Reactivo", entry["cliente"]])
                clarification = (await gradio("enviar", ["¿Cuánto debo?", [], None]))[1]
                assert "obligación 2" in json.dumps(clarification[-1]["content"], ensure_ascii=False)
                answer = json.dumps((await gradio("enviar", ["La segunda", clarification, None]))[1][-1]["content"],
                                    ensure_ascii=False)
                balance = profiles[alias][1]["saldo"]
                assert str(balance["valor"]) in answer and balance["corte"] in answer and "histórico" in answer
                checks["gradio_saldo_historico"] = True
            else:
                opened = (await client.post("/conversaciones/proactivas", json={
                    "id": "prueba-api", "cliente": entry["cliente"],
                })).raise_for_status().json()
                assert opened["estado"] == "sondeo_abierto" and "redaccion" not in opened
                endpoint = f"/conversaciones/{opened['conversacion']}/turnos"
                message = {"id": "autorizar", "mensaje": "Sí, trasládame"}
                delivered = (await client.post(endpoint, json=message)).raise_for_status().json()
                assert delivered["estado"] == "transferencia_recibida" and delivered["comprobante"]
                assert "redaccion" not in delivered
                assert (await client.post(endpoint, json=message)).json() == delivered
                assert (await client.post(endpoint, json={"id": "otro", "mensaje": "Hola"})).status_code == 409
                checks["api_traslado_idempotente_y_cierre"] = True
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--mcp", required=True)
    arguments = parser.parse_args()
    with TemporaryDirectory() as directory:
        print(json.dumps(asyncio.run(check(arguments, Path(directory))), ensure_ascii=False))
