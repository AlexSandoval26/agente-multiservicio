"""Consultas de contexto y elegibilidad con evidencia reproducible."""

import hmac
import json
import sqlite3

from consultas import registro
from shared.base import conexion
from shared.referencias import descomponer, identificar


def buscar(db, operacion, parametros):
    contexto = operacion == "consultar_contexto_cobranza"
    fecha = parametros["periodo"] if contexto else parametros["fecha"]
    periodo = fecha[:7]
    lote = db.execute("SELECT * FROM lotes WHERE periodo=? ORDER BY id DESC LIMIT 1", (periodo,)).fetchone()
    if not lote:
        return 404, {"periodo": periodo, "codigo": "periodo_sin_lote"}, None
    publicacion = db.execute("SELECT * FROM contextos WHERE lote=? ORDER BY id DESC LIMIT 1", (lote["id"],)).fetchone()
    base = {"periodo": periodo, "version_modelo": lote["version"],
            "version_contexto": publicacion["id"] if publicacion else None,
            "sintetico": bool(publicacion["sintetico"]) if publicacion else None}
    if contexto:
        filtro = "s.cliente=?"
        argumentos = (parametros["cliente"],)
    else:
        partes = descomponer(parametros["obligacion_id"])
        if not partes or partes[0] != parametros["cliente"]:
            return 404, dict(base, codigo="obligacion_no_encontrada"), lote["id"]
        filtro = "s.cliente=? AND s.original=? AND s.actual=?"
        argumentos = tuple(partes)
    filas = db.execute(f"""
        SELECT s.*, f.payload FROM scores s
        LEFT JOIN contexto_filas f ON f.score=s.id AND f.contexto=?
        WHERE s.lote=? AND {filtro} ORDER BY s.original,s.actual
        """, (base["version_contexto"], lote["id"], *argumentos)).fetchall()
    if contexto:
        obligaciones = []
        for row in filas:
            payload = json.loads(row["payload"]) if row["payload"] else {}
            obligaciones.append({
                "obligacion_id": identificar(row["cliente"], row["original"], row["actual"]),
                "numero": row["actual"], "producto": row["producto"], "score": row["score"],
                "hechos": payload.get("hechos", {}), "antecedentes": payload.get("antecedentes", []),
                "contexto_disponible": bool(row["payload"]),
            })
        return 200, dict(base, obligaciones=obligaciones), lote["id"]
    if not filas:
        return 404, dict(base, codigo="obligacion_no_encontrada"), lote["id"]
    payload = json.loads(filas[0]["payload"]) if filas[0]["payload"] else {}
    match = next((item for item in payload.get("elegibilidad", []) if item["desde"] <= fecha <= item["hasta"]), None)
    return 200, dict(base, **(match or {"estado": "sin_verificar"})), lote["id"]


def consultar_contexto(path, log, clave, interfaz, operacion, **parametros):
    protegidos = {key: hmac.digest(clave, json.dumps([key, value]).encode(), "sha256").hex()
                  for key, value in parametros.items()}
    evento = registro.evento(interfaz, operacion, protegidos)
    try:
        with conexion(path) as db:
            db.execute("BEGIN IMMEDIATE")
            codigo, body, lote = buscar(db, operacion, parametros)
            body["consulta"] = evento["id"]
            registro.completar(evento, codigo, body.get("codigo", body.get("estado", "contexto_encontrado")), lote)
            registro.guardar(db, evento)
            db.execute("INSERT INTO respuestas_contexto VALUES (?,?)", (evento["id"], json.dumps(body, ensure_ascii=False)))
        return codigo, body
    except sqlite3.Error:
        registro.registrar_fallo(log, evento)
        return 503, {"consulta": evento["id"], "codigo": evento["resultado"]}
