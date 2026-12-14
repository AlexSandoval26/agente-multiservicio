import pandas as pd

from evaluation.rounds import Round
from experiment import train_many
from tracking.local import Tracker


def test_round(dataset, tmp_path):
    tracker = Tracker(tmp_path)
    batch = Round(tracker)
    batch.profile["sampling"]["train"].update(fraction=.75, seed=16)
    results = train_many(tracker, batch.paths, None, lambda name: dataset, batch.profile, batch)
    assert len(results) == 8
    for result in results:
        record, path = tracker.candidate(result["run"])
        assert record.data.tags["round"] == batch.id
        assert "Decisión pendiente" not in record.data.tags["mlflow.note.content"]
        assert result["f1_gap"] == result["train_f1"] - result["f1"]
        assert record.data.metrics["fit_seconds"] > 0
        assert (path.parent / "curves.html").is_file()
        table = pd.read_csv(path.parent / "comparison.csv")
        assert table.run.tolist() == batch.runs
        assert table.delta_constant.iloc[0] == 0
        assert record.data.metrics["brier_gap"] == result["brier"] - result["train_brier"]
        assert (path.parent / "gaps/dashboard.html").is_file()
        assert pd.read_csv(path.parent / "gaps/comparison.csv").run.tolist() == batch.runs

    from evaluation.rounds import enrich
    assert enrich(tracker, batch.id)["runs"] == 8
    assert len(tracker.client.get_metric_history(batch.runs[0], "f1_gap_half")) == 1
