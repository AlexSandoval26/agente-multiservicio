"""Publicación de contexto inmutable enlazado con un lote de propensión."""

import hashlib
import json
from datetime import date

from shared.base import conexion, preparar


def _fecha(valor):
    if not isinstance(valor, str) or date.fromisoformat(valor).isoformat() != valor:
        raise ValueError("Fecha inválida.")
    return valor


def publicar_contexto(path, documento):
    periodo = documento["periodo"]
    if date.fromisoformat(periodo + "-01").isoformat()[:7] != periodo:
        raise ValueError("Periodo inválido.")
    corte = periodo + "-01"
    sintetico = documento["sintetico"]
    if type(sintetico) is not bool:
        raise ValueError("Origen de datos inválido.")
    filas = documento["filas"]
    if not isinstance(filas, list) or not filas:
        raise ValueError("El contexto debe contener filas.")
    firma = hashlib.sha256(json.dumps(documento, sort_keys=True, allow_nan=False).encode()).hexdigest()
    preparar(path)
    with conexion(path) as db:
        db.execute("BEGIN IMMEDIATE")
        lote = db.execute("SELECT id FROM lotes WHERE periodo=? AND huella=?",
                          (periodo, documento["lote_huella"])).fetchone()
        if lote is None:
            raise ValueError("El lote de propensión no coincide con el manifiesto.")
        previo = db.execute("SELECT id FROM contextos WHERE lote=? AND huella=?", (lote[0], firma)).fetchone()
        if previo:
            return previo[0]
        ident = db.execute("INSERT INTO contextos(lote,huella,sintetico) VALUES (?,?,?)", (lote[0], firma, sintetico)).lastrowid
        for fila in filas:
            clave = [fila[key] for key in ("cliente", "original", "actual")]
            if not all(isinstance(part, str) and part and "#" not in part for part in clave):
                raise ValueError("Clave de obligación inválida.")
            score = db.execute("SELECT id FROM scores WHERE lote=? AND cliente=? AND original=? AND actual=?",
                               (lote[0], *clave)).fetchone()
            if score is None:
                raise ValueError("El contexto contiene una obligación ajena al lote.")
            for hecho in fila.get("hechos", {}).values():
                if _fecha(hecho["corte"]) >= corte or not hecho["fuente"]:
                    raise ValueError("Hecho sin fuente o posterior al corte.")
            for antecedente in fila.get("antecedentes", []):
                if _fecha(antecedente["fecha"]) >= corte or not antecedente["fuente"]:
                    raise ValueError("Antecedente sin fuente o posterior al corte.")
                if antecedente["exposicion"] not in {"confirmada", "desconocida"}:
                    raise ValueError("Exposición inválida.")
            elegibilidad = fila.get("elegibilidad", [])
            if elegibilidad and not sintetico:
                raise ValueError("La fuente operativa de elegibilidad requiere un contrato propio.")
            for item in elegibilidad:
                inicio, fin = _fecha(item["desde"]), _fecha(item["hasta"])
                if inicio > fin or inicio[:7] != periodo or fin[:7] != periodo or not item["fuente"]:
                    raise ValueError("Vigencia fuera del periodo o sin fuente.")
                if item["estado"] not in {"vigente", "restringida"}:
                    raise ValueError("Estado de elegibilidad inválido.")
                if item["estado"] == "restringida" and (not item.get("motivo") or item.get("opciones")):
                    raise ValueError("Restricción incompleta.")
                opciones = item.get("opciones", [])
                if item["estado"] == "vigente" and (not opciones or len(opciones) > 3):
                    raise ValueError("Cantidad de opciones inválida.")
                for opcion in opciones:
                    if not opcion.get("id") or type(opcion.get("cuota")) is not int or opcion["cuota"] <= 0:
                        raise ValueError("Opción sin referencia o cuota válida.")
                    moneda = opcion.get("moneda")
                    if not isinstance(moneda, str) or len(moneda) != 3 or not moneda.isascii() or not moneda.isalpha() or not moneda.isupper():
                        raise ValueError("La opción debe declarar la moneda de sus cuotas.")
                    if type(opcion.get("preaprobada", False)) is not bool:
                        raise ValueError("La preaprobación debe ser un booleano.")
                    referencia = opcion.get("cuota_referencia")
                    if referencia is not None and (type(referencia) is not int or referencia <= 0):
                        raise ValueError("La cuota de referencia debe ser positiva y usar la moneda de la opción.")
            intervals = sorted((item["desde"], item["hasta"]) for item in elegibilidad)
            if any(end >= next_start for (_, end), (next_start, _) in zip(intervals, intervals[1:])):
                raise ValueError("Intervalos de elegibilidad ambiguos.")
            db.execute("INSERT INTO contexto_filas VALUES (?,?,?)", (ident, score[0], json.dumps(fila, ensure_ascii=False)))
        return ident
