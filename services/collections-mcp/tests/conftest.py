import csv
import hashlib
import json

import pytest

from carga.lotes import ACTUAL, CLIENTE, ORIGINAL


def escribir(path, campos, filas):
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(campos)
        writer.writerows(filas)


@pytest.fixture
def entrega(tmp_path):
    def crear(periodo="2024-01", obligaciones=("01", "02", "03", "04")):
        folder = tmp_path / periodo
        folder.mkdir(exist_ok=True)
        csv_path = folder / "resultado_prueba.csv"
        claves = [("cliente-demo", "origen", a) for a in obligaciones]
        claves.append(("otro-demo", "privada", "otra"))
        escribir(csv_path, ["ID", "var_rpta_alt", "Prob_uno"],
                 [("#".join(key), 1, "0.77700") for key in claves])
        meta = dict(file=csv_path.name, sha256=hashlib.sha256(csv_path.read_bytes()).hexdigest(),
                    rows=len(claves), positive=len(claves), threshold=0.5, model_version="1")
        (folder / "delivery.json").write_text(json.dumps(meta))
        poblacion, maestra = folder / "poblacion.csv", folder / "maestra.csv"
        escribir(poblacion, [CLIENTE, ORIGINAL, ACTUAL, "fecha_var_rpta_alt"],
                 [(*key, periodo.replace("-", "")) for key in claves])
        escribir(maestra, [CLIENTE, ACTUAL, "fecha_corte", "producto"],
                 [("cliente-demo", a, "20231231", "TARJETA") for a in ["01", "02", "03", "03"]]
                 + [("cliente-demo", "04", "202312", ""), ("cliente-demo", "04", "202401", "OTRO")])
        return periodo, folder, poblacion, maestra
    return crear


@pytest.fixture
def entorno(tmp_path, monkeypatch):
    db = tmp_path / "local.sqlite"
    log = tmp_path / "fallos.jsonl"
    for key, value in {"DB": db, "LOG": log}.items():
        monkeypatch.setenv("COBRANZA_" + key, str(value))
    return db, log
