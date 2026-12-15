"""Publicación, vigencia, aislamiento y evidencia del contexto."""

import copy

import pytest

from carga.contexto import publicar_contexto
from consultas.contexto import consultar_contexto
from consultas.registro import historial
from preparar_demo_contexto import CLIENTE, HUELLA, seed
from shared.base import conexion, preparar
from shared.referencias import identificar


def test_contexto_vigente_y_consulta_reproducible(entorno):
    path, log = entorno
    version = seed(path)
    assert seed(path) == version
    key = preparar(path)
    consulta = consultar_contexto(path, log, key, "http", "consultar_contexto_cobranza",
                                 cliente=CLIENTE, periodo="2024-01")
    assert len(consulta[1]["obligaciones"]) == 3
    args = dict(cliente=CLIENTE, obligacion_id=identificar(CLIENTE, "demo", "0081"))
    status, answer = consultar_contexto(path, log, key, "mcp", "consultar_elegibilidad",
                                       fecha="2024-01-15", **args)
    assert status == 200 and answer["estado"] == "vigente"
    assert consultar_contexto(path, log, key, "http", "consultar_elegibilidad",
                             fecha="2024-01-21", **args)[1]["estado"] == "sin_verificar"
    assert consultar_contexto(path, log, key, "http", "consultar_elegibilidad",
                             fecha="2024-01-15", **(args | {"cliente": "ajeno"}))[0] == 404
    assert historial(path, log, {"id": answer["consulta"]})[0]["respuesta"] == answer


def test_importacion_invalida_no_reemplaza_contexto(entorno):
    path, _ = entorno
    version = seed(path)
    payload = {"cliente": CLIENTE, "original": "demo", "actual": "0081", "hechos": {
        "saldo_capital": {"valor": 0, "fecha": "2023-12-31", "corte": "2023-12-31", "fuente": "control"},
    }}
    good = {"periodo": "2024-01", "lote_huella": HUELLA, "sintetico": True, "filas": [payload]}
    bad = copy.deepcopy(good)
    bad["filas"][0]["hechos"]["saldo_capital"]["corte"] = "2024-01-01"
    with pytest.raises(ValueError):
        publicar_contexto(path, bad)
    with conexion(path) as db:
        assert db.execute("SELECT MAX(id) FROM contextos").fetchone()[0] == version
