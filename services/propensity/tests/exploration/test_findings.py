"""Recorrido completo con archivos sintéticos y control de evidencia obsoleta."""

import json
import re
import sys

import pandas as pd
import pytest

from eda import main


def test_full_eda_and_changed_sources(tmp_path, monkeypatch):
    source, output = tmp_path / "raw", tmp_path / "eda"
    source.mkdir()
    keys = "nit_enmascarado,num_oblig_enmascarado,fecha_var_rpta_alt"
    columns = keys + ",var_rpta_alt,tipo_var_rpta_alt,rango_mora,cant_alter_posibles"
    (source / "base_trtest.csv").write_text(columns + "\na,x,202312,1,c_uno_tipo_3,A,4\nb,y,202312,0,e_cero_tipo_2,B,1\n")
    oot = source / "base_oot.csv"
    oot.write_text(keys + "\na,x,202401\n")
    (source / "history.csv").write_text("nit_enmascarado,num_oblig_enmascarado,fecha_corte\na,x,20231231\n")
    (source / "sample_submission.csv").write_text("ID,var_rpta_alt\nx,1\n")
    pd.DataFrame({"name": columns.split(","), "type": "string", "comment": "Campo sintético"}).to_excel(
        source / "Metadata.xlsx", sheet_name="base", index=False)

    def run(mode):
        monkeypatch.setattr(sys, "argv", ["eda.py", mode, "--input", str(source), "--output", str(output), "--chunk-size", "1"])
        main()

    for mode in ("--inventory", "--quality", "--distributions", "--findings"):
        run(mode)
    stage = output / "04-hallazgos"
    distributions = json.loads((output / "03-distribuciones/distributions.json").read_text())
    assert "src/templates/distributions.template.html" in distributions["code_sha256"]
    assert sorted(p.name for p in output.iterdir()) == [
        "01-inventario", "02-calidad", "03-distribuciones", "04-hallazgos"]
    report = json.loads((stage / "findings.json").read_text())
    assert all((output / item["file"]).is_file() for item in report["evidence"])
    assert report["summary"]["one_rate"] == 0.5
    assert report["summary"]["rows_over_three"] == 1
    assert report["prior_coverage"]["history.csv"] == 1
    assert report["summary"]["dated_sources"] == 3
    content = (stage / "findings.md").read_text()
    assert "50,00%" in content
    links = re.findall(r"\]\(([^)]+)\)", content)
    assert len(links) == 4 and all((stage / link).is_file() for link in links)
    oot.write_text(keys + "\na,x,202402\n")
    with pytest.raises(SystemExit) as exc:
        run("--findings")
    assert exc.value.code == 2
