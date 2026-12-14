"""Consultar las llamadas por identificador, fecha UTC, operación o estado."""
import argparse
import json

from consultas.registro import historial
from shared.base import ruta_base, ruta_fallos

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for nombre in ("id", "fecha", "operacion", "estado"):
        parser.add_argument("--" + nombre)
    for item in historial(ruta_base(), ruta_fallos(), vars(parser.parse_args())):
        print(json.dumps(item, ensure_ascii=False))
