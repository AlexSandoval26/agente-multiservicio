"""Cierre del EDA. Comprobar las fuentes comunes antes de sintetizar R01–R06."""

import json
import platform
import resource
from importlib.metadata import version

from exploration.context import context
from exploration.quality import label
from exploration.response import response
from exploration.temporal import temporal
from shared.provenance import fingerprint
from shared.report_paths import STAGES, eda_file
from shared.schema import EVENT, PERIOD, TARGET


def prior_reports(source, output):
    paths = [eda_file(output, name) for name in ("inventory", "quality", "distributions")]
    reports = [json.loads(p.read_text(encoding="utf-8")) for p in paths]
    csvs = {p.relative_to(source).as_posix(): fingerprint(p, source)["sha256"] for p in source.rglob("*.csv")}
    books = list(source.rglob("Metadata.xlsx"))
    if len(books) != 1:
        raise ValueError("Se requiere un único Metadata.xlsx.")
    book = fingerprint(books[0], source)
    rows = {t["file"]: t["rows"] for t in reports[0]["tables"]}
    for report in reports:
        tables = report["tables"]
        if (len(tables) != len(csvs) or {t["file"]: t["sha256"] for t in tables} != csvs
                or {t["file"]: t["rows"] for t in tables} != rows
                or report["dictionary"]["sha256"] != book["sha256"]):
            raise ValueError("Fuentes o filas diferentes. Vuelva a ejecutar R01–R03.")
    return (*reports, [fingerprint(p, output) for p in paths])


def findings(source, chunk_size, output):
    inventory, quality, distributions, evidence = prior_reports(source, output)
    tables = {t["file"]: t for t in inventory["tables"]}
    training = [name for name in tables if name.endswith("_trtest.csv")]
    outside = [name for name in tables if name.endswith("_oot.csv")]
    if len(training) != 1 or len(outside) != 1:
        raise ValueError("Se requiere una base _trtest.csv y una _oot.csv.")
    train, oot = training[0], outside[0]
    fields = inventory["dictionary"]["sheets"].get(tables[train]["dictionary_sheet"], {})
    result = response(source / train, fields, chunk_size)
    total = result["balance"]
    for groups in result["crosses"].values():
        for key in ("rows", "one", "zero", "outside_domain"):
            if sum(group[key] for group in groups.values()) != total[key]:
                raise ValueError("Cruce de respuesta incompleto.")

    periods, columns = {}, {}
    for name, table in tables.items():
        columns[name] = [c["name"] for c in table["columns"]]
        check = temporal(source / name, columns[name], chunk_size)
        if check is not None:
            if sum(check["months"].values()) + check["invalid_period"] != table["rows"]:
                raise ValueError(f"Cobertura temporal incompleta en {name}.")
            periods[name] = check
    monthly = {k: v["rows"] for k, v in result["crosses"][PERIOD].items() if k != "Sin mes válido"}
    if total["rows"] != tables[train]["rows"] or monthly != periods[train]["months"]:
        raise ValueError("La respuesta no concilia con el inventario y la cobertura mensual.")
    if PERIOD not in columns[oot] or TARGET in columns[oot]:
        raise ValueError("Revise el esquema de la base fuera de tiempo.")

    agent = context(inventory, result["crosses"])
    return {
        "requirement": "R01–R06", "python": platform.python_version(), "pandas": version("pandas"),
        "chunk_size": chunk_size, "peak_process_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024,
        "sampling": "Todas las filas originales, sin deduplicar ni unir.", "evidence": evidence,
        "inventory": inventory["summary"], "quality": quality["summary"], "distributions": distributions["summary"],
        "training": train, "oot": oot, "response": result, "periods": periods, "context": agent,
        "missing_in_oot": sorted(set(columns[train]) - set(columns[oot])),
        "prior_coverage": {j["right"]: j["coverage"] for j in quality["joins"]
                           if j["left"] == oot and j["months_before_target"] == 1},
        "summary": {**total, **result["review"], "dated_sources": len(periods),
                    "rows_over_three": agent["rows_over_three"]},
    }


def percent(rate):
    return "Sin base" if rate is None else f"{rate:.2%}".replace(".", ",")


def markdown(report):
    inv, quality, dist = report["inventory"], report["quality"], report["distributions"]
    r, total = report["response"], report["summary"]
    lines = [
        "# Hallazgos del EDA", "",
        "## Estructura y calidad · R01–R03", "",
        f"- [Inventario](../{STAGES['inventory']}/inventory.md) de {inv['csv_files']} CSV. Revisar los tipos de {inv['columns_to_review']} columnas.",
        f"- [Calidad](../{STAGES['quality']}/quality.md). En {quality['tables_with_duplicate_keys']} fuentes se repiten claves mensuales. "
        f"{quality['joins_with_expansion']} de {quality['join_checks']} cruces agregan filas.",
        f"- [Distribuciones](../{STAGES['distributions']}/distributions.html) de {dist['charts']} variables. "
        f"{dist['numeric_variables_with_iqr_outliers']} numéricas tienen extremos según el rango intercuartílico. Se conservaron.",
        "", "## Respuesta · R04", "",
        f"En `{label(report['training'])}` hay {total['rows']} filas. "
        f"{total['one']} con 1, {total['zero']} con 0 y {total['outside_domain']} fuera del dominio.",
        f"El porcentaje de 1 es {percent(total['one_rate'])} sobre etiquetas binarias. "
        "Se cuentan filas, sin deduplicar. Las asociaciones son descriptivas.",
        "", "| Tipo de respuesta | Descripción del diccionario | Etiqueta 0 | Etiqueta 1 |", "| --- | --- | ---: | ---: |",
    ]
    for event, counts in r["crosses"][EVENT].items():
        description = next((line.split(event + ":", 1)[1].strip() for line in r["definitions"][EVENT].splitlines()
                            if event and event + ":" in line), "Sin descripción")
        lines.append(f"| {event} | {description} | {counts['zero']} | {counts['one']} |")
    lines += ["", "Antes de entrenar, aclarar cómo tratar el interés sin aceptación y la oferta desconocida.",
              "", "| Grupo | Filas | % de 1 |", "| --- | ---: | ---: |"]
    for key in ("rango_mora", PERIOD):
        for value, counts in r["crosses"].get(key, {}).items():
            lines.append(f"| {key} · {value} | {counts['rows']} | {percent(counts['one_rate'])} |")
    lines += ["", "## Tiempo · R05", "", "La muestra de envío no se usa como respuesta. "
              "La cobertura compara las claves de la base sin etiqueta (OOT) con el mes previo.",
              "", "| Fuente | Meses observados | Periodos inválidos | Cobertura OOT |", "| --- | --- | ---: | ---: |"]
    for name, check in report["periods"].items():
        months = list(check["months"])
        window = f"{months[0]}–{months[-1]} ({len(months)})" if len(months) > 1 else next(iter(months), "Sin meses válidos")
        coverage = percent(report["prior_coverage"][name]) if name in report["prior_coverage"] else "—"
        lines.append(f"| {label(name)} | {window} | {check['invalid_period']} | {coverage} |")
    lines.append("")
    for check in report["periods"].values():
        for name, counts in check["dates"].items():
            if counts["after_month"]:
                lines.append(f"- En {counts['after_month']} filas, `{name}` es posterior al mes de corte.")
    lines += ["", f"Faltan {len(report['missing_in_oot'])} campos de la base etiquetada en OOT. "
              "El tipo de respuesta, la aplicación y los pagos del mes objetivo presentan riesgo de fuga. "
              "Confirmar qué datos se conocían antes del corte.",
              "", "## Contexto del agente · R06", "",
              "| Campos candidatos documentados | Base etiquetada | OOT |", "| --- | ---: | ---: |"]
    agent = report["context"]
    for need, fields in agent["documented"][report["training"]].items():
        oot = agent["documented"][report["oot"]][need]
        lines.append(f"| {need} | {len(fields)} | {len(oot)} |")
    lines.append("")
    if agent["rows_over_three"] is not None:
        lines.append(f"- {agent['rows_over_three']} filas con `cant_alter_posibles` mayor que tres. "
                     "Confirmar cómo se cuenta antes de aplicar el límite de ofertas.")
    for need, matches in agent["term_matches"].items():
        if not matches:
            lines.append(f"- {need}. Sin coincidencias en la búsqueda por términos.")
    lines += ["", "El contraste es documental. Validar vigencia, restricciones y elegibilidad con negocio.",
              "", "[Evidencia](findings.json) con cruces, fechas, campos por fuente, términos de búsqueda y huellas.", ""]
    return "\n".join(lines)
