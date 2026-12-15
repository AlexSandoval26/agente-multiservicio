"""Publica un lote sintético para probar el sondeo por MCP."""

import argparse

from carga.contexto import publicar_contexto
from shared.base import conexion, preparar, ruta_base

PERIODO = "2024-01"
CLIENTE = "sintetico_sondeo"
CLIENTE_SIN_SONDEO = "sintetico_sin_sondeo"
CLIENTE_POR_ID = "100008"
HUELLA = "008-proactivo-demo-v3"


def seed(path, *, contrato_historico=False):
    preparar(path)
    with conexion(path) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT OR IGNORE INTO lotes(periodo,version,huella,mes_producto) VALUES (?,?,?,?)",
                   (PERIODO, "008-demo", HUELLA, "2023-12"))
        lote = db.execute("SELECT id FROM lotes WHERE huella=?", (HUELLA,)).fetchone()[0]
        db.executemany(
            "INSERT OR IGNORE INTO scores(lote,cliente,original,actual,producto,score,clase) VALUES (?,?,?,?,?,?,?)",
            [(lote, CLIENTE, "demo", number, "Tarjeta", score, 1) for number, score in
             (("0042", 0.92), ("0081", 0.81), ("0003", 0.50))]
            + [(lote, CLIENTE_SIN_SONDEO, "demo", "0091", "Tarjeta", 0.45, 0),
               (lote, CLIENTE_POR_ID, "demo", "0075", "Tarjeta", 0.79, 1)],
        )
    documento = {
        "periodo": PERIODO, "lote_huella": HUELLA, "sintetico": True,
        "filas": [
            {"cliente": CLIENTE, "original": "demo", "actual": "0042",
             "elegibilidad": [{"desde": "2024-01-01", "hasta": "2024-01-31", "estado": "restringida",
                              "motivo": "opcion_reciente", "fuente": "simulacion_008"}]},
            {"cliente": CLIENTE, "original": "demo", "actual": "0081",
             "hechos": {"saldo_capital": {"valor": 120000, "corte": "2023-12-31", "fuente": "simulacion_008"}},
             "antecedentes": [{"opcion": "op_demo", "fecha": "2023-12-20", "fuente": "simulacion_008",
                               "exposicion": "confirmada"}],
             "elegibilidad": [{"desde": "2024-01-01", "hasta": "2024-01-20", "estado": "vigente",
                              "fuente": "simulacion_008", "opciones": [{"id": "op_demo", "cuota": 80000, "moneda": "COP"}]}]},
            {"cliente": CLIENTE, "original": "demo", "actual": "0003"},
            {"cliente": CLIENTE_SIN_SONDEO, "original": "demo", "actual": "0091",
             "hechos": {"saldo_capital": {"valor": 90000, "corte": "2023-12-31", "fuente": "simulacion_008"}}},
            {"cliente": CLIENTE_POR_ID, "original": "demo", "actual": "0075",
             "hechos": {"saldo_capital": {"valor": 75000, "corte": "2023-12-31", "fuente": "simulacion_008"}},
             "elegibilidad": [{"desde": "2024-01-01", "hasta": "2024-01-20", "estado": "vigente",
                              "fuente": "simulacion_008", "opciones": [{"id": "op_demo", "cuota": 50000,
                              "moneda": "COP", "preaprobada": True, "cuota_referencia": 65000}]}]},
        ],
    }
    if contrato_historico:
        documento["sintetico"] = False
        for fila in documento["filas"]:
            fila.pop("elegibilidad", None)
    return publicar_contexto(path, documento)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contrato-historico", action="store_true",
                        help="Usa datos ficticios sin elegibilidad vigente para probar el arranque normal.")
    args = parser.parse_args()
    version = seed(ruta_base(), contrato_historico=args.contrato_historico)
    print(f"Datos ficticios disponibles. Versión {version}.")
