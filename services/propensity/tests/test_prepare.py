import json

import pandas as pd
import pytest

from features import HISTORY
from population import CLIENT, OBLIGATION, ORIGINAL
from prepare import PERIOD, SPLITS, TARGET, prepare, read_targets, verify


@pytest.fixture
def raw(tmp_path):
    source = tmp_path / "raw"
    source.mkdir()
    keys = [CLIENT, ORIGINAL, OBLIGATION, PERIOD]
    development = [
        ["01", "B", "X", "202309", "1"],
        ["01", "A", "X", "202308", "0"],
        ["01", "B", "X", "202308", "1"],
        ["01", "A", "X", "202310", "1"],
        ["01", "A", "X", "202311", "0"],
        ["01", "A", "X", "202312", "0"],
    ]
    frame = pd.DataFrame(development, columns=[*keys, TARGET])
    frame["pago_total"] = 999
    frame["tipo_var_rpta_alt"] = "evento"
    frame.to_csv(source / "data_trtest.csv", index=False)
    pd.DataFrame([["01", "A", "X", "202401"], ["02", "B", "Y", "202401"]],
                 columns=keys).to_csv(source / "data_oot.csv", index=False)
    pd.DataFrame({"ID": ["02#B#Y", "01#A#X"], TARGET: [1, 1]}).to_csv(
        source / "sample_submission.csv", index=False)
    pd.DataFrame([
        ["01", "X", "202307", 10, 8, "20230701", "20230702"],
        ["01", "X", "202312", 20, 15, "20231201", "20231202"],
    ], columns=HISTORY).to_csv(source / "maestra_cuotas_pagos_mes_hist.csv", index=False)
    return source


def test_split_keys_labels_and_template_order(raw, tmp_path):
    output = tmp_path / "prepared"
    report = prepare(raw, output, 1)
    version = output / report["version"]
    assert verify(version) == report
    assert not {"ID", PERIOD, TARGET, "pair", "tipo_var_rpta_alt", "pago_total"} & set(report["predictors"])
    for split, periods in SPLITS.items():
        data = pd.read_csv(version / f"{split}.csv", dtype={PERIOD: str})
        assert set(data[PERIOD]) == set(periods)
        assert not data.duplicated(["ID", PERIOD]).any()
        expected = ["ID", PERIOD, *report["predictors"]]
        if split != "oot":
            expected.append(TARGET)
        assert list(data.columns) == expected
        if split == "train":
            assert data["ID"].tolist() == ["01#B#X", "01#A#X", "01#B#X", "01#A#X"]
            assert data[TARGET].tolist() == [1, 0, 1, 1]
            assert data["pago_1m"].iloc[1:3].tolist() == [8, 8]
            assert data["pago_1m"].iloc[[0, 3]].isna().all()
        if split == "oot":
            assert data["ID"].tolist() == ["02#B#Y", "01#A#X"]
            assert pd.isna(data["pago_1m"].iloc[0])
            assert data["pago_1m"].iloc[1] == 15


@pytest.mark.parametrize("column,value", [
    (ORIGINAL, ""), (CLIENT, "None"), (OBLIGATION, "X#Z"),
    (PERIOD, "202401"), (TARGET, "2"), (ORIGINAL, "B"),
])
def test_invalid_target_rejected(raw, column, value):
    path = raw / "data_trtest.csv"
    frame = pd.read_csv(path, dtype=str)
    frame.loc[1, column] = value
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError):
        read_targets(path, [f"2023{month:02d}" for month in range(8, 13)])


def test_incompatible_template_and_oot_label(raw, tmp_path):
    output = tmp_path / "prepared"
    (raw / "sample_submission.csv").write_text("ID\n01#A#X\n")
    with pytest.raises(ValueError, match="uno a uno"):
        prepare(raw, output)
    path = raw / "data_oot.csv"
    pd.read_csv(path, dtype=str).assign(var_rpta_alt=1).to_csv(path, index=False)
    with pytest.raises(ValueError, match="sin etiqueta"):
        prepare(raw, output)
    assert not output.exists()


def test_version_reused_and_changes_preserved(raw, tmp_path):
    output = tmp_path / "prepared"
    original = prepare(raw, output, 1)
    directory = output / original["version"]
    timestamps = {path: path.stat().st_mtime_ns for path in directory.iterdir()}
    assert prepare(raw, output, 50) == original
    assert timestamps == {path: path.stat().st_mtime_ns for path in directory.iterdir()}
    assert prepare(raw, tmp_path / "replica") == original

    path = raw / "maestra_cuotas_pagos_mes_hist.csv"
    path.write_text(path.read_text().replace(",15,", ",17,"))
    updated = prepare(raw, output)
    assert updated["version"] != original["version"]
    assert updated["outputs"]["oot"]["sha256"] != original["outputs"]["oot"]["sha256"]
    for split in ("train", "validation", "test"):
        assert updated["outputs"][split] == original["outputs"][split]
    assert verify(directory) == original


@pytest.mark.parametrize("file", ["manifest.json", "train.csv"])
def test_corruption_blocks_reuse_without_overwrite(raw, tmp_path, file):
    output = tmp_path / "prepared"
    directory = output / prepare(raw, output)["version"]
    path = directory / file
    if file == "manifest.json":
        manifest = json.loads(path.read_text())
        manifest["predictors"] = []
        path.write_text(json.dumps(manifest))
    else:
        path.write_text("incompleto")
    damaged = path.read_bytes()
    with pytest.raises(ValueError):
        verify(directory)
    with pytest.raises(ValueError):
        prepare(raw, output)
    assert path.read_bytes() == damaged


def test_failed_write_does_not_publish(raw, tmp_path, monkeypatch):
    output = tmp_path / "prepared"

    def fail_write(*args, **kwargs):
        raise OSError("fallo simulado")

    monkeypatch.setattr(pd.DataFrame, "to_csv", fail_write)
    with pytest.raises(OSError, match="fallo simulado"):
        prepare(raw, output)
    assert not list(output.iterdir())
