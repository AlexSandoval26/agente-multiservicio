"""EDA incremental: análisis por etapas y síntesis de hallazgos."""

import argparse
import json
import platform
import shlex
import sys
from importlib.metadata import version
from io import BytesIO, StringIO
from pathlib import Path

from shared.provenance import code_hashes
from shared.report_paths import DISTRIBUTIONS_TEMPLATE, EDA, eda_file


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
        "scope": "Solo datos sintéticos.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw"), help="Directorio de fuentes.")
    parser.add_argument("--output", type=Path, default=EDA, help="Raíz de las etapas numeradas del EDA.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-env", action="store_true", help="Verificar el entorno sin leer las fuentes.")
    mode.add_argument("--inventory", action="store_true", help="Inventariar CSV y contrastarlos con Metadata.xlsx.")
    mode.add_argument("--quality", action="store_true", help="Medir calidad, claves y cruces candidatos.")
    mode.add_argument("--distributions", action="store_true", help="Resumir distribuciones y generar gráficos Plotly.")
    mode.add_argument("--findings", action="store_true", help="Analizar respuesta, tiempo y contexto usando también los informes R01–R03.")
    mode.add_argument("--render-html", action="store_true", help="Regenerar el HTML desde distributions.json en --output.")
    parser.add_argument("--chunk-size", type=int, default=100_000, help="Filas por bloque de lectura (predeterminado: 100000).")
    args = parser.parse_args()
    if args.check_env:
        print(json.dumps(check_environment(), ensure_ascii=False, indent=2))
    elif args.render_html:
        from exploration.plots import html

        if args.output.resolve().is_relative_to(args.input.resolve()):
            parser.error("La salida debe estar fuera del directorio de fuentes.")
        try:
            report = json.loads(eda_file(args.output, "distributions").read_text(encoding="utf-8"))
            content = html(report, args.input)
            eda_file(args.output, "distributions", "html").write_text(content, encoding="utf-8")
        except (ValueError, OSError, KeyError) as error:
            parser.error(str(error))
        print(json.dumps({"sources": len(report["tables"]), "charts": report["summary"]["charts"], "statistics_recomputed": False}))
    elif args.inventory or args.quality or args.distributions or args.findings:
        if args.findings:
            from exploration.findings import findings as run, markdown
            name = "findings"
            modules = ("inventory.py", "quality.py", "relationships.py", "response.py", "temporal.py", "context.py", "findings.py")
        elif args.inventory:
            from exploration.inventory import inventory as run, markdown
            name, modules = "inventory", ("inventory.py",)
        elif args.quality:
            from exploration.quality import quality as run, markdown
            name, modules = "quality", ("inventory.py", "quality.py", "relationships.py")
        else:
            from exploration.distributions import distributions as run
            from exploration.plots import html
            name, modules = "distributions", ("inventory.py", "quality.py", "relationships.py", "distributions.py", "plots.py")

        if args.chunk_size <= 0:
            parser.error("--chunk-size debe ser positivo.")
        if args.output.resolve().is_relative_to(args.input.resolve()):
            parser.error("La salida debe estar fuera del directorio de fuentes.")
        try:
            report = run(args.input, args.chunk_size, args.output) if args.findings else run(args.input, args.chunk_size)
        except (ValueError, OSError) as error:
            parser.error(str(error))
        report["reproduce_command"] = shlex.join(["uv", "run", "--locked", "--project", "services/propensity", "python", *sys.argv])
        sources = [f"exploration/{module}" for module in modules]
        if args.distributions:
            sources.append(DISTRIBUTIONS_TEMPLATE)
        report["code_sha256"] = code_hashes("eda.py", "shared/report_paths.py", *sources)
        report["input"] = str(args.input)
        result = eda_file(args.output, name)
        report["output"] = str(result.parent)
        result.parent.mkdir(parents=True, exist_ok=True)
        result.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
        if args.distributions:
            result.with_suffix(".html").write_text(html(report, args.input), encoding="utf-8")
        else:
            result.with_suffix(".md").write_text(markdown(report), encoding="utf-8")
        print(json.dumps(report["summary"], ensure_ascii=False, indent=2))
    else:
        parser.error("Use --inventory, --quality, --distributions, --render-html --findings o --check-env.")


if __name__ == "__main__":
    main()
