import json

import pytest

from tracking.local import EXPERIMENTS, Tracker
from tracking.migration import migrate


def test_copy_and_resume(tmp_path):
    tracker = Tracker(tmp_path / "tracking")
    client = tracker.client
    originals = []
    for name in ("exploracion", "pagos", "otro"):
        with tracker.start("validation") as run:
            client.set_tag(run, "round", name + "-v1-" + "a" * 32)
            client.set_tag(run, "experiment_code", "EXP-011")
            if originals:
                client.set_tag(run, "reference_run", originals[0])
            for step in range(2):
                client.log_metric(run, "f1", .5 + .1 * step, step=step)
            originals.append(run)
    before = migrate(tracker)
    assert before["runs"] == 2 and before["skipped"] == originals[2:]
    active = client.create_run(tracker.experiment).info.run_id
    with pytest.raises(ValueError, match="activas"):
        migrate(tracker, True)
    client.set_terminated(active)
    result = migrate(tracker, True)
    with open(result["manifest"]) as stream:
        mapping = json.load(stream)["mapping"]
    left, right = [mapping[r] for r in originals[:2]]
    assert client.get_run(right).data.tags["reference_run"] == left
    assert client.get_run(originals[1]).data.tags["reference_run"] == originals[0]
    client.set_tag(right, "copy_state", "incomplete")
    assert migrate(tracker, True)["manifest"] == result["manifest"]
    dest = Tracker(tracker.root, EXPERIMENTS["payment-round"])
    assert len(client.search_runs([dest.experiment])) == 1
    assert client.get_run(right).data.tags["copy_state"] == "verified"
    with pytest.raises(ValueError):
        dest.compare(right, originals[1])
    assert dest.candidate(originals[0])[0].info.run_id == originals[0]
