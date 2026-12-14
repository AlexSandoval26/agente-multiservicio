"""Referencias legibles a las publicaciones inmutables de preparación."""

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from preparation.datasets import verify
from shared.provenance import SERVICE
from shared.schema import PERIOD, TARGET
from validation.analysis import read_split

ROOT = SERVICE.parents[1]


@dataclass(frozen=True)
class Dataset:
    name: str
    description: str
    directory: Path
    manifest: dict

    @property
    def columns(self):
        return self.manifest["predictors"]

    def summary(self):
        return dict(name=self.name, description=self.description, predictors=self.columns,
                    manifest=str(self.directory / "manifest.json"), version=self.directory.name,
                    months={k: v["months"] for k, v in self.manifest["outputs"].items()})

    def read(self, split):
        if split not in ("train", "validation"):
            raise ValueError("Partición reservada.")
        frame = read_split(self.directory, self.manifest, split)
        return separate(frame, self.columns)


def separate(frame, columns):
    keys = frame[["ID", PERIOD]].copy()
    return frame[columns].copy(), frame[TARGET].copy(), keys


def resolve(name, catalog=SERVICE / "datasets.toml", root=ROOT / "data/prepared"):
    with catalog.open("rb") as stream:
        entries = tomllib.load(stream)
    if not re.fullmatch(r"[a-z0-9-]+:v[1-9]\d*", name) or name not in entries:
        raise ValueError("Referencia de datos desconocida o sin versión.")
    entry = entries[name]
    if not re.fullmatch("[a-f0-9]{64}", entry["version"]):
        raise ValueError("Versión de datos inválida.")
    path = root / entry["version"]
    report = verify(path)
    names = report["predictors"]
    if len(set(names)) != len(names) or set(names) & {"ID", PERIOD, TARGET}:
        raise ValueError("Predictores inválidos.")
    return Dataset(name, entry["description"], path, report)
