"""Conciliar la publicación de enero con la entrega v1 sin imprimir claves."""
import csv
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from shared.base import ROOT, conexion, ruta_base


def comprobar():
    entrega = ROOT / "reports/005-optimizacion/final"
    meta = json.loads((entrega / "delivery.json").read_text())
    with (entrega / meta["file"]).open("rb") as stream:
        assert hashlib.file_digest(stream, "sha256").hexdigest() == meta["sha256"]
    with conexion(ruta_base()) as db:
        lote = db.execute("SELECT * FROM lotes ORDER BY periodo DESC,id DESC LIMIT 1").fetchone()
        assert (lote["periodo"], lote["version"], lote["mes_producto"]) == ("2024-01", "1", "2023-12")
        valores = {(r["cliente"], r["original"], r["actual"]): (r["score"], r["clase"])
                   for r in db.execute("SELECT * FROM scores WHERE lote=?", (lote["id"],))}
        total = len(valores)
        with (entrega / meta["file"]).open() as stream:
            for row in csv.DictReader(stream):
                assert valores.pop(tuple(row["ID"].split("#"))) == (float(row["Prob_uno"]), int(row["var_rpta_alt"]))
        assert not valores and total == meta["rows"]
        productos = db.execute("SELECT count(producto) FROM scores WHERE lote=?", (lote["id"],)).fetchone()[0]
    print(json.dumps(dict(periodo="2024-01", version="1", filas_conciliadas=total,
                          con_producto=productos, sin_producto=total-productos)))


if __name__ == "__main__":
    comprobar()
