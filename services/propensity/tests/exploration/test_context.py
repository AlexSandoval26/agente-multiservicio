from exploration.context import context


def test_coverage_requires_column_and_comment():
    fields = {"producto": {"comment": "Producto"}, "saldo_capital": {"comment": ""},
              "marca_alt_apli": {"comment": "Aplicada"}, "flag": {"comment": "Restricción"}}
    inventory = {"dictionary": {"sheets": {"base": fields}}, "tables": [
        {"file": "base.csv", "dictionary_sheet": "base",
         "columns": [{"name": name} for name in ("producto", "saldo_capital", "flag")]},
    ]}
    result = context(inventory, {})
    assert result["documented"]["base.csv"]["Obligación y mora"] == ["producto"]
    assert result["documented"]["base.csv"]["Pagos y gestión"] == []
    assert result["term_matches"]["Restricciones y elegibilidad"] == [{"file": "base.csv", "field": "flag"}]
    assert result["rows_over_three"] is None


def test_more_than_three_is_counted_without_recoding():
    counts = {key: {"rows": n} for n, key in enumerate(("3", "4", "12", "NaN", "NULL"), 1)}
    result = context({"dictionary": {"sheets": {}}, "tables": []}, {"cant_alter_posibles": counts})
    assert result["rows_over_three"] == 5
