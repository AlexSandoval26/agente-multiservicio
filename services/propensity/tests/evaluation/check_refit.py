"""Verificar el registro y la entrega v2 sin recalcular la prueba reservada de v1."""
import csv
import json
import re
import sys
from pathlib import Path
from runpy import run_path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from catalog.datasets import ROOT
from evaluation.optimization import read
from pipelines.cache import digest
from shared.provenance import SERVICE, fingerprint
from tracking.local import EXPERIMENTS, REGISTRY, Tracker


def check():
    command = run_path(str(SERVICE / "src/refit"))
    base, out = command["BASE"], command["OUT"]
    first, current = [read(p / "delivery.json") for p in (base, out)]
    frozen, fit = read(base / "freeze.json"), read(out / "fit.json")
    tracker = Tracker(ROOT / "reports/003-experimentos", EXPERIMENTS["refit"])
    client = tracker.client
    for folder, receipt in [(base, first), (out, current)]:
        assert fingerprint(folder / receipt["file"], folder)["sha256"] == receipt["sha256"]
        version = client.get_model_version(REGISTRY, receipt["model_version"])
        assert version.run_id == receipt["source_run"]
        _, info = tracker.frozen(version.version)
        assert digest(info) == receipt["candidate"]
        assert info["threshold"] == first["threshold"] == current["threshold"]
    assert fit["script"] == fingerprint(SERVICE / "src/refit", SERVICE)
    assert fit["candidate"] == info and fit["run"] == current["source_run"]
    for run, stage, n in [(fit["run"], "refit", 568251), (fit["review"]["run"], "threshold_review", 467785)]:
        record, path = tracker.candidate(run)
        assert record.info.status == "FINISHED" and record.data.tags["stage"] == stage
        assert record.info.experiment_id == tracker.experiment
        assert int(record.data.params["train_rows"]) == n
        assert read(path.parent / "recipe.json") == frozen["recipe"]
        assert read(path.parent / "estimator.json") == read(tracker.candidate(first["source_run"])[1].parent / "estimator.json")
        assert (path.parent / "source/refit").read_bytes() == (SERVICE / "src/refit").read_bytes()
        woe = pd.read_csv(path.parent / "woe.csv")
        assert woe.loc[woe.code.eq(0), "woe"].eq(0).all()
        assert woe.loc[woe["map"].eq("train")].groupby("variable")["count"].sum().eq(n).all()
        assert woe["map"].nunique() == 6
    _, path = tracker.candidate(fit["run"])
    assert read(path.parent / "delivery.json") == current
    assert read(path.parent / "threshold_review.json") == fit["review"]
    assert command["compare_delivery"](base / first["file"], out / current["file"]) == current["comparison"]
    raw = ROOT / "data/raw"
    with (raw / frozen["sources"]["template"]["file"]).open(encoding="utf-8-sig") as tpl:
        ids = [row["ID"] for row in csv.DictReader(tpl)]
    assert len(ids) == len(set(ids)) == current["rows"] == 112549
    positives = 0
    with (out / current["file"]).open(encoding="utf-8", newline="") as stream:
        rows = csv.reader(stream)
        assert next(rows) == ["ID", "var_rpta_alt", "Prob_uno"]
        for expected, (key, label, p) in zip(ids, rows, strict=True):
            assert key == expected and label in ("0", "1")
            assert re.fullmatch(r"[01]\.\d{5}", p) and 0 <= float(p) <= 1
            assert int(label) == int(float(p) >= current["threshold"])
            positives += int(label)
    assert positives == current["positive"]
    print(json.dumps(dict(**current, negative=len(ids)-positives, experiment=tracker.experiment,
                          review=fit["review"]), indent=2))


if __name__ == "__main__":
    check()
