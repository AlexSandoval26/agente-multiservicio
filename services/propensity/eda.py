"""EDA incremental: verificación del entorno e inventario R01."""

import argparse
import json
import platform
import shlex
import sys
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
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-env", action="store_true", help="Verificar el entorno sin leer las fuentes.")
    mode.add_argument("--inventory", action="store_true", help="Inventariar CSV y contrastarlos con Metadata.xlsx.")
    parser.add_argument("--chunk-size", type=int, default=100_000, help="Filas por bloque de lectura (predeterminado: 100000).")
    args = parser.parse_args()
    if args.check_env:
        print(json.dumps(check_environment(), ensure_ascii=False, indent=2))
    elif args.inventory:
        from inventory import fingerprint, inventory, markdown

        if args.chunk_size <= 0:
            parser.error("--chunk-size debe ser positivo.")
        if args.output.resolve().is_relative_to(args.input.resolve()):
            parser.error("La salida debe estar fuera del directorio de fuentes.")
        try:
            report = inventory(args.input, args.chunk_size)
        except (ValueError, OSError) as error:
            parser.error(str(error))
        report["reproduce_command"] = shlex.join(["uv", "run", "--locked", "--project", "services/propensity", "python", *sys.argv])
        service = Path(__file__).resolve().parent
        report["code_sha256"] = {
            name: fingerprint(service / name, service)["sha256"]
            for name in ("eda.py", "inventory.py", "uv.lock")
        }
        report["input"] = str(args.input)
        report["output"] = str(args.output)
        args.output.mkdir(parents=True, exist_ok=True)
        (args.output / "inventory.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (args.output / "inventory.md").write_text(markdown(report), encoding="utf-8")
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    else:
        parser.error("Use --inventory o --check-env. El EDA restante está pendiente de T04–T10.")


if __name__ == "__main__":
    main()
