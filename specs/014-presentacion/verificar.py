"""Verifica el contenido y las duraciones de la presentación."""

from base64 import b64decode
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HTML = ROOT / "docs" / "presentacion.html"


class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.slides = []
        self.images = []
        self.charts = []
        self.links = []
        self.text = []
        self.contents = []
        self.active = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        classes = values.get("class", "").split()
        if tag == "article" and "slide" in classes:
            self.slides.append(values)
            self.contents.append([])
            self.active = True
        if tag == "img":
            self.images.append(values.get("src", ""))
        if tag == "figure" and "chart" in classes:
            self.charts.append(values.get("data-chart", ""))
        if tag == "a":
            self.links.append(values.get("href", ""))

    def handle_endtag(self, tag):
        if tag == "article":
            self.active = False

    def handle_data(self, data):
        if self.active:
            self.contents[-1].append(data)
            self.text.append(data)


def verify_sequence(contents):
    # Cada etapa debe conservar su evidencia aunque se edite otra diapositiva.
    anchors = (
        ("primer día de mora", "exposición de la deuda", "probabilidad de pago",
         "mes siguiente", "por obligación", "cartera vencida"),
        ("planificar el lote", "modelo de propensión", "agente conversacional", "gestor"),
        ("85,35 %", "55,59 %", "0,78280", "interés sin aceptación"),
        ("proactivo", "reactivo", "autorización", "traslado reactivo está pendiente"),
        ("gradio", "consulta reactiva", "sondeo proactivo", "14 de 15", "sintéticos", "75.000"),
        ("codex", "agents.md", "revisión humana", "sdd", "resultados reproducibles",
         "14 incrementos", "3 microservicios", "20 grupos de experimentos", "187 ejecuciones"),
        ("propensity", "collections mcp", "langgraph", "mcp por http", "csv versionado", "sqlite del agente"),
        ("tres de doce cruces", "93,61 %", "112.549"),
        ("psi", "jensen-shannon", "vif", "0,691743", "pagos parciales"),
        ("remuestreos", "0,000592"),
        ("mlflow", "0,673257", "112.549", "v1", "v2", "v3", "4.901"),
        ("0,92", "0,81", "0,50", "autorización", "comprobante", "openrouter", "langgraph",
         "recibir", "orientar", "identificar", "contexto", "evaluar", "preparar", "validar", "esperar"),
        ("e06", "http 429"),
        ("piloto", "con y sin la nueva señal", "aceptaciones", "revisión humana",
         "negocio y modelo", "software y mlops", "ia y agentops", "infraestructura y seguridad",
         "observabilidad", "persistencia y auditoría"),
    )
    for number, (parts, expected) in enumerate(zip(contents, anchors, strict=True), 1):
        text = " ".join(parts).lower()
        for phrase in expected:
            assert phrase in text, (number, phrase)
    method = " ".join(contents[5]).lower()
    assert "nemotron" not in method and "clasificador local" not in method
    increments = ROOT.glob("specs/[0-9][0-9][0-9]-*")
    files = ("spec.md", "plan.md", "tasks.md")
    assert sum(all((folder / name).is_file() for name in files) for folder in increments) == 14
    assert len(list(ROOT.glob("services/*/src"))) == 3
    print("Recorrido comprobado desde la priorización actual hasta la decisión de piloto")


def verify_evidence(text):
    sources = {
        "docs/process.md": ("tres de doce cruces", "4.901", "e06", "http 429"),
        "specs/002-preparacion-datos/tasks.md": (
            "0,01569", "0,00282", "0,9699", "0,9792", "322.218", "91,89 %",
            "30,30 %", "62,17 %",
        ),
        "specs/005-optimizacion-seleccion-modelo/tasks.md": (
            "0,719236", "0,0202", "0,000134", "−0,000675", "+0,000881", "0,000592",
        ),
        "docs/informe-tecnico.md": (
            "568.251", "270.533", "19.518", "278.200", "93,61 %", "48,00 %",
            "350.639", "117.146", "100.466", "112.549", "187 ejecuciones",
            "0,78280", "0,77963", "0,670444", "0,673505", "0,689420", "0,691743",
            "0,693590", "0,001316", "0,693456", "0,694049", "0,346636",
            "0,621591", "0,673257", "40.151", "32.082", "6.890", "72.233",
        ),
    }
    for path, values in sources.items():
        reference = (ROOT / path).read_text(encoding="utf-8").lower()
        for value in values:
            assert value in reference and value in text, (path, value)

    fixture = ROOT / "services/collections-mcp/tests/carga/preparar_demo_contexto.py"
    assert '"valor": 75000, "corte": "2023-12-31"' in fixture.read_text(encoding="utf-8")
    tp, fp, fn = 40151, 32082, 6890
    tn = 100466 - tp - fp - fn
    assert f"{tn:,}".replace(",", ".") in text
    assert tp + fp == 72233
    f1 = 2 * tp / (2 * tp + fp + fn)
    for result in (f"{tp / (tp + fp):.2%}", f"{tp / (tp + fn):.2%}",
                   f"{f1:.6f}", f"{f1 - 0.621591:.6f}", f"{0.693456 - f1:.4f}"):
        assert result.replace(".", ",").replace("%", " %") in text, result
    print("Cifras contrastadas con 002, 005, proceso e informe · métricas de diciembre recalculadas")


def verify():
    source = HTML.read_text(encoding="utf-8")
    parser = Parser()
    parser.feed(source)
    assert len(parser.slides) == 14
    durations = [int(slide["data-duration"]) for slide in parser.slides]
    assert durations == [60] * 7 + [75] * 5 + [60, 45]
    assert sum(durations) == 900
    assert sum(durations[:5]) == 300
    assert sum(durations[5:]) == 600
    assert [slide["data-block"] for slide in parser.slides[:5]] == ["directivo"] * 5
    assert [slide["data-block"] for slide in parser.slides[5:]] == ["tecnico"] * 9
    assert source.count('class="diagram"') == 4
    assert len(parser.images) == 6
    assert set(parser.charts) == {
        "algoritmos.png", "variables.png", "propension.png", "casos.png",
        "gradio-reactivo.png", "gradio-proactivo.png",
    }
    assert all(src.startswith("data:image/png;base64,") for src in parser.images)
    for name, src in zip(parser.charts, parser.images, strict=True):
        assert b64decode(src.split(",", 1)[1]) == (ROOT / "docs/figuras" / name).read_bytes()
    assert not parser.links
    assert "http://" not in source and "https://" not in source
    text = " ".join(parser.text).lower()
    verify_sequence(parser.contents)
    verify_evidence(text)
    for phrase in (
        "modelo de propensión", "agente conversacional",
        "brecha absoluta", "0,693590", "0,001316",
        "0,000592", "0,346636", "0,673257",
        "calificación externa", "disponibilidad efectiva",
    ):
        assert phrase in text
    print("14 diapositivas · 900 s · 5 directivas · 9 técnicas")
    print("4 gráficos y 2 capturas · sin recursos externos")


if __name__ == "__main__":
    verify()
