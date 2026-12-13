"""Entrada del EDA; por ahora solo verifica el entorno con datos sintéticos."""

import argparse
import json
import platform
from importlib.metadata import version
from io import BytesIO, StringIO
from pathlib import Path


def check_environment():
    import pandas as pd
    import plotly.express as px

    data = pd.read_csv(StringIO("grupo,valor\na,1\na,2\nb,4\n"))
    totals = data.groupby("grupo", as_index=False)["valor"].sum()
    if totals["valor"].tolist() != [3, 4]:
        raise RuntimeError("Falló la agrupación de datos sintéticos.")
    excel = BytesIO()
    data.to_excel(excel, index=False, engine="openpyxl")
    excel.seek(0)
    if not pd.read_excel(excel, engine="openpyxl").equals(data):
        raise RuntimeError("Falló la lectura de Excel sintético.")
    html = px.bar(totals, x="grupo", y="valor").to_html(include_plotlyjs=True)
    if "Plotly.newPlot" not in html:
        raise RuntimeError("Falló la generación del gráfico HTML.")
    return {
        "python": platform.python_version(),
        "packages": {name: version(name) for name in ("pandas", "openpyxl", "plotly")},
        "checks": ["CSV y agrupación", "Excel", "gráfico HTML"],
        "status": "ok",
        "scope": "Solo datos sintéticos; EDA pendiente.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw"), help="Directorio de fuentes.")
    parser.add_argument("--output", type=Path, default=Path("data/eda"), help="Directorio de resultados.")
    parser.add_argument("--check-env", action="store_true", help="Verificar el entorno sin leer las fuentes.")
    args = parser.parse_args()
    if args.check_env:
        print(json.dumps(check_environment(), ensure_ascii=False, indent=2))
    else:
        parser.error("El análisis está pendiente de T03–T10. Use --check-env para verificar el entorno.")


if __name__ == "__main__":
    main()
