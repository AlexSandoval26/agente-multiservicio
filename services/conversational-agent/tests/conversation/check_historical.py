"""Comprueba Gradio y la API con una copia del lote histórico, sin publicar sus datos."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

import httpx


def test_customer(db_path, cutoff):
    with closing(sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute("""
            WITH latest AS (
                SELECT l.id AS lote, c.id AS contexto FROM lotes l
                JOIN contextos c ON c.lote=l.id
                WHERE l.periodo='2024-01' AND l.version='1' AND c.sintetico=0
                ORDER BY c.id DESC LIMIT 1
            )
            SELECT s.cliente FROM latest
            JOIN scores s ON s.lote=latest.lote
            JOIN contexto_filas f ON f.contexto=latest.contexto AND f.score=s.id
            GROUP BY s.cliente
            HAVING COUNT(*) > 1 AND MAX(s.score) >= ?
              AND SUM(s.score >= ?) = 1
              AND COUNT(json_extract(f.payload, '$.hechos.saldo_capital')) > 0
            ORDER BY s.cliente LIMIT 1
        """, (cutoff, cutoff)).fetchone()[0]


def gradio(agent, action, data, session):
    return agent.post(f"/demo/gradio_api/run/{action}", json={
        "data": data, "session_hash": session,
    }).raise_for_status().json()["data"]


def check(agent, mcp, customer, cutoff):
    context = mcp.get(f"/clientes/{customer}/contexto-cobranza", params={
        "periodo": "2024-01",
    }).raise_for_status().json()
    assert context["sintetico"] is False and context["version_modelo"] == "1"
    accounts = context["obligaciones"]
    assert len(accounts) > 1
    target = max(accounts, key=lambda item: item["score"])
    assert target["score"] >= cutoff

    session = uuid4().hex
    start = gradio(agent, "iniciar_sesion", ["Reactivo", customer], session)
    assert start[1] == [] and start[2]["interactive"]
    prompt = gradio(agent, "enviar", ["¿Cuánto debo?", [], None], session)[1]
    position, with_balance = next(
        (index, item) for index, item in enumerate(accounts, 1) if "saldo_capital" in item["hechos"]
    )
    assert f"obligación {position} (terminada en {with_balance['numero'][-4:]})" in json.dumps(
        prompt[-1]["content"], ensure_ascii=False,
    )
    answer = gradio(agent, "enviar", [f"Obligación {position}", prompt, None], session)[1]
    fact = with_balance["hechos"]["saldo_capital"]
    rendered = json.dumps(answer[-1]["content"], ensure_ascii=False)
    assert str(fact["valor"]) in rendered and fact["corte"] in rendered and "histórico" in rendered

    opening = agent.post("/conversaciones/proactivas", json={
        "cliente": customer, "id": uuid4().hex,
    }).raise_for_status().json()
    assert opening["seleccion"] == target["obligacion_id"]
    assert opening["modelo_score"] == "1" and opening["periodo"] == "2024-01"
    assert opening["opcion"] is None and opening["elegibilidad"] == "sin_verificar"
    sondeo = gradio(agent, "iniciar_sesion", ["Proactivo", customer], session)[1]
    opening_text = json.dumps(sondeo, ensure_ascii=False)
    assert "oportunidad para revisar opciones de pago" in opening_text and "Me autorizas" in opening_text
    assert "preaprobada" not in opening_text and "cuota" not in opening_text
    declined = gradio(agent, "enviar", ["No gracias", sondeo, None], session)
    assert declined[0]["interactive"] is False

    missing = "ausente-" + uuid4().hex
    assert agent.post("/conversaciones", json={"cliente": missing}).status_code == 404
    empty = gradio(agent, "iniciar_sesion", ["Proactivo", missing], session)
    assert empty[1] == [] and "no tiene obligaciones" in empty[4]
    print(json.dumps({"version_score": "1", "periodo": "2024-01", "gradio": "verificado",
                      "saldo_al_corte": True, "priorizacion": True, "sondeo_sin_oferta": True,
                      "cierre_por_rechazo": True, "id_ausente": 404}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--mcp", required=True)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--cutoff", type=float, default=0.7)
    parser.add_argument("--mcp-caido", action="store_true")
    args = parser.parse_args()
    customer = test_customer(args.db, args.cutoff)
    with httpx.Client(base_url=args.url, timeout=60, trust_env=False) as agent:
        if args.mcp_caido:
            assert agent.post("/conversaciones", json={"cliente": customer}).status_code == 503
            assert agent.post("/conversaciones/proactivas", json={
                "cliente": customer, "id": uuid4().hex,
            }).status_code == 503
            result = gradio(agent, "iniciar_sesion", ["Reactivo", customer], uuid4().hex)
            assert result[1] == [] and "Comprueba que MCP" in result[4]
            print(json.dumps({"mcp_indisponible": 503, "aviso_gradio": True}))
        else:
            with httpx.Client(base_url=args.mcp, timeout=20, trust_env=False) as mcp:
                check(agent, mcp, customer, args.cutoff)


if __name__ == "__main__":
    main()
