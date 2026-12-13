"""Casos sintéticos para R01; no utilizan los datos suministrados."""

import hashlib
import sys

import pandas as pd
import pytest

from exploration.inventory import inventory
from eda import main


@pytest.fixture
def source(tmp_path):
    frame = pd.DataFrame({
        "name": ["id", "value", "expected"],
        "type": ["bigint", "double", "string"],
        "comment": ["Identificador", "Valor", "Campo documentado"],
    })
    frame.to_excel(tmp_path / "Metadata.xlsx", sheet_name="base", index=False)
    (tmp_path / "prueba_op_base_trtest.csv").write_text("id,value,extra\n1,2,a\n2,3,b\n3,text,c\n")
    (tmp_path / "prueba_op_base_oot.csv").write_text("id\n4\n")
    (tmp_path / "sample_submission.csv").write_text("ID,pred\n1,0\n")
    return tmp_path


def test_structure_and_types_across_chunks(source):
    before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in source.iterdir()}
    report = inventory(source, chunk_size=2)
    table = next(t for t in report["tables"] if t["file"].endswith("_trtest.csv"))
    assert table["rows"] == 3
    assert table["missing_columns"] == ["expected"]
    assert table["extra_columns"] == ["extra"]
    value = next(column for column in table["columns"] if column["name"] == "value")
    assert value["observed_dtypes"] == ["int64", "str"]
    assert value["type_status"] == "por_revisar"
    assert before == {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in source.iterdir()}


def test_partial_and_unassigned_schemas(source):
    report = inventory(source, chunk_size=2)
    oot = next(t for t in report["tables"] if t["file"].endswith("_oot.csv"))
    submission = next(t for t in report["tables"] if t["file"] == "sample_submission.csv")
    assert oot["missing_columns"] == ["expected", "value"]
    assert submission["dictionary_sheet"] is None
    assert submission["missing_columns"] is None


def test_invalid_dictionary_fails(source):
    pd.DataFrame({"other": [1]}).to_excel(source / "Metadata.xlsx", index=False)
    with pytest.raises(ValueError, match="encabezados"):
        inventory(source, chunk_size=2)


@pytest.mark.parametrize("mode", ["--inventory", "--quality", "--distributions", "--render-html", "--findings"])
def test_output_cannot_overwrite_sources(source, monkeypatch, mode):
    monkeypatch.setattr(sys, "argv", ["eda.py", mode, "--input", str(source), "--output", str(source)])
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 2
    assert not (source / "inventory.json").exists()
