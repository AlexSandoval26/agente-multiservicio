import pandas as pd

from evaluation.selection import RECENCY, history, reduced
from experiment import selection
from tracking.local import Tracker


def test_window_and_recent_signal():
    assert reduced(.65, .65, .65) == history(6) + [RECENCY]
    assert reduced(.65, .66, .67) == history(3) + [RECENCY, "pago_1m", "cambio_cuota_1m"]


def test_selection_round(tmp_path, dataset):
    tracker = Tracker(tmp_path)
    result = selection(tracker, lambda name: dataset)
    rows = result["runs"]
    assert [r["predictors"] for r in rows[:5]] == [14, 11, 4, 4, 9]
    assert rows[-1]["predictors"] in (5, 7)
    for row in rows:
        record, folder = tracker.candidate(row["run"])
        assert record.data.tags["round"] == result["round"]
        assert row["delta_reference"] == row["f1"] - rows[0]["f1"]
        stats = pd.read_csv(folder.parent / "monthly.csv")
        assert set(stats.month) == {202308, 202309, 202310, 202311}
        assert stats.js_bits.between(0, 1).all()
        assert len(stats) == 4 * row["predictors"]
        assert (folder.parent / "gaps/dashboard.html").is_file()
