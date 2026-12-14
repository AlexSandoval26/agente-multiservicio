"""Publica un artefacto de contexto en la SQLite local de cobranza."""

import argparse
import hashlib
import json
from pathlib import Path

from carga.contexto import publicar_contexto
from shared.base import ruta_base


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artefacto", type=Path)
    args = parser.parse_args()
    archivo = args.artefacto.read_bytes()
    manifiesto = json.loads(args.artefacto.with_suffix(".manifest.json").read_text())
    if hashlib.sha256(archivo).hexdigest() != manifiesto["sha256"]:
        parser.error("La huella del artefacto difiere del manifiesto.")
    documento = json.loads(archivo)
    if documento["periodo"] != manifiesto["periodo"] or len(documento["filas"]) != manifiesto["filas"]:
        parser.error("El contenido no concilia con el manifiesto.")
    version = publicar_contexto(ruta_base(), documento)
    print(f"Contexto {version} disponible para {documento['periodo']}.")


if __name__ == "__main__":
    main()
