from runpy import run_path

import pandas as pd
import pytest

from shared.provenance import SERVICE

diag = run_path(str(SERVICE / "src/evaluation/diagnosis"))


def test_common_mix():
    table = pd.DataFrame([
        ("nov", "a", 20, 10, 10), ("nov", "b", 10, 1, 9), ("nov", "c", 10, 0, 10),
        ("oct", "a", 10, 5, 5), ("oct", "b", 20, 2, 18)
    ], columns=["month", "group", "rows", "tp", "fp"]).assign(fn=0, tn=0)
    mix = diag["composition"](table)
    assert mix["adjusted_dec"] == pytest.approx(mix["november"])
    assert mix["excluded_nov"] == .25
    assert mix["december"] != mix["november"]


def test_missing_new_and_reconciliation():
    data = pd.DataFrame(dict(client=["x", "x", "y"], month="m", y=[1, 0, 0], score=.7,
                             tp=[1, 0, 0], fp=[0, 1, 1], fn=0, tn=0, known=[1, 1, 0],
                             accepted=0, product=["a", "b", None]))
    groups = diag["labels"](data.iloc[:1], data, "product")
    assert groups.tolist() == ["a", "Nuevo", "Ausente"]
    totals = data.groupby("month")[diag["COUNTS"]].sum()
    result = diag["summarize"](data, groups, totals)
    assert result.acceptance.isna().sum() == 1
    with pytest.raises(ValueError):
        diag["summarize"](data, groups, totals + 1)


def test_conservative_choice(tmp_path):
    compare = run_path(str(SERVICE / "src/evaluation/challengers"))
    table = pd.DataFrame(dict(name=["control", "control", "pagos", "pagos"], scale="full",
                              delta=[0, 0, .01, .02], lower=[0, 0, -.001, .01],
                              threshold=.3, gap=.01, variables=14, predict_seconds=1))
    compare["decide"](table, tmp_path)
    import json
    assert json.loads((tmp_path / "decision.json").read_text())["selected"] == "control"


def test_replay_rejects_changed_keys_or_scores(monkeypatch):
    import hashlib
    import numpy as np
    from sampling.population import key_digest
    from shared.schema import PERIOD, TARGET

    command = run_path(str(SERVICE / "src/error_analysis"))
    frame = pd.DataFrame({"ID": ["a#b#c", "d#e#f"], PERIOD: "202311",
                          TARGET: [1, 0], command["COVER"]: [1, 1]})
    p = np.array([.8, .2])
    expected, _ = command["evaluate"](frame[TARGET].to_numpy(), p, np.ones(2), .4)
    monkeypatch.setattr(pd, "read_csv", lambda *a, **kw: pd.DataFrame([dict(run=command["RUN"], **expected)]))
    frozen = dict(candidate=dict(threshold=.4), reference=dict(
        rows=2, keys=key_digest(frame), scores=hashlib.sha256(p.tobytes()).hexdigest()))
    assert command["verify"](frame, p, frozen, "202311")["f1"] == 1
    for rows, probabilities in [(frame.iloc[::-1], p), (frame, p+.01)]:
        with pytest.raises(ValueError):
            command["verify"](rows, probabilities, frozen, "202311")


def test_monthly_metrics_and_cut():
    import numpy as np
    from shared.schema import PERIOD, TARGET
    compare = run_path(str(SERVICE / "src/evaluation/challengers"))
    x = pd.DataFrame({"pay": np.tile([0., 1.], 60)})
    keys = pd.DataFrame({TARGET: x.pay.astype(int), PERIOD: np.repeat(["202310", "202311", "202312"], 40)})
    events = pd.DataFrame({"known": True, "accepted": x.pay})
    train, nov, dec = np.split(np.arange(120), 3)
    fitted = compare["fit"](dict(model="lightgbm:v1", seed=42), x, train, keys[TARGET])
    calibration = []
    rows, _ = compare["measure"]([(fitted, x)], keys, events, train, [nov, dec], .5,
                                  "control", "sample", calibration)
    assert [r["month"] for r in rows] == ["202311", "202312"]
    assert rows[0]["threshold"] == rows[1]["threshold"]
    assert sum(t.rows.sum() for t in calibration) == 80


def test_all_designs_with_arrow_and_unseen_categories():
    import numpy as np
    compare = run_path(str(SERVICE / "src/evaluation/challengers"))
    y = pd.Series(np.tile([0, 1], 60))
    train = np.arange(100)
    base = pd.DataFrame({c: y.astype(float) for c in compare["DROP"] + [
        "frecuencia_pago_positivo_6m", "cambio_cuota_1m", "producto"]})
    raw = pd.DataFrame({"producto": ["a", "b"]*50 + ["c"]*20})
    fields = compare["PAY"] + compare["CLIENT"] + compare["CROSS"] + ["respuesta"]
    extra = pd.DataFrame({c: y.astype("double[pyarrow]") for c in fields})
    extra["sin_soporte"] = np.nan
    designs = compare["variants"](base, raw, extra, train, ["producto"])
    assert len(designs) == 11
    assert designs["nativa"][1].producto.iloc[100:].isna().all()
    for _, matrix in designs.values():
        assert "sin_soporte" not in matrix
        model = compare["fit"](dict(model="lightgbm:v1", seed=42, params={"n_estimators": 2}),
                               matrix, train, y)
        assert np.isfinite(compare["scores"]([(model, matrix)], np.arange(100, 120))).all()
