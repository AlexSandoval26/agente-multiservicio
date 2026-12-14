"""Resolver y auditar una llamada en la misma transacción."""
import hmac
import json
import sqlite3

from consultas import registro
from shared.base import conexion
from shared.referencias import descomponer


OPERACIONES = {
    "cliente": "listar_obligaciones",
    "obligacion_id": "consultar_propension",
    "actual": "consultar_propension_por_numero_actual",
    "original": "consultar_propension_por_numero_original",
}


def coincidencias(db, lote, campo, valor):
    if campo == "obligacion_id":
        partes = descomponer(valor)
        if not partes:
            return []
        rows = db.execute("SELECT id FROM scores WHERE lote=? AND cliente=? AND original=? AND actual=?",
                          (lote, *partes))
    else:
        # El nombre de columna proviene exclusivamente de OPERACIONES.
        rows = db.execute(f"SELECT id FROM scores WHERE lote=? AND {campo}=? ORDER BY cliente,original,actual",
                          (lote, valor))
    return [row[0] for row in rows]


def consultar(path, log, clave_auditoria, interfaz, **parametros):
    (campo, valor), = parametros.items()
    operacion = OPERACIONES[campo]
    protegidos = {k: hmac.digest(clave_auditoria, json.dumps([k, v]).encode(), "sha256").hex()
                  for k, v in parametros.items()}
    item = registro.evento(interfaz, operacion, protegidos)
    try:
        with conexion(path) as db:
            db.execute("BEGIN IMMEDIATE")
            lote = db.execute("SELECT id FROM lotes ORDER BY periodo DESC,id DESC LIMIT 1").fetchone()
            if lote is None:
                registro.completar(item, 503, "sin_lote_publicado")
            else:
                filas = coincidencias(db, lote[0], campo, valor)
                if campo == "cliente":
                    codigo, resultado = 200, "listado" if filas else "lista_vacia"
                elif not filas:
                    codigo, resultado = 404, "sin_score_para_el_periodo"
                elif len(filas) == 1:
                    codigo, resultado = 200, "score_encontrado"
                else:
                    codigo, resultado = 409, "obligacion_ambigua"
                registro.completar(item, codigo, resultado, lote[0], filas)
            registro.guardar(db, item)
            body = registro.respuesta(db, item)
        return item["codigo_http"], body
    except sqlite3.Error:
        registro.registrar_fallo(log, item)
        return 503, {"consulta": item["id"], "codigo": item["resultado"]}
