from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from evaluation import optimization as opt


def test_selection():
    a, b, c = [dict(code=code, f1=f1, variables=n, sources=2, issue="", f1_gap=gap, predict_seconds=1.)
               for code, f1, n, gap in [("A", .7, 14, .03), ("B", .699, 14, -.01), ("C", .697, 13, .02)]]
    bounds = {("B", "A"): (-.002, .001), ("C", "A"): (-.005, 0.)}
    assert opt.choose([a, b, c], bounds, False) == [a, b]
    assert opt.choose([a, b, c], bounds, True) == [c]
    bounds["C", "A"] = (-.005, -.001)
    assert opt.choose([a, b, c], bounds, True) == [b]
    assert opt.choose([a, b], {("B", "A"): (-.005, -.001)}, False) == [a]
    b["f1"] = a["f1"]
    assert opt.choose([b, a], bounds, False)[0] == a
    b["f1"] += .01
    assert opt.choose([b, a], {("A", "B"): (-.02, -.01)}, True) == [b]
    for row in [a, b, c]:
        row["issue"] = "revisar"
    assert not opt.choose([a, b, c], bounds, True)


def test_business():
    x = pd.DataFrame({opt.RANK: ["ACEPTA ALTERNATIVA", "NO ACEPTA ALTERNATIVA", None],
                      opt.PAY: [1., 0., np.nan], opt.LATE: [3, 80, 0], "cambio_cuota_1m": [1, -1, 0],
                      "history_segmento": "A", "history_producto": "B", "development_desc_alternativa1": "C",
                      "meses_pago_observado_6m": 6, "cobertura_otras_obligaciones_6m": 1})
    events = pd.DataFrame(dict(month="202311", positive=[1, 0, 0], accepted=[1, 0, 0], known=[1, 1, 0]))
    table = opt.summarize(x, events, dict(ok=[.8, .2, .5], bad=[.2, .8, .5]))
    assert not opt.review(table, "ok")
    assert opt.RANK in opt.review(table, "bad")
    assert table.loc[table.known == 0, "acceptance"].isna().all()
    assert (table.groupby("field").rows.sum() == 3).all()
    assert table.loc[table.field == "history_producto", "acceptance"].item() == .5


def test_limits_and_scale(monkeypatch):
    client = SimpleNamespace(search_runs=lambda *args: [SimpleNamespace(info=SimpleNamespace(status="FAILED"))]*9)
    batch = opt.Batch(SimpleNamespace(client=client, experiment="1"), dict(stage="references", round="test"))
    pop = SimpleNamespace(train=([],), dataset=SimpleNamespace(directory=SimpleNamespace(name="data")),
                          info=dict(train_hash="train", evaluation_hash="nov", protocol="v1"))
    monkeypatch.setattr(opt, "configs", lambda *args: [("111", dict(branches={}, model="a", recipe="a:v1"), "id")])
    monkeypatch.setattr(opt, "validate", lambda *args: None)
    with pytest.raises(ValueError, match="Presupuesto"):
        opt.fit(batch, pop, None, {}, None)
    record = SimpleNamespace(info=SimpleNamespace(status="FINISHED"),
                             data=SimpleNamespace(tags=dict(stage="validation"),
                                                  params=dict(pop.info, version="data")))
    opt.check_scale(record, pop)
    record.data.params["train_hash"] = "different"
    with pytest.raises(ValueError, match="incompatibles"):
        opt.check_scale(record, pop)


def test_retry_and_deduplication(monkeypatch):
    recipe = dict(branches={}, model="a", recipe="a:v1")
    record = SimpleNamespace(info=SimpleNamespace(status="FINISHED", run_id="done"),
                             data=SimpleNamespace(tags={"experiment_code": "con-a"}))
    client = SimpleNamespace(search_runs=lambda *args: [record], get_run=lambda _: record)
    tracker = SimpleNamespace(client=client, experiment="1")
    batch = opt.Batch(tracker, dict(stage="confirmation", round="test"))
    pop = SimpleNamespace(train=([],))
    monkeypatch.setattr(opt, "configs", lambda *args: [("111", recipe, "id")] * 2)
    monkeypatch.setattr(opt, "validate", lambda *args: None)
    monkeypatch.setattr(opt, "check_scale", lambda *args: None)
    monkeypatch.setattr(opt, "artifact", lambda *args: recipe)
    assert opt.fit(batch, pop, None, {}, None) == ["done"]


def test_publish_curves_and_summary(tmp_path, monkeypatch):
    from unittest.mock import Mock

    from shared.schema import PERIOD

    x = pd.DataFrame({opt.RANK: ["ACEPTA ALTERNATIVA", "NO ACEPTA ALTERNATIVA"]*5,
                      opt.PAY: [1., 0.]*5, opt.LATE: [3, 80]*5, "cambio_cuota_1m": [1, -1]*5,
                      "history_segmento": "A", "history_producto": "B", "development_desc_alternativa1": "C",
                      "meses_pago_observado_6m": 6, "cobertura_otras_obligaciones_6m": 1})
    y = pd.Series([1, 0]*5)
    keys = pd.DataFrame({"ID": [f"{i}#x#y" for i in range(10)], PERIOD: "202311"})
    pop = SimpleNamespace(train=(x, y, keys.assign(**{PERIOD: "202310"})), validation=(x, y, keys), dataset=None)
    def events(_, part):
        return pd.DataFrame(dict(positive=y, accepted=y, known=1, month=part[2][PERIOD]))
    monkeypatch.setattr(opt, "responses", events)
    monkeypatch.setattr(opt, "check_scale", lambda *args: None)
    monkeypatch.setattr(opt, "publish_gaps", lambda *args: None)
    tracker = Mock()
    def record(code):
        params = dict(recipe=code+":v1", model="lightgbm:v1", predictors="13")
        metrics = dict(threshold=.5, tp=5, fp=0, f1=1., f1_gap=0., predict_seconds=.2)
        tags = dict(control=code, experiment_code=code)
        return SimpleNamespace(info=SimpleNamespace(run_id=code),
                               data=SimpleNamespace(params=params, metrics=metrics, tags=tags))
    tracker.client.get_run.side_effect = record
    batch = opt.Batch(tracker, dict(stage="references"))
    batch.scores = {name: np.array([.8, .2]*5) for name in ("a", "b")}
    state = opt.publish(batch, pop, ["a", "b"], None, tmp_path)
    assert state["selected"] == ["a", "b"]
    assert (tmp_path / "curves.html").is_file()
    assert len(pd.read_csv(tmp_path / "paired.csv")) == 2
