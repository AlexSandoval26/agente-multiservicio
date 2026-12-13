from exploration.temporal import temporal


def test_year_boundary_and_invalid_dates(tmp_path):
    path = tmp_path / "history.csv"
    path.write_text("fecha_corte,fecha_pago_minima\n20231231,20240101.0\n"
                    "20240229,20240229\n20240229,20230229\n202413,None\n")
    result = temporal(path, ["fecha_corte", "fecha_pago_minima"], 1)
    assert result["months"] == {"202312": 1, "202402": 2}
    assert result["invalid_period"] == 1
    assert result["dates"]["fecha_pago_minima"] == {
        "valid": 2, "invalid": 1, "missing_or_marker": 1, "after_month": 1,
    }


def test_customer_day_and_undated_source(tmp_path):
    path = tmp_path / "customer.csv"
    path.write_text("year,month,ingestion_day\n2023,2,29\n2024,2,29\n")
    result = temporal(path, ["year", "month", "ingestion_day"], 2)
    assert result["months"] == {"202302": 1, "202402": 1}
    assert result["dates"]["ingestion_day"]["invalid"] == 1
    assert temporal(path, ["ID"], 1) is None
