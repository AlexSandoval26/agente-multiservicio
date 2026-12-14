"""Resultados de ajuste locales. Solo abrir artefactos propios del servicio."""

import hashlib
import json
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
from sklearn.base import BaseEstimator

from contracts.recipe import Transformer
from shared.provenance import fingerprint


# La caché de la sesión nunca forma parte del modelo serializado.
_session = ContextVar("transforms", default=None)


@contextmanager
def memory_cache(enabled):
    token = _session.set({} if enabled else None)
    try:
        yield
    finally:
        _session.reset(token)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def aligned(original, transformed):
    if not transformed.index.equals(original.index) or not transformed.columns.is_unique:
        raise ValueError("La transformación alteró filas u originó columnas duplicadas.")
    return transformed


class Step(BaseEstimator):
    def __init__(self, transformer: Transformer, key, directory, run):
        self.transformer = transformer
        self.key = key
        self.directory = directory
        self.run = run

    def fit(self, X, y=None):
        self.fit_transform(X, y)
        return self

    def fit_transform(self, X, y=None):
        memory = _session.get() if self.directory is None else None
        if memory is not None and self.key in memory:
            self.fitted_, result, self.origin_ = memory[self.key]
            self.schema_ = list(result)
            return aligned(X, result)
        if self.directory:
            folder = self.directory / self.key
            path = folder / "fit.joblib"
            info = folder / "manifest.json"
            if path.exists() and info.exists():
                try:
                    metadata = json.loads(info.read_text())
                    if (metadata["key"] == self.key and
                            metadata["file"] == fingerprint(path, folder)):
                        self.fitted_, result = joblib.load(path)
                        if list(result) == metadata["schema"]:
                            self.origin_ = metadata["run"]
                            self.schema_ = list(result)
                            return aligned(X, result)
                except (KeyError, ValueError, OSError, EOFError, TypeError):
                    pass  # Intermedio incompleto. Recalcular desde entradas verificadas.
        self.fitted_ = self.transformer
        result = aligned(X, self.fitted_.fit_transform(X, y))
        self.schema_ = list(result)
        self.origin_ = self.run
        if memory is not None:
            memory[self.key] = self.fitted_, result, self.run
        if self.directory:
            folder.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=folder) as temp:
                stage = Path(temp)
                joblib.dump((self.fitted_, result), stage / path.name)
                metadata = dict(file=fingerprint(stage / path.name, stage), key=self.key,
                                run=self.run, schema=self.schema_)
                (stage / info.name).write_text(json.dumps(metadata))
                (stage / path.name).replace(path)
                (stage / info.name).replace(info)
        return result

    def transform(self, X):
        result = aligned(X, self.fitted_.transform(X))
        if list(result) != self.schema_:
            raise ValueError("Esquema de salida distinto del ajuste.")
        return result

    def get_feature_names_out(self, input_features=None):
        return self.schema_
