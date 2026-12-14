"""Conciliar únicamente entrenamiento con las tablas históricas de la Spec 002."""

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT, resolve
from transformations.features import Bins, WoE
from transformations.woe_report import rows


def main():
    dataset = resolve("cuotas-pagos:v1")
    reference = ROOT / "reports/002-validacion" / dataset.directory.name / "metrics.json"
    metrics = json.loads(reference.read_text())
    assert metrics["version"] == dataset.directory.name
    X, y, _ = dataset.read("train")
    bins = Bins()
    categories = bins.fit_transform(X)
    classic = WoE(None, 0., "classic").fit(categories, y)
    count = finite = 0
    for row in rows("base", bins.rules_, classic):
        col, code = row["variable"], row["code"]
        feature = metrics["features"][col]
        assert bins.rules_[col] == feature["bins"]
        stats = feature["periods"]["train"]
        assert row["count"] == stats["counts"][code]
        assert row["ones"] == stats["ones"][code]
        count += 1
        if row["count"]:
            np.testing.assert_allclose(row["woe"], stats["woe"][code], rtol=1e-12, atol=1e-14)
            finite += 1
        else:
            assert row["status"] == "sin soporte" and row["woe"] == 0
    for col, table in classic.tables_["train"].items():
        expected = metrics["features"][col]["periods"]["train"]["iv"]
        np.testing.assert_allclose(table.iv_raw.sum(), expected, rtol=1e-12, atol=1e-14)
    print(f"Train · {len(X)} filas, {len(X.columns)} variables, {count} categorías, "
          f"{finite} WoE finitos conciliados, {count - finite} sin soporte.")


if __name__ == "__main__":
    main()
