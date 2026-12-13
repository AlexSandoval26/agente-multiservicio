"""R03: estadísticas globales, conservación de frecuencias y HTML autónomo."""

from html.parser import HTMLParser
import json
import sys

import pandas as pd
import pytest

from exploration import distributions
from exploration.plots import categorical_figure, html
from eda import main


@pytest.fixture
def source(tmp_path):
    frame = pd.DataFrame({
        "nit_enmascarado": ["987654321012345678"] * 8,
        "value": ["1", "2", "3", "100", "", "NULL", "inf", "bad"],
        "group": ["001", "1", "001", "1", "NULL", "NULL", "", "z"],
        "year": ["2023"] * 8, "var_rpta_alt": ["1"] * 8,
    })
    path = tmp_path / "base.csv"
    frame.to_csv(path, index=False)
    dictionary = pd.DataFrame({
        "name": frame.columns, "type": ["bigint", "double", "string", "int", "tinyint"],
        "comment": ["Campo sintético"] * len(frame.columns),
    })
    dictionary.to_excel(tmp_path / "Metadata.xlsx", sheet_name="base", index=False)
    declared = dictionary.set_index("name")[["type", "comment"]].to_dict("index")
    return path, declared


def test_exact_statistics_and_extremes_are_retained(source):
    path, declared = source
    table = distributions.profile(path, declared, chunk_size=2)
    numeric = next(v for v in table["variables"] if v["name"] == "value")
    assert table["rows"] == 8
    assert numeric["finite_count"] == 4
    assert numeric["blank_count"] == numeric["null_text_count"] == 1
    assert numeric["nonfinite_count"] == numeric["unparseable_count"] == 1
    assert sum(numeric["histogram"]["counts"]) == 4
    stats = numeric["statistics"]
    assert stats["mean"] == 26.5
    assert stats["median"] == 2.5
    assert stats["q1"] == 1.75 and stats["q3"] == 27.25
    assert stats["maximum"] == 100 and stats["iqr_outlier_count"] == 1


def test_full_frequencies_and_visual_grouping(source):
    path, declared = source
    table = distributions.profile(path, declared, chunk_size=2)
    variable = next(v for v in table["variables"] if v["name"] == "group")
    counts = {item["value"]: item["count"] for item in variable["frequencies"]}
    assert counts == {"001": 2, "1": 2, "NULL": 2, "": 1, "z": 1}
    figure = categorical_figure(variable, limit=2)
    assert sum(figure.data[0].y) == 8
    assert len(figure.data[0].y) == 3


def test_chunk_size_does_not_change_results(source):
    path, declared = source
    assert distributions.profile(path, declared, 1) == distributions.profile(path, declared, 3)


def test_exclusions_and_offline_html(source):
    path, _ = source
    report = distributions.distributions(path.parent, chunk_size=2)
    assert report["summary"]["charts"] == 2
    assert set(report["tables"][0]["excluded_columns"]) == {"nit_enmascarado", "year", "var_rpta_alt"}
    assert '"987654321012345678"' not in json.dumps(report, allow_nan=False)

    class Tags(HTMLParser):
        scripts, graphs = 0, 0

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            self.scripts += tag == "script" and "src" in attrs
            self.graphs += tag == "div" and attrs.get("class") == "plotly-graph-div"

    tags = Tags()
    tags.feed(html(report))
    assert tags.scripts == 0 and tags.graphs == 2


def test_no_finite_values_produces_no_invented_statistics(source):
    path, declared = source
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    frame["value"] = ["NULL", "inf", "bad", ""] * 2
    frame.to_csv(path, index=False)
    variable = next(v for v in distributions.profile(path, declared, 2)["variables"] if v["name"] == "value")
    assert variable["finite_count"] == 0
    assert variable["statistics"] is None and variable["histogram"] is None


def test_expandable_sources_include_tables_and_exclusion_reasons(source):
    path, _ = source
    report = distributions.distributions(path.parent, chunk_size=2)
    report["tables"].append({"file": "oot.csv", "rows": 2, "variables": [], "excluded_columns": {"ID": "identificador"}})
    content = html(report, path.parent)
    assert content.count('class="source"') == 2
    assert content.count('class="variable-summary"') == 2
    assert 'id="expand-all"' in content and 'id="collapse-all"' in content
    assert content.count("<th>Descripción</th>") == 2
    assert content.count("<td>Campo sintético</td>") == 5
    assert "<td>ID</td><td>Sin descripción</td><td>Excluido</td><td>identificador</td>" in content
    assert 'data-state="pending"' in content


def test_plot_payload_cannot_close_the_json_script(source):
    path, _ = source
    report = distributions.distributions(path.parent, chunk_size=2)
    category = next(v for v in report["tables"][0]["variables"] if v["kind"] == "categorical")
    category["frequencies"][0]["value"] = '</script><img src="https://example.invalid/" onerror="alert(1)">'
    content = html(report)
    assert '<img src="https://example.invalid/' not in content
    assert "\\u003c" in content


def test_html_can_be_regenerated_without_rereading_sources(source, tmp_path, monkeypatch):
    path, _ = source
    report = distributions.distributions(path.parent, chunk_size=2)
    output = tmp_path / "output"
    stage = output / "03-distribuciones"
    stage.mkdir(parents=True)
    saved = stage / "distributions.json"
    saved.write_text(json.dumps(report), encoding="utf-8")
    before = saved.read_bytes()
    monkeypatch.setattr(distributions, "distributions", lambda *args: pytest.fail("No debe recalcular estadísticas"))
    monkeypatch.setattr(sys, "argv", ["eda.py", "--render-html", "--input", str(tmp_path / "unavailable"), "--output", str(output)])
    main()
    assert saved.read_bytes() == before
    assert (stage / "distributions.html").read_text().count("<td>Sin descripción</td>") == 5
