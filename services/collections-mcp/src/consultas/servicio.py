"""Resolver y auditar una llamada en la misma transacción."""
import hmac
import json
import sqlite3

from consultas import registro
from shared.base import conexion
from shared.referencias import descomponer


def consultar(path, log, clave_auditoria, interfaz, *, cliente=None, obligacion_id=None):
    operacion = "listar_obligaciones" if cliente is not None else "consultar_propension"
    parametros = {"cliente": cliente} if cliente is not None else {"obligacion_id": obligacion_id}
    protegidos = {k: hmac.digest(clave_auditoria, json.dumps([k, v]).encode(), "sha256").hex()
                  for k, v in parametros.items()}
    item = registro.evento(interfaz, operacion, protegidos)
    try:
        with conexion(path) as db:
            db.execute("BEGIN IMMEDIATE")
            lote = db.execute("SELECT id FROM lotes ORDER BY periodo DESC,id DESC LIMIT 1").fetchone()
            if lote is None:
                registro.completar(item, 503, "sin_lote_publicado")
            elif cliente is not None:
                filas = db.execute("SELECT id FROM scores WHERE lote=? AND cliente=? "
                                   "ORDER BY original,actual", (lote[0], cliente)).fetchall()
                registro.completar(item, 200, "listado" if filas else "lista_vacia",
                                   lote[0], [r[0] for r in filas])
            else:
                partes = descomponer(obligacion_id)
                fila = None
                if partes:
                    fila = db.execute("SELECT id FROM scores WHERE lote=? AND cliente=? "
                                      "AND original=? AND actual=?", (lote[0], *partes)).fetchone()
                if fila:
                    registro.completar(item, 200, "score_encontrado", lote[0], [fila[0]])
                else:
                    registro.completar(item, 404, "sin_score_para_el_periodo", lote[0])
            registro.guardar(db, item)
            body = registro.respuesta(db, item)
        return item["codigo_http"], body
    except sqlite3.Error:
        registro.registrar_fallo(log, item)
        return 503, {"consulta": item["id"], "codigo": item["resultado"]}
