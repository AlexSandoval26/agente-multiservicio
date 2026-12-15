"""Verifica la demo contra los dos servicios locales en ejecución."""

import argparse
import json
import sqlite3
from pathlib import Path
from uuid import uuid4

import httpx
from contextlib import closing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--db-proactiva", type=Path, required=True)
    args = parser.parse_args()
    with httpx.Client(base_url=args.url, timeout=20, trust_env=False) as client:
        config = client.get("/demo/config")
        config.raise_for_status()
        assert "sondeo_proactivo" in {event["api_name"] for event in config.json()["dependencies"]}
        review = client.post("/revisiones/proactivas", json={"id": uuid4().hex}).raise_for_status().json()
        assert review["estado"] == "sondeo_recomendado" and "conversacion" not in review
        profile = uuid4().hex
        first = client.post("/demo/gradio_api/run/sondeo_proactivo",
                            json={"data": [], "session_hash": profile})
        first.raise_for_status()
        history = first.json()["data"][1]
        rendered = json.dumps(history[0]["content"], ensure_ascii=False)
        assert "0081" in rendered and "0042" not in rendered, rendered
        reply = client.post("/demo/gradio_api/run/enviar", json={
            "data": ["Sí", history, None], "session_hash": profile,
        })
        reply.raise_for_status()
        assert "gestor de la demostración recibió" in reply.text
        updates = reply.json()["data"]
        assert updates[0]["interactive"] is False and updates[3]["interactive"] is False
        with closing(sqlite3.connect(args.db_proactiva.resolve().as_uri() + "?mode=ro", uri=True)) as db:
            transferred = db.execute("SELECT session_id FROM handoffs").fetchone()[0]
        after = client.post(f"/conversaciones/{transferred}/turnos", json={"id": "posterior", "mensaje": "¿Mi saldo?"})
        assert after.status_code == 409
        reset = client.post("/demo/gradio_api/run/nueva_conversacion", json={"data": [], "session_hash": profile})
        reset.raise_for_status()
        assert reset.json()["data"][2]["interactive"] is True and reset.json()["data"][3]["interactive"] is True
        opening = {"id": uuid4().hex}
        selection = client.post("/conversaciones/proactivas", json=opening).raise_for_status().json()
        assert selection == client.post("/conversaciones/proactivas", json=opening).raise_for_status().json()
        path = f'/conversaciones/{selection["conversacion"]}/turnos'
        declined = client.post(path, json={"id": "respuesta", "mensaje": "No gracias"}).raise_for_status().json()
        assert declined["estado"] == "sondeo_rechazado"
        assert client.post(path, json={"id": "otro", "mensaje": "Sí"}).status_code == 409
    with closing(sqlite3.connect(args.db_proactiva.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        handoffs = db.execute("SELECT id,payload FROM handoffs").fetchall()
        assert len(handoffs) == 1
        payload = json.loads(handoffs[0][1])
        assert payload["apertura"]["opcion"] == "op_demo"
        assert payload["apertura"]["contexto_gestor"]["consulta"]
        assert payload["apertura"]["obligaciones"][0]["motivo"] == "score_bajo"
        assert {row["motivo"] for row in payload["apertura"]["obligaciones"]} == {
            "score_bajo", "restriccion", "priorizada",
        }
        print(json.dumps({"gradio": "verificado", "revision_interna": review, "sondeo": selection, "traslado": handoffs[0][0],
                          "turno_posterior_al_traslado": after.status_code, "controles_bloqueados": True,
                          "rechazo": declined["estado"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
