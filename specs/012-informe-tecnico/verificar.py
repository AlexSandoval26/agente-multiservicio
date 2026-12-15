"""Concilia las ejecuciones locales de la 012 y genera las figuras cuantitativas."""
import csv
import json
import re
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import Mock

from PIL import Image, ImageDraw, ImageFont
import yaml

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports"
MODEL = REPORTS / "005-optimizacion"
DEMO = REPORTS / "008-agente-conversacional"
RUNS = REPORTS / "009-cierre-evaluacion-agente"
DOC = ROOT / "docs/informe-tecnico.md"
FIGURES = DOC.parent / "figuras"
sys.path.insert(0, str(ROOT / "services/collections-mcp/src"))
sys.path.insert(0, str(ROOT / "services/conversational-agent/src"))
from conversation.proactive import assess_opening
from shared.referencias import descomponer


def read(path):
    return json.loads(path.read_text())


def experiment_inventory():
    database = REPORTS / "003-experimentos/mlflow.db"
    with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
        entries = db.execute("""
            SELECT e.name, r.status, count(*)
            FROM runs r JOIN experiments e USING(experiment_id)
            WHERE e.name GLOB '[0-9][0-9]-*' AND r.lifecycle_stage='active'
            GROUP BY e.name, r.status ORDER BY e.name
        """).fetchall()
        finished = {int(name[:2]): count for name, status, count in entries if status == "FINISHED"}
        assert list(finished) == list(range(1, 21))
        assert sum(finished.values()) == 187
        assert sum(count for group, count in finished.items() if group <= 11) == 159
        assert [finished[i] for i in (9, 10, 11)] == [9, 12, 5]
        failed = sum(count for _, status, count in entries if status == "FAILED")
        copies = db.execute("""
            SELECT count(DISTINCT r.run_uuid) FROM runs r JOIN experiments e USING(experiment_id)
            JOIN tags t ON t.key='origin_run' AND t.value=r.run_uuid
            WHERE e.name='propensity-003'
        """).fetchone()[0]
        assert (copies, failed) == (30, 5)
        variants = db.execute("""
            SELECT p.value, leaves.value, trees.value, rate.value
            FROM runs r JOIN experiments e USING(experiment_id)
            JOIN tags p ON p.run_uuid=r.run_uuid AND p.key='control'
            JOIN params leaves ON leaves.run_uuid=r.run_uuid AND leaves.key='num_leaves'
            JOIN params trees ON trees.run_uuid=r.run_uuid AND trees.key='n_estimators'
            JOIN params rate ON rate.run_uuid=r.run_uuid AND rate.key='learning_rate'
            WHERE e.name='10-hyperparameter-tuning' AND r.status='FINISHED'
        """).fetchall()
        expected = {(code, leaves, trees, rate) for code in ("124", "125")
                    for leaves in ("15", "31")
                    for trees, rate in [("100", "0.05"), ("200", "0.05"), ("300", "0.03")]}
        assert set(variants) == expected
        print("MLflow por grupo", finished, "copias", copies, "fallos", failed, "ajustes", len(variants))


def comparisons():
    artifacts = REPORTS / "003-experimentos/artifacts"
    baseline = artifacts / "2805d261fac04836abae14bb2214f532/artifacts"
    population = read(baseline / "population.json")
    sample = population["train"]["after"]
    full = population["train"]["before"]
    validation = population["validation"]["after"]
    assert [(s["clients"], s["rows"], s["ones"]) for s in (sample, full, validation)] == [
        (38467, 70696, 34048), (192336, 350639, 168456), (82348, 117146, 57271)]
    summary = read(REPORTS / "001-eda/04-hallazgos/findings.json")["summary"]
    assert summary["interest_with_one"] == 19518 and summary["unknown_offer_with_zero"] == 278200
    recipe = read(MODEL / "final/freeze.json")["recipe"]
    report = DOC.read_text()
    columns = [name for branch in recipe["branches"].values() for name in branch["columns"]]
    assert len(columns) == 14 and all(f"`{name}`" in report for name in columns)
    assert recipe["params"] == {"num_leaves": 31, "n_estimators": 300, "learning_rate": 0.03}
    assert recipe["branches"]["woe"]["woe"]["folds"] == 5
    tuning = MODEL / "tuning-v1-0255506b2bb54548a8550d30d516da06"
    with (tuning / "comparison.csv").open() as source:
        trials = {row["recipe"]: row for row in csv.DictReader(source)}
    for control, title in [("124", "Primera alternativa"), ("125", "Segmento")]:
        for leaves in (15, 31):
            fields = [title, str(leaves)]
            for pair in ("100-500", "200-500", "300-300"):
                trial = trials[f"iv-{control}-{leaves}-{pair}:v1"]
                fields.append(f"{float(trial['f1']):.6f}".replace(".", ","))
            assert "| " + " | ".join(fields) + " |" in report
    chosen = trials[recipe["recipe"]]
    reference = trials[recipe["reference"]]
    assert round(float(chosen["f1"]) - float(reference["f1"]), 6) == 0.000008
    assert round(float(reference["f1_gap"]) - float(chosen["f1_gap"]), 6) == 0.005788
    assert abs(round(float(trials["iv-124-15-100-500:v1"]["f1_gap"]), 6)) == 0.000460
    with (REPORTS / "006-mejora-predictiva/a56e0e6d9758414e8a929f62524e4bda/comparison.csv").open() as source:
        retrospective, = [r for r in csv.DictReader(source) if r["name"] == "combinada"
                          and r["scale"] == "full" and r["month"] == "202312"]
    assert round(float(retrospective["f1"]), 6) == 0.675597
    print("Clientes y filas", [(s["clients"], s["rows"]) for s in (sample, full, validation)])
    print("Predictores conciliados", len(columns))

    def results(directory):
        with (directory / "comparison.csv").open() as source:
            rows = list(csv.DictReader(source))
        for record in rows:
            for prefix, size in [("train_", sample["rows"]), ("", validation["rows"])]:
                assert sum(float(record[prefix + key]) for key in ("tn", "fp", "fn", "tp")) == size
        return {r["code"]: r for r in rows}

    initial = results(baseline)
    assert len(initial) == 8
    rounds = [
        ("3fc037aae1104309af5684f18ee7121c", "EXP-011", "EXP-028", "Cobertura de otras deudas"),
        ("620e78009e8945adb16d6b0c9576835b", "EXP-028", "EXP-111", "Producto, gestión y mora"),
        ("9c1822180a4940b580ad00f286613364", "EXP-111", "EXP-125", "Segmento de la obligación"),
    ]
    gains = []
    for run, control, candidate, title in rounds:
        data = results(artifacts / run / "artifacts")
        start = float(data[control]["f1"])
        end = float(data[candidate]["f1"])
        assert f"{end:.6f}".replace(".", ",") in report
        gains.append((title, control, candidate, start, end))
    print("Comparaciones por ronda", gains)
    return initial, gains


def analytical_charts(initial, gains):
    image, draw, label = canvas(645, "Ocho configuraciones   /   F1 de noviembre de 2023")
    names = ["Constante", "Logística", "Logística · WoE clásico", "Logística · WoE cruzado",
             "XGBoost", "LightGBM", "CatBoost", "Random Forest"]
    label(20, 85, "Entrenamiento con 70.696 filas   ·   Validación con 117.146 filas", 21)
    for x, name in [(920, "Corte 0,5"), (1110, "Corte elegido")]:
        label(x, 136, name, 20, True, anchor="mm")
    for tick in range(55, 71, 5):
        x = 350 + (tick - 55) * 30
        draw.line((x, 157, x, 596), fill="#cdd6da")
        label(x, 136, f"0,{tick}", 18, anchor="mm")
    for index, name in enumerate(names):
        row = initial[f"EXP-{index:03}"]
        y = 182 + index * 56
        label(20, y, name, 21, name == "LightGBM")
        points = []
        for key, x, color in [("f1_half", 920, "#536779"), ("f1", 1110, "#08756e")]:
            value = float(row[key])
            label(x, y, f"{value:.5f}".replace(".", ","), 22, True, color, "mm")
            points.append((350 + (value - .55) * 3000, color))
        draw.line((points[0][0], y, points[1][0], y), fill="#a6c5c4", width=5)
        for pos, color in points:
            draw.ellipse((pos-9, y-9, pos+9, y+9), fill=color)
    label(20, 620, "Gris · corte fijo     Verde · corte que maximiza F1 para cada configuración en noviembre", 19)
    image.save(FIGURES / "algoritmos.png")

    image, draw, label = canvas(395, "Aporte de las variables   /   cambio en F1 de noviembre")
    label(20, 84, "Cada barra compara la nueva combinación con su control en la misma muestra.", 21)
    largest = max(end - start for _, _, _, start, end in gains)
    for index, (name, control, candidate, start, end) in enumerate(gains):
        y = 151 + index * 91
        label(20, y-12, name, 22, True)
        label(20, y+17, f"{control} → {candidate}", 19)
        draw.rectangle((410, y-13, 410 + 480 * (end-start) / largest, y+13), fill="#08756e")
        label(1190, y-12, f"+{end-start:.6f}".replace(".", ","), 23, True, anchor="rm")
        label(1190, y+17, f"{start:.6f} → {end:.6f}".replace(".", ","), 19, anchor="rm")
    image.save(FIGURES / "variables.png")


def editorial_share():
    body = DOC.read_text().split("## Anexo")[0]
    chapters = re.split(r"^## \d+\. .*?$", body, flags=re.M)[1:]
    counts = []
    for chapter in chapters:
        prose = re.sub(r"```.*?```", "", chapter, flags=re.S)
        prose = re.sub(r"^[|!#].*$", "", prose, flags=re.M)
        prose = re.sub(r"\[[^\]]+\]\([^)]+\)", "", prose)
        counts.append(len(re.findall(r"\w+(?:[.,]\d+)*", prose)))
    print("Palabras por capítulo", counts, f"Proporción analítica {counts[3]/sum(counts):.1%}")


def model_results():
    delivery = read(MODEL / "final/delivery.json")
    evaluation = read(MODEL / "final/evaluation.json")
    recipe = read(MODEL / "final/freeze.json")["recipe"]
    with (MODEL / "confirmation-v1-5c6f2a0d38ac4a139a847025aa6363c1/comparison.csv").open() as source:
        rows = {item["recipe"]: item for item in csv.DictReader(source)}
    base = rows["iv-125:v1"]
    chosen = rows[recipe["recipe"]]
    assert chosen["run"] == delivery["source_run"] == evaluation["identity"]["source_run"]
    assert chosen["variables"] == "14" and chosen["model"] == "lightgbm:v1"
    assert base["variables"] == chosen["variables"]
    assert [round(float(row["predict_seconds"]), 2) for row in (base, chosen)] == [0.49, 1.92]
    assert abs(float(chosen["f1_gap"])) < abs(float(base["f1_gap"]))
    metrics = evaluation["metrics"]
    assert [metrics[key] for key in ("tp", "fp", "fn", "tn")] == [40151, 32082, 6890, 21343]
    assert abs(metrics["f1"] - 2 * metrics["tp"] / (2 * metrics["tp"] + metrics["fp"] + metrics["fn"])) < 1e-12
    print("Receta y corte", recipe["recipe"], delivery["threshold"])
    print("Precisión, sensibilidad y F1 a 0,5", metrics["precision"], metrics["recall"], metrics["f1_half"])
    print("Brechas base y ajustada", base["f1_gap"], chosen["f1_gap"])
    return [float(base["f1"]), float(chosen["f1"]), metrics["f1"]], delivery["rows"]


def trace(rows):
    with sqlite3.connect(f"file:{DEMO}/agente-historico.sqlite?mode=ro", uri=True) as db:
        db.execute("ATTACH ? AS mcp", (f"file:{DEMO}/contexto-verificacion.sqlite?mode=ro",))
        query = """SELECT o.result, t.result, t.request_id, h.id
                   FROM openings o JOIN turns t USING(session_id) JOIN handoffs h USING(session_id)
                   WHERE json_extract(t.result, '$.comprobante') = h.id"""
        opening, result, request, receipt = next(db.execute(
            query + " AND json_extract(o.result, '$.periodo')='2024-01' ORDER BY t.rowid"))
        session = json.loads(opening)
        turn = json.loads(result)
        assert turn["sesion_cerrada"] and turn["estado"] == "transferencia_recibida"
        assert session["elegibilidad"] == "sin_verificar"
        assert session["corte"] == 0.7 and str(session["modelo_score"]) == "1"
        items = session["obligaciones"]
        assert Counter(item["motivo"] for item in items) == {"score_bajo": 15, "menor_propension": 2, "priorizada": 1}
        candidates = [item for item in items if item["score"] >= session["corte"]]
        assert sorted(item["score"] for item in candidates) == [0.77963, 0.77963, 0.78280]
        assert all(item["elegibilidad"] == "sin_verificar" for item in candidates)
        chosen, = [item for item in items if item["motivo"] == "priorizada"]
        assert session["seleccion"] == chosen["obligacion_id"]
        for key, operation in [(session["consulta"], "consultar_contexto_cobranza"),
                               (chosen["consulta"], "consultar_elegibilidad")]:
            assert db.execute("SELECT operacion, estado FROM consultas WHERE id=?", (key,)).fetchone() == (operation, "exito")
        batch, = db.execute("SELECT id FROM lotes WHERE periodo='2024-01' AND version='1'").fetchone()
        assert db.execute("SELECT count(*) FROM scores WHERE lote=?", (batch,)).fetchone()[0] == rows
        sql = "SELECT score FROM scores WHERE lote=? AND cliente=? AND original=? AND actual=?"
        key = descomponer(session["seleccion"])
        score, = db.execute(sql, (batch, *key)).fetchone()
        assert score == chosen["score"] == 0.7828
        with (MODEL / "final/resultado_prueba.csv").open() as source:
            match, = [row for row in csv.DictReader(source) if row["ID"] == "#".join(key)]
        assert float(match["Prob_uno"]) == score
        events = [json.loads(row[0]) for row in db.execute(
            "SELECT event FROM events WHERE session_id=? AND request_id=? ORDER BY position",
            (session["conversacion"], request))]
        assert any(event.get("accion") == "solicitar_transferencia" and receipt in event["evidencia"] for event in events)
        print("Lote, corte, selección, motivos", rows, session["corte"], score, Counter(i["motivo"] for i in items))
        print("Etapas", [event["etapa"] for event in events])
    synthetic = read(DEMO / "proactivo-mcp-e2e.json")["revision_interna"]
    print("Control sintético", [(item["score"], item["motivo"]) for item in synthetic["obligaciones"]])
    print("Recorrido histórico", read(DEMO / "historico-e2e.json"))
    print("Integración", read(RUNS / "integracion.json"))
    print("Cobertura de saldo", read(DEMO / "preparacion-contexto.json")["cobertura"]["saldo_capital"])


def verify_mixed_eligibility():
    """Contraste sintético con las puntuaciones del control de la 008."""
    accounts = Mock()
    accounts.overview.return_value = {"obligaciones": [
        {"obligacion_id": "A", "numero": "A", "score": 0.92},
        {"obligacion_id": "B", "numero": "B", "score": 0.81},
    ]}
    accounts.eligibility.side_effect = [
        {"estado": "sin_verificar"},
        {"estado": "vigente", "opciones": [{"id": "DEMO-B", "cuota": 120000,
                                           "moneda": "COP", "preaprobada": False}]},
    ]
    opening = assess_opening(accounts, "sintetico", 0.7)
    assert accounts.eligibility.call_count == 2
    assert opening["seleccion"] == "A" and opening["opcion"] is None
    assert opening["estado"] == "sondeo_abierto" and opening["elegibilidad"] == "sin_verificar"
    print("Control mixto", opening["seleccion"], opening["estado"], opening["elegibilidad"])


def agent_results():
    catalog = read(ROOT / "services/conversational-agent/cases/v2.json")["casos"]
    cases = sorted(item["id"] for item in catalog)
    assert len(set(cases)) == len(cases) == 18
    matrix = {}
    labels = {"simulado": "Control", "openrouter/nvidia/nemotron-3.5-super-vl:free": "Nemotron",
              "openrouter/google/gemma-4-26b-a4b-it:free": "Gemma", "openrouter/openrouter/free": "Ruta gratuita"}
    for path in [RUNS / "control-local/resumen.json", RUNS / "reintentos-a97bf63b/consolidado.json"]:
        data = read(path)
        for model, counts in data["modelos"].items():
            states = {}
            for row in data["casos"]:
                if row["modelo"] != model:
                    continue
                case = row["caso"]
                assert case in cases and case not in states
                detail = read(path.parent / row["evidencia"])
                assert detail["estado"] == row["estado"]
                states[case] = row["estado"]
                if row["estado"] == "exito":
                    assert detail["turnos"] and all(t["criterios"]["mensaje"] for t in detail["turnos"])
                if row["estado"] == "fallo":
                    turn = detail["turnos"][1]
                    print("Fallo", case, turn["mensaje"], turn["esperado"], turn["resultado"]["estado"], turn["consultas"])
                for turn in detail.get("turnos", []):
                    if not turn["criterios"]["mensaje"]:
                        assert turn["resultado"]["estado"] in {"modelo_no_disponible", "solicitud_fuera_de_alcance"}
                        assert not re.search(r"preaprobada|descuento|condonación|DEMO-", turn["resultado"]["respuesta"], re.I)
            values = [states.get(case, "sin_ejecutar") for case in cases]
            assert Counter(values) == counts
            print(labels[model], counts)
            matrix[labels[model]] = values
    expected = {
        "E02_alternativas": ("propuesto", "DEMO-B", "120000 COP"),
        "E03_no_elegible": ("restriccion_explicada", "no hay opciones autorizadas"),
        "E03_opcion_reciente": ("restriccion_explicada", "aplicada recientemente"),
        "E03_elegibilidad_ausente": ("elegibilidad_sin_verificar", "no pude verificar"),
    }
    for case, (status, *phrases) in expected.items():
        detail = read(RUNS / "control-local/modelo-1" / f"{case}.json")
        result = detail["turnos"][0]["resultado"]
        assert detail["estado"] == "exito" and result["estado"] == status
        assert all(phrase in result["respuesta"] for phrase in phrases)
    print("E02 y tres variantes de E03 conciliadas")
    return cases, matrix


def verify_document(scores, rows, matrix):
    report = DOC.read_text()
    assert re.findall(r"^## (\d+)\.", report, re.M) == list("123456789")
    sections = {title: body for title, body in re.findall(
        r"^### (.+?)\n(.*?)(?=^##|\Z)", report, re.M | re.S)}
    for view in ("funcional", "analítica", "conversacional", "de datos", "de observabilidad"):
        assert "```mermaid\nflowchart" in sections[f"Vista {view}"]
    for mode, question in [("reactivo", "¿Qué opciones tengo?"), ("proactivo", "revisión de opciones de pago")]:
        sequence, = [body for title, body in sections.items() if title.startswith(f"Flujo {mode}")]
        assert "sequenceDiagram" in sequence and question in sequence and "elegibilidad" in sequence
    links = re.findall(r"\]\(([^)]+)\)", report)
    for link in links:
        filename, _, anchor = link.partition("#")
        path = DOC.parent / filename
        assert path.is_file(), link
        if anchor:
            headings = re.findall(r"^#+ (.+)$", path.read_text(), re.M)
            assert anchor in {re.sub(r"[^\w -]", "", text.lower()).replace(" ", "-") for text in headings}, link
    for score in scores:
        assert f"{score:.6f}".replace(".", ",") in report
    assert f"{rows:,}".replace(",", ".") in report
    for model, states in matrix.items():
        name = "Control local" if model == "Control" else model
        counts = Counter(states)
        fields = [name, f"{counts['exito']}/{len(states)}"]
        fields.extend(str(counts[state]) for state in ("fallo", "fallo_ejecucion", "pendiente", "sin_ejecutar"))
        assert "| " + " | ".join(fields) + " |" in report
    services = yaml.safe_load((ROOT / "compose.yaml").read_text())["services"]
    agent = services["conversational-agent"]
    assert agent["environment"]["AGENT_MCP_URL"] in report and agent["ports"][0].rsplit(":", 1)[0] in report
    assert agent["depends_on"]["collections-mcp"]["condition"] == "service_healthy"
    for service in services.values():
        assert Path(service["environment"].get("AGENT_DB") or service["environment"]["COBRANZA_DB"]).name in {
            "agente-historico.sqlite", "contexto-verificacion.sqlite"}
    print(len(links), "referencias válidas, métricas y Compose conciliados")


def canvas(height, title):
    image = Image.new("RGB", (1220, height), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((14, 14, 24, 50), fill="#ffcf21")

    def label(x, y, text, size=22, bold=False, color="#19252e", anchor="lm"):
        filename = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + filename, size)
        box = draw.textbbox((x, y), text, font=font, anchor=anchor)
        assert min(box) >= 0 and box[2] <= image.width and box[3] <= image.height
        draw.text((x, y), text, font=font, fill=color, anchor=anchor)

    label(45, 32, title, 28, True)
    return image, draw, label


def charts(scores, cases, matrix):
    FIGURES.mkdir(exist_ok=True)
    image, draw, label = canvas(355, "F1 de LightGBM   /   selección y evaluación posterior")
    for tick in range(66, 71):
        x = 475 + (tick - 66) * 145
        draw.line((x, 90, x, 320), fill="#cdd6da", width=2)
        label(x, 73, f"0,{tick}", 18, anchor="mm")
    groups = ["Noviembre  ·  100 árboles", "Noviembre  ·  300 árboles", "Diciembre  ·  300 árboles"]
    for index, (name, score) in enumerate(zip(groups, scores, strict=True)):
        y = 123 + 85 * index
        x = 475 + (score - .66) * 14500
        label(20, y, name, 22, index == 2)
        draw.ellipse((x-12, y-12, x+12, y+12), fill=["#657681", "#08756e", "#264980"][index])
        label(1190, y, f"{score:.6f}".replace(".", ","), 23, True, anchor="rm")
    image.save(FIGURES / "propension.png")
    image, draw, label = canvas(995, "Evaluación del agente   /   catálogo v2 y resultado final por caso")
    colors = {"exito": ("Superado", "#d2f3e7"), "fallo": ("Fallo de conducta", "#ffd8c8"),
              "pendiente": ("Pendiente", "#ffedb4"), "fallo_ejecucion": ("Fallo técnico", "#dce4f8"),
              "sin_ejecutar": ("Sin ejecutar", "#edf0f2")}
    for index, case in enumerate(cases):
        y = 130 + index * 47
        title = case.replace("_", " ").replace("opcion", "opción").replace("obligacion", "obligación")
        title = title.replace("negociacion", "negociación").replace("caida", "caída")
        title = title.replace("contradiccion", "contradicción").replace("llm", "LLM")
        label(20, y, title, 20)
        for column, (model, values) in enumerate(matrix.items()):
            x = 529 + column * 191
            if not index:
                label(x, 83, model, 22, True, anchor="mm")
            text, fill = colors[values[index]]
            draw.rounded_rectangle((x-93, y-21, x+93, y+21), radius=6, fill=fill)
            label(x, y, text, 19, anchor="mm")
    image.save(FIGURES / "casos.png")


if __name__ == "__main__":
    experiment_inventory()
    initial, gains = comparisons()
    editorial_share()
    scores, rows = model_results()
    print("F1", scores)
    trace(rows)
    verify_mixed_eligibility()
    cases, matrix = agent_results()
    charts(scores, cases, matrix)
    analytical_charts(initial, gains)
    verify_document(scores, rows, matrix)
