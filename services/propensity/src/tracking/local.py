"""Registro local explícito de artefactos propios y resultados agregados."""

import fcntl
import json
import os
import platform
import subprocess
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlparse

import joblib

from contracts.recipe import load
from pipelines.cache import digest
from transformations.features import SeparationError
from shared.provenance import SERVICE, code_hashes, fingerprint

os.environ["MLFLOW_ENABLE_TELEMETRY"] = "false"
os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"

NAME = "propensity-003"
REGISTRY = NAME
EXPERIMENTS = load(SERVICE / "experiments.toml")["experiments"]


@contextmanager
def access(root, exclusive=False):
    with (root / ".tracking.lock").open("a") as lock:
        fcntl.flock(lock, (fcntl.LOCK_EX if exclusive else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        yield


def source():
    files = sorted((SERVICE / "src").rglob("*.py"))
    return code_hashes(*(p.relative_to(SERVICE / "src") for p in files))


class Tracker:
    def __init__(self, root, name=NAME):
        from mlflow import MlflowClient

        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        uri = f"sqlite:///{self.root / 'mlflow.db'}"
        self.client = MlflowClient(tracking_uri=uri, registry_uri=uri)
        self.experiment = self.destination(name)

    def destination(self, name):
        if name not in (NAME, *EXPERIMENTS.values()):
            raise ValueError("Experimento no configurado.")
        experiment = self.client.get_experiment_by_name(name)
        location = (self.root / "artifacts").as_uri()
        if experiment and (experiment.artifact_location != location or experiment.lifecycle_stage != "active"):
            raise ValueError("Destino MLflow incompatible.")
        return experiment.experiment_id if experiment else self.client.create_experiment(
            name, artifact_location=location)

    @contextmanager
    def start(self, stage):
        with access(self.root), self._start(stage) as run:
            yield run

    @contextmanager
    def _start(self, stage):
        run = self.client.create_run(self.experiment, tags={"stage": stage}).info.run_id
        try:
            commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=SERVICE,
                                    capture_output=True, text=True, check=False)
            self.client.log_param(run, "git", commit.stdout.strip() or "sin Git")
            self.client.log_param(run, "python", platform.python_version())
            self.client.log_dict(run, source(), "code.json")
            yield run
        except BaseException as error:
            self.client.set_tag(run, "failure", type(error).__name__)
            if isinstance(error, SeparationError):
                note = self.client.get_run(run).data.tags.get("mlflow.note.content", "")
                self.client.set_tag(run, "mlflow.note.content", note + "\n\n" + str(error))
            self.client.set_terminated(run, "FAILED")
            raise
        self.client.set_terminated(run)

    def details(self, run, recipe, dataset, population):
        cfg = recipe.config
        self.client.log_dict(run, cfg, "recipe.json")
        self.client.log_dict(run, population.info, "population.json")
        for key in ("selector", "train_hash", "evaluation_hash", "protocol"):
            self.client.log_param(run, key, population.info[key])
        self.client.log_param(run, "cv", population.profile["cross_validation"]["strategy"])
        self.client.log_param(run, "sampling", population.profile["sampling"]["train"]["strategy"])
        partitions = {name: {"sha256": part["sha256"], "months": part["months"]}
                      for name, part in dataset.manifest["outputs"].items()}
        self.client.log_dict(run, partitions, "partitions.json")
        self.client.log_param(run, "predictors", sum(len(b.columns) for b in recipe.branches))
        self.client.log_param(run, "threshold_rule", "max F1, mayor umbral en empate")
        self.client.set_tag(run, "mlflow.runName", cfg["recipe"])
        for key in ("recipe", "model", "dataset", "seed", "strategy", "alpha", "folds"):
            if key in cfg:
                self.client.log_param(run, key, cfg[key])
        for name, value in cfg.get("params", {}).items():
            self.client.log_param(run, name, value)
        self.client.log_param(run, "version", dataset.directory.name)
        self.client.log_param(run, "recipe_sha256", digest(cfg))
        self.client.set_tag(run, "reference", cfg["reference"])
        self.client.set_tag(run, "hypothesis", cfg["hypothesis"])
        warning = ""
        if cfg.get("strategy") in ("classic", "smoothed"):
            warning = "\n\nControl experimental. El mapa incluye la propia etiqueta de entrenamiento. Riesgo de sobreajuste."
        scope = "Validación interna sobre entrenamiento." if population.internal else "Validación externa."
        self.client.set_tag(run, "mlflow.note.content", cfg["hypothesis"] +
                            "\n\nReferencia · " + cfg["reference"] +
                            "\n\n" + scope + " Decisión pendiente." + warning)

    def woe(self, run, table, prefix=""):
        if not table.empty:
            self.client.log_text(run, table.to_csv(index=False), prefix + "woe.csv")

    def results(self, run, report, curve):
        for name, value in report.items():
            self.client.log_metric(run, name, value)
        self.client.log_dict(run, curve, "precision-recall.json")

    def compare(self, run, reference):
        records = [self.candidate(r)[0] for r in (run, reference)]
        stages = [r.data.tags.get("stage") for r in records]
        identities = [r.data.tags.get("origin_run", r.info.run_id) for r in records]
        if (identities[0] == identities[1] or any(r.info.status != "FINISHED" for r in records)
                or stages[0] != stages[1] or stages[0] not in ("validation", "internal")):
            raise ValueError("Seleccionar dos validaciones distintas y completas del mismo tipo.")
        left, right = (r.data.params for r in records)

        def equal(key):
            return key in left and left[key] == right.get(key)

        comparison = dict(run=run, reference=reference, same_version=equal("version"),
                          same_evaluation=equal("evaluation_hash"), same_protocol=equal("protocol"),
                          same_train=equal("train_hash"))
        if equal("version") and equal("evaluation_hash") and equal("protocol"):
            comparison["delta_f1"] = records[0].data.metrics["f1"] - records[1].data.metrics["f1"]
        if ("origin_run" in records[0].data.tags or
                (records[0].info.experiment_id != records[1].info.experiment_id and
                 self.client.get_experiment(records[0].info.experiment_id).name == NAME)):
            return comparison
        self.client.set_tag(run, "reference_run", reference)
        self.client.log_dict(run, comparison, f"comparisons/{reference}.json")
        return comparison

    def save(self, run, model, dataset, threshold):
        with TemporaryDirectory(dir=self.root) as temp:
            path = Path(temp) / "pipeline.joblib"
            joblib.dump(model, path)
            self.client.log_artifact(run, str(path), "candidate")
            info = dict(dataset=dataset.name, version=dataset.directory.name, threshold=threshold,
                        sha256=fingerprint(path, path.parent)["sha256"], code=digest(source()))
            self.client.log_dict(run, info, "candidate/metadata.json")
            self.client.log_param(run, "candidate", digest(info))
        loaded, _ = self.load(run)
        return loaded

    def candidate(self, run, *, copying=False):
        record = self.client.get_run(run)
        if not copying and record.data.tags.get("copy_state", "verified") != "verified":
            raise ValueError("Copia pendiente de conciliación.")
        if (record.info.lifecycle_stage != "active" or
                (record.info.experiment_id != self.experiment and
                 self.client.get_experiment(record.info.experiment_id).name not in (NAME, *EXPERIMENTS.values()))):
            raise ValueError("Experimento incompatible.")
        uri = urlparse(record.info.artifact_uri)
        folder = Path(unquote(uri.path)).resolve() / "candidate"
        if uri.scheme != "file" or not folder.is_relative_to(self.root / "artifacts"):
            raise ValueError("Se requiere un artefacto local del servicio.")
        return record, folder

    def load(self, run):
        record, folder = self.candidate(run)
        info = json.loads((folder / "metadata.json").read_text())
        path = folder / "pipeline.joblib"
        if (digest(info) != record.data.params["candidate"] or info["code"] != digest(source())
                or fingerprint(path, folder)["sha256"] != info["sha256"]):
            raise ValueError("Cambió el modelo, código o entorno del candidato.")
        return joblib.load(path), info

    def freeze(self, run):
        record, folder = self.candidate(run)
        if record.info.status != "FINISHED" or record.data.tags.get("stage") != "validation":
            raise ValueError("Se requiere una validación completada.")
        self.load(run)
        if not self.client.search_registered_models(filter_string=f"name = '{REGISTRY}'"):
            self.client.create_registered_model(REGISTRY)
        return self.client.create_model_version(REGISTRY, folder.as_uri(), run_id=run,
                                                tags={"candidate": record.data.params["candidate"]}).version

    def frozen(self, version):
        item = self.client.get_model_version(REGISTRY, str(version))
        model, info = self.load(item.run_id)
        if digest(info) != item.tags["candidate"]:
            raise ValueError("Versión congelada incompatible.")
        return model, info
