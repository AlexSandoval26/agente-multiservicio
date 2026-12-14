"""Importación atómica de una entrega mensual ya calculada."""
import csv
import hashlib
import json
from datetime import date, timedelta

from shared.base import conexion, preparar

CLIENTE = "nit_enmascarado"
ORIGINAL = "num_oblig_orig_enmascarado"
ACTUAL = "num_oblig_enmascarado"
VACIOS = {"", "NULL", "null", "NaN", "nan", "None", "none", "N/A", "NA", "\\N"}


def huella(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def filas(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def productos(path, mes, pares):
    encontrados = {}
    prefijo = mes.replace("-", "")
    for row in filas(path):
        corte = row["fecha_corte"].strip().removesuffix(".0")
        par = row[CLIENTE], row[ACTUAL]
        if not corte.startswith(prefijo) or par not in pares:
            continue
        if corte != prefijo:
            if len(corte) != 8 or not corte.isdecimal():
                continue
            try:
                date.fromisoformat(corte)
            except ValueError:
                continue
        valor = row["producto"].strip()
        encontrados[par] = None if par in encontrados or valor in VACIOS else valor
    return encontrados


def publicar(path, periodo, entrega, poblacion, maestra):
    mes = date.fromisoformat(periodo + "-01")
    anterior = (mes - timedelta(days=1)).strftime("%Y-%m")
    meta = json.loads((entrega / "delivery.json").read_text())
    csv_path = entrega / "resultado_prueba.csv"
    firma = huella(csv_path)
    if (firma != meta["sha256"] or meta["file"] != csv_path.name
            or meta["model_version"] != "1"):
        raise ValueError("Entrega incompatible con el manifiesto v1.")
    claves = set()
    for row in filas(poblacion):
        clave = row[CLIENTE], row[ORIGINAL], row[ACTUAL]
        if (row["fecha_var_rpta_alt"] != mes.strftime("%Y%m") or clave in claves
                or any(not parte or "#" in parte for parte in clave)):
            raise ValueError("Periodo o clave de población inválidos.")
        claves.add(clave)
    if len(claves) != meta["rows"] or not claves:
        raise ValueError("La población difiere de la entrega.")
    sello = huella(maestra)
    identidad = hashlib.sha256(json.dumps(
        [periodo, meta, sello, huella(poblacion)], sort_keys=True
    ).encode()).hexdigest()
    preparar(path)
    with conexion(path) as db:
        previo = db.execute("SELECT id FROM lotes WHERE huella=?", (identidad,)).fetchone()
        if previo:
            return previo["id"]
    mapa = productos(maestra, anterior, {(c, a) for c, _, a in claves})
    with conexion(path) as db:
        db.execute("BEGIN IMMEDIATE")
        lote = db.execute("""
            INSERT INTO lotes(periodo,version,huella,mes_producto) VALUES (?,?,?,?)
            ON CONFLICT(huella) DO NOTHING RETURNING id
        """, (periodo, meta["model_version"], identidad, anterior)).fetchone()
        if lote is None:
            return db.execute("SELECT id FROM lotes WHERE huella=?", (identidad,)).fetchone()[0]
        positivos = 0
        for row in filas(csv_path):
            clave = tuple(row["ID"].split("#"))
            score, clase = float(row["Prob_uno"]), int(row["var_rpta_alt"])
            if clave not in claves or not 0 <= score <= 1 or clase != int(score >= meta["threshold"]):
                raise ValueError("Clave, score o clasificación inválidos.")
            claves.remove(clave)
            positivos += clase
            db.execute("INSERT INTO scores(lote,cliente,original,actual,producto,score,clase) "
                       "VALUES (?,?,?,?,?,?,?)",
                       (lote[0], *clave, mapa.get((clave[0], clave[2])), score, clase))
        if claves or positivos != meta["positive"] or huella(csv_path) != firma or huella(maestra) != sello:
            raise ValueError("Falló la conciliación del lote.")
        return lote[0]
