"""Ubicación de los informes locales por especificación y etapa."""

from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "templates"
DISTRIBUTIONS_TEMPLATE = TEMPLATES / "distributions.template.html"
VALIDATION_TEMPLATE = TEMPLATES / "validation.template.html"

EDA = Path("reports/001-eda")
VALIDATION = Path("reports/002-validacion")
STAGES = {
    "inventory": "01-inventario",
    "quality": "02-calidad",
    "distributions": "03-distribuciones",
    "findings": "04-hallazgos",
}


def eda_file(root, stage, extension="json"):
    return root / STAGES[stage] / f"{stage}.{extension}"
