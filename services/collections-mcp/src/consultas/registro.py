"""Auditoría local y reconstrucción desde filas inmutables."""
import json
import logging
import os
import sqlite3
from datetime import UTC, datetime
from uuid import uuid4

from shared.base import conexion
from shared.referencias import identificar

CAMPOS = ("id", "fecha", "interfaz", "operacion", "parametros", "estado",
          "codigo_http", "resultado", "lote", "filas")


def evento(interfaz, operacion, parametros):
    return dict(id=uuid4().hex, fecha=datetime.now(UTC).isoformat(),
                interfaz=interfaz, operacion=operacion, parametros=parametros, formato=2)


def completar(item, codigo, resultado, lote=None, filas=()):
    estado = str(codigo)
    if item["interfaz"] == "mcp":
        estado = "error" if codigo >= 400 else "exito"
    item.update(estado=estado, codigo_http=codigo, resultado=resultado,
                lote=lote, filas=list(filas))


def guardar(db, item):
    valores = dict(item, parametros=json.dumps(item["parametros"]), filas=json.dumps(item["filas"]))
    db.execute("INSERT INTO consultas VALUES (:id,:fecha,:interfaz,:operacion,:parametros,"
               ":estado,:codigo_http,:resultado,:lote,:filas,:formato)", valores)


def registrar_fallo(path, item):
    completar(item, 503, "almacenamiento_indisponible")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf8", opener=lambda p, f: os.open(p, f, 0o600)) as stream:
            stream.write(json.dumps(item) + "\n")
    except OSError:
        logging.getLogger(__name__).error("%s", json.dumps(item))


def respuesta(db, item):
    if item["operacion"] in {"consultar_contexto_cobranza", "consultar_elegibilidad"}:
        saved = db.execute("SELECT payload FROM respuestas_contexto WHERE consulta=?", (item["id"],)).fetchone()
        if saved:
            return json.loads(saved[0])
    base = {"consulta": item["id"]}
    lote = None
    if item["lote"] is not None:
        lote = db.execute("SELECT * FROM lotes WHERE id=?", (item["lote"],)).fetchone()
        base["periodo"] = lote["periodo"]
    if item["codigo_http"] >= 400 and item["resultado"] != "obligacion_ambigua":
        return dict(base, codigo=item["resultado"])
    filas = db.execute("""
        SELECT s.* FROM json_each(?) AS j JOIN scores AS s ON s.id=j.value
        ORDER BY j.key
    """, (json.dumps(item["filas"]),)).fetchall()
    if item["resultado"] == "obligacion_ambigua":
        candidatas = [dict(obligacion_id=identificar(r["cliente"], r["original"], r["actual"]),
                           cliente=r["cliente"], original=r["original"], actual=r["actual"])
                      for r in filas]
        return dict(base, codigo=item["resultado"], candidatas=candidatas)
    if item["resultado"] == "score_encontrado":
        return dict(base, score=filas[0]["score"], clase=filas[0]["clase"], version=lote["version"])
    obligaciones = []
    for fila in filas:
        referencia = {"original": fila["original"], "actual": fila["actual"]}
        if item.get("formato", 1) >= 2:
            referencia = {"obligacion_id": identificar(fila["cliente"], fila["original"], fila["actual"]),
                          "numero": fila["actual"]}
        obligaciones.append(dict(referencia, producto=fila["producto"],
                                 periodo_producto=lote["mes_producto"] if fila["producto"] else None))
    return dict(base, obligaciones=obligaciones)


def historial(path, log, filtros):
    filtros = {k: v for k, v in filtros.items() if v is not None}
    expresiones = {"id": "id", "fecha": "substr(fecha,1,10)", "operacion": "operacion", "estado": "estado"}
    where = " AND ".join(expresiones[k] + "=?" for k in filtros) or "1"
    items = {}
    if path.is_file():
        try:
            with conexion(path) as db:
                for row in db.execute("SELECT * FROM consultas WHERE " + where, tuple(filtros.values())):
                    item = dict(row)
                    for k in ("parametros", "filas"):
                        item[k] = json.loads(item[k])
                    item["respuesta"] = respuesta(db, item)
                    items[item["id"]] = item
        except sqlite3.Error:
            logging.getLogger(__name__).warning("Historial SQLite indisponible. Se consultará el registro técnico.")
    if log.is_file():
        with log.open() as stream:
            for linea in stream:
                item = json.loads(linea)
                if all((item[k][:10] if k == "fecha" else item[k]) == v for k, v in filtros.items()):
                    item["respuesta"] = {"consulta": item["id"], "codigo": item["resultado"]}
                    items.setdefault(item["id"], item)
    return sorted(items.values(), key=lambda item: item["fecha"])
