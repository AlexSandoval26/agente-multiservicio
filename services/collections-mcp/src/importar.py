"""Publicar una entrega local. Ejecutar con --help para ver las fuentes."""
import argparse
from pathlib import Path

from carga.lotes import publicar
from shared.base import ROOT, ruta_base

RAW = ROOT / "data/raw/prueba-analitica-modelo-opciones-de-pago-season-3"

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--periodo", required=True)
    parser.add_argument("--entrega", type=Path, default=ROOT / "reports/005-optimizacion/final")
    parser.add_argument("--poblacion", type=Path, default=RAW / "prueba_op_base_pivot_var_rpta_alt_enmascarado_oot.csv")
    parser.add_argument("--maestra", type=Path, default=RAW / "prueba_op_maestra_cuotas_pagos_mes_hist_enmascarado_completa.csv")
    args = parser.parse_args()
    lote = publicar(ruta_base(), args.periodo, args.entrega, args.poblacion, args.maestra)
    print(f"Lote {lote} disponible para {args.periodo}.")
