"""Copia reanudable de rondas locales. El origen se conserva intacto."""

import json
import re
import shutil
import sqlite3
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from mlflow.entities import Metric, Param

from pipelines.cache import digest
from shared.provenance import fingerprint
from tracking.local import EXPERIMENTS, NAME, Tracker, access

ROUTES = dict(zip(("exploracion", "seleccion", "perfiles", "pagos"),
                  ("batch", "selection", "profile-round", "payment-round"), strict=True))
LINKS = ("reference_run", "source_reference")


def history(root, run):
    # Solo lectura. La API de MLflow realiza todas las escrituras.
    with sqlite3.connect(f"file:{root / 'mlflow.db'}?mode=ro", uri=True) as db:
        return db.execute("SELECT key,value,timestamp,step FROM metrics WHERE run_uuid=? "
                          "ORDER BY key,timestamp,step,value", (run,)).fetchall()


def hashes(folder):
    result = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise ValueError("No se admiten enlaces en artefactos.")
        if path.is_file():
            item = fingerprint(path, folder)
            result[item["file"]] = item["sha256"]
    return result


def records(tracker, experiment):
    token = None
    while True:
        page = tracker.client.search_runs([experiment], page_token=token, max_results=500)
        yield from page
        token = page.token
        if not token:
            return


def inventory(tracker):
    items, skipped = {}, []
    for r in records(tracker, tracker.experiment):
        run = r.info.run_id
        tag = r.data.tags.get("round", "")
        match = re.fullmatch(r"([a-z]+)-v1-[a-f0-9]{32}", tag)
        if not match or match[1] not in ROUTES or r.info.status not in ("FINISHED", "FAILED"):
            skipped.append(run)
            continue
        folder = tracker.candidate(run)[1].parent
        events = history(tracker.root, run)
        items[run] = dict(destination=EXPERIMENTS[ROUTES[match[1]]], status=r.info.status,
                          start=r.info.start_time, end=r.info.end_time, tags=r.data.tags,
                          params=r.data.params, events=events, files=hashes(folder))
    return dict(items=items, skipped=sorted(skipped),
                counts=dict(Counter(v["destination"] for v in items.values())),
                versions=[v.version for v in tracker.client.search_model_versions()],
                bytes=sum(p.stat().st_size for p in tracker.root.rglob("*") if p.is_file()))


def backup(root, target):
    target.mkdir(parents=True)
    with sqlite3.connect(f"file:{root / 'mlflow.db'}?mode=ro", uri=True) as source:
        with sqlite3.connect(target / "mlflow.db") as db:
            source.backup(db)
    shutil.copytree(root / "artifacts", target / "artifacts")
    if hashes(root / "artifacts") != hashes(target / "artifacts"):
        raise ValueError("Respaldo incompleto.")
    with TemporaryDirectory(dir=target.parent) as tmp:
        restored = Path(tmp) / "restore"
        shutil.copytree(target, restored)
        with sqlite3.connect(restored / "mlflow.db") as db:
            if db.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                raise ValueError("Base restaurada inconsistente.")
        if hashes(target / "artifacts") != hashes(restored / "artifacts"):
            raise ValueError("Artefactos restaurados inconsistentes.")


def replicate(source, target, items):
    client = target.client
    mapping = {}
    for name in sorted({v["destination"] for v in items.values()}):
        dest = target.destination(name)
        for record in records(target, dest):
            origin = record.data.tags.get("origin_run")
            if origin in items:
                if origin in mapping or items[origin]["destination"] != name:
                    raise ValueError("Copia duplicada o mal dirigida.")
                mapping[origin] = record.info.run_id
        for origin, meta in items.items():
            if meta["destination"] == name and origin not in mapping:
                run = client.create_run(dest, start_time=meta["start"], tags={
                    "origin_run": origin, "origin_experiment": NAME, "copy_state": "pending",
                    "mlflow.runName": meta["tags"]["mlflow.runName"]})
                mapping[origin] = run.info.run_id

    for origin, run in mapping.items():
        meta = items[origin]
        tags = dict(meta["tags"])
        for key in LINKS:
            if key in tags:
                tags[key] = mapping.get(tags[key], tags[key])
        try:
            record, candidate = target.candidate(run, copying=True)
            if record.data.tags["copy_state"] != "verified":
                old = set(history(target.root, run))
                metrics = [Metric(*e) for e in meta["events"] if e not in old]
                params = [Param(k, v) for k, v in meta["params"].items() if k not in record.data.params]
                client.log_batch(run, metrics=metrics, params=params, synchronous=True)
                for key, value in tags.items():
                    if record.data.tags.get(key) != value:
                        client.set_tag(run, key, value)
                src = source.candidate(origin)[1].parent
                if meta["files"]:
                    client.log_artifacts(run, str(src))
                client.set_terminated(run, meta["status"], end_time=meta["end"])
            record = client.get_run(run)
            if (record.info.status != meta["status"] or record.info.start_time != meta["start"]
                    or record.info.end_time != meta["end"] or record.data.params != meta["params"]
                    or any(record.data.tags.get(k) != v for k, v in tags.items())
                    or history(target.root, run) != meta["events"] or hashes(candidate.parent) != meta["files"]):
                raise ValueError(f"Copia sin conciliar para {origin}")
            if record.data.tags["copy_state"] != "verified":
                client.set_tag(run, "copy_state", "verified")
        except Exception:
            client.set_tag(run, "copy_state", "incomplete")
            raise
    return mapping


def migrate(tracker, apply=False):
    root = tracker.root
    if tracker.client.get_experiment(tracker.experiment).name != NAME:
        raise ValueError("Se requiere el experimento histórico.")
    with access(root, exclusive=apply):
        before = inventory(tracker)
        items = before["items"]
        summary = {k: v for k, v in before.items() if k != "items"}
        summary.update(runs=len(items), metrics=sum(len(v["events"]) for v in items.values()))
        if not apply or not items:
            return summary
        if any(r.info.status == "RUNNING" for e in tracker.client.search_experiments()
               for r in records(tracker, e.experiment_id) if "origin_run" not in r.data.tags):
            raise ValueError("Hay ejecuciones activas. Reintentar cuando terminen.")
        folder = root.parent / "004-mlflow" / digest(items)
        folder.mkdir(parents=True, exist_ok=True)
        manifest = folder / "manifest.json"
        if not manifest.exists():
            with TemporaryDirectory(dir=folder) as tmp:
                stage = Path(tmp)
                backup(root, stage / "backup")
                trial = replicate(tracker, Tracker(stage / "trial"), items)
                if len(trial) != len(items) or inventory(tracker)["items"] != items:
                    raise ValueError("El inventario cambió durante el ensayo.")
                (stage / "backup").rename(folder / ("backup-" + stage.name))
            (folder / "inventory.json").write_text(json.dumps(before, indent=2, ensure_ascii=False))
        mapping = replicate(tracker, tracker, items)
        if inventory(tracker)["items"] != items:
            raise ValueError("El histórico cambió durante la copia.")
        result = dict(summary, mapping=mapping, verified=True)
        if manifest.exists() and json.loads(manifest.read_text())["mapping"] != mapping:
            raise ValueError("Cambió la correspondencia histórica.")
        if not manifest.exists():
            manifest.write_text(json.dumps(result, indent=2))
        return dict(summary, manifest=str(manifest), verified=True)
