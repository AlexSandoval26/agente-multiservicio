"""Gráficos desde estadísticas agregadas; un único HTML sin CDN."""

from html import escape
import hashlib
import json
from pathlib import Path
from string import Template

import pandas as pd
import plotly.express as px
from plotly.offline import get_plotlyjs

from exploration.distributions import fields_for
from exploration.inventory import read_dictionary
from exploration.quality import label
from shared.report_paths import DISTRIBUTIONS_TEMPLATE


def numeric_figure(variable):
    histogram = variable["histogram"]
    if not histogram:
        return None
    edges = histogram["edges"]
    data = pd.DataFrame({
        "Centro": [(left + right) / 2 for left, right in zip(edges, edges[1:])],
        "Frecuencia": histogram["counts"], "Desde": edges[:-1], "Hasta": edges[1:],
    })
    figure = px.bar(data, x="Centro", y="Frecuencia", hover_data=["Desde", "Hasta"], title=variable["name"])
    figure.update_traces(width=[right - left for left, right in zip(edges, edges[1:])])
    figure.update_layout(xaxis_title=variable["name"], bargap=0)
    return figure


def categorical_figure(variable, limit=20):
    frequencies = variable["frequencies"]
    if not frequencies:
        return None
    data = [{"Categoría": repr(item["value"]), "Frecuencia": item["count"]} for item in frequencies[:limit]]
    if len(frequencies) > limit:
        data.append({"Categoría": "Resto (agrupado)", "Frecuencia": sum(item["count"] for item in frequencies[limit:])})
    figure = px.bar(pd.DataFrame(data), x="Categoría", y="Frecuencia", title=variable["name"])
    figure.update_xaxes(categoryorder="array", categoryarray=[item["Categoría"] for item in data])
    return figure


def summary_table(table, fields):
    rows = []

    def add_row(name, kind, detail):
        description = fields.get(name, {}).get("comment", "").strip() or "Sin descripción"
        cells = (name, description, kind, detail)
        rows.append("<tr>" + "".join(f"<td>{escape(cell)}</td>" for cell in cells) + "</tr>")

    for variable in table["variables"]:
        if variable["kind"] == "numeric":
            stats = variable["statistics"]
            detail = "Sin valores finitos"
            if stats:
                detail = (f"Mín. {stats['minimum']:.6g} · Mediana {stats['median']:.6g} · "
                          f"Máx. {stats['maximum']:.6g} · Extremos IQR {stats['iqr_outlier_count']}")
            add_row(variable["name"], "Numérica", detail)
        else:
            add_row(variable["name"], "Categórica", f"{len(variable['frequencies'])} categorías")
    for name, reason in table["excluded_columns"].items():
        add_row(name, "Excluido", reason)
    return ('<div class="table-wrap"><table class="variable-summary"><thead><tr>'
            '<th>Campo</th><th>Descripción</th><th>Tipo</th><th>Resumen o motivo de exclusión</th>'
            '</tr></thead><tbody>' + "".join(rows) + "</tbody></table></div>")


def html(report, source=None):
    dictionary = {}
    if source is not None:
        workbook = source / report["dictionary"]["file"]
        if workbook.is_file() and hashlib.sha256(workbook.read_bytes()).hexdigest() == report["dictionary"]["sha256"]:
            dictionary = read_dictionary(workbook)
    parts, charts = [], 0
    for index, table in enumerate(report["tables"]):
        parts.append(f'<details class="source" id="source-{index}"><summary>{escape(label(table["file"]))} — {table["rows"]} filas · {len(table["variables"])} variables analizadas</summary>')
        fields = fields_for(Path(table["file"]), dictionary)
        parts.append(summary_table(table, fields))
        for position, variable in enumerate(table["variables"]):
            figure = numeric_figure(variable) if variable["kind"] == "numeric" else categorical_figure(variable)
            if figure is not None:
                identifier = f"figure-{index}-{position}"
                payload = figure.to_json().replace("&", "\\u0026").replace("<", "\\u003c")
                parts.append(f'<div class="plotly-graph-div" data-figure="{identifier}" data-state="pending"></div>')
                parts.append(f'<script type="application/json" id="{identifier}">{payload}</script>')
                charts += 1
        parts.append("</details>")
    if charts != report["summary"]["charts"]:
        raise ValueError("El número de gráficos no coincide con el informe de distribuciones.")
    template = DISTRIBUTIONS_TEMPLATE
    canonical = json.dumps(report, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    definitions = "".join(f"<li>{escape(text)}</li>" for text in report["definitions"])
    return Template(template.read_text(encoding="utf-8")).substitute(
        body="\n".join(parts), definitions=definitions, plotly=get_plotlyjs(),
        sources=len(report["tables"]), charts=charts,
        data_sha256=hashlib.sha256(canonical.encode()).hexdigest(),
        renderer_sha256=hashlib.sha256(Path(__file__).read_bytes() + template.read_bytes()).hexdigest(),
    )
