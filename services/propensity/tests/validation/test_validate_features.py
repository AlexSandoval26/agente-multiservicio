import json
import sys

import pandas as pd
import pytest

from preparation.datasets import prepare
from validate_features import main
from validation.analysis import analyze, mark_duplicates, publish, recommend


def test_default_report_directory(raw, tmp_path, monkeypatch):
    root = tmp_path / "prepared"
    version = prepare(raw, root)["version"]
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["validate_features.py", "--dataset", str(root / version)])
    main()
    output = tmp_path / "reports" / "002-validacion" / version
    metrics = json.loads((output / "metrics.json").read_text())
    assert "src/templates/validation.template.html" in metrics["environment"]["sha256"]
    assert sorted(p.name for p in output.iterdir()) == ["metrics.json", "report.html"]
    assert not (tmp_path / "data").exists()


def test_only_allowed_splits_and_january_isolation(raw, tmp_path, monkeypatch):
    root = tmp_path / "prepared"
    original = root / prepare(raw, root)["version"]
    path = raw / "maestra_cuotas_pagos_mes_hist.csv"
    path.write_text(path.read_text().replace(",15,", ",17,"))
    changed = root / prepare(raw, root)["version"]
    read = pd.read_csv
    loaded = []

    def record(path, **kwargs):
        loaded.append(path.name)
        return read(path, **kwargs)

    monkeypatch.setattr(pd, "read_csv", record)
    first, second = analyze(original), analyze(changed)
    assert loaded == ["train.csv", "validation.csv", "oot.csv"] * 2
    assert first["features"] == second["features"]
    assert first["oot"] != second["oot"]
    assert "01#A#X" not in json.dumps(first, allow_nan=False)
    assert first["population"]["train"]["clients"] == 1
    assert len(first["features"]) == 14
    assert len(first["features"]["pago_1m"]["drift"]) == 7
    (original / "test.csv").write_text("modificado")
    with pytest.raises(ValueError, match="verificación"):
        analyze(original)


def test_recommendations():
    stats = {"counts": [0, 10, 20], "rates": [None, .25, .6],
             "distinct": 2, "iv": .4, "point": .35, "spearman": .4}
    periods = {"train": stats, "202311": stats.copy()}
    assert recommend(periods, [], None)["action"] == "Conservar para experimentar"
    periods["202311"]["rates"] = [None, .7, .6]
    assert recommend(periods, [], None)["action"] == "Revisar o transformar"
    constant = {"counts": [0, 4], "distinct": 1, "min": 0}
    assert recommend({"train": constant, "202311": constant}, [], None)["action"] == "Considerar para exclusión"


def test_redundancy_requires_confirmation_in_validation():
    features = {"a": {}, "b": {}, "c": {}}
    train = pd.DataFrame({k: [0, 1, None] for k in features})
    mark_duplicates(features, {"train": train, "202311": train.assign(c=[1, 0, None])})
    assert features["a"] == features["c"] == {}
    assert features["b"]["recommendation"]["action"] == "Considerar para exclusión"


def test_preserve_previous_report_when_publication_fails(tmp_path, monkeypatch):
    from pathlib import Path

    out = publish({"version": "fixture", "data": 1}, tmp_path)
    original = {p.name: p.read_bytes() for p in out.iterdir()}
    rename = Path.rename

    def fail_once(path, destination):
        if path.name == "stage":
            raise OSError("fallo simulado")
        return rename(path, destination)

    monkeypatch.setattr(Path, "rename", fail_once)
    with pytest.raises(OSError, match="fallo simulado"):
        publish({"version": "fixture", "data": 2}, tmp_path)
    assert original == {p.name: p.read_bytes() for p in out.iterdir()}
