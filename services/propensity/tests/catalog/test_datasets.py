import tomllib

import pytest

from catalog.datasets import resolve
from shared.provenance import SERVICE


def test_pinned_reference():
    entries = tomllib.loads((SERVICE / "datasets.toml").read_text())
    assert entries["cuotas-pagos:v1"]["version"] == (
        "d8f20f55fbd577e7ee95ba3b94a597c8c1a1ba4fda5bfe8c779e6b693a193fa9")


def test_reject_reference_and_corruption(dataset, tmp_path):
    catalog = tmp_path / "datasets.toml"
    root = dataset.directory.parent
    for name in ("preliminar", "cuotas-pagos", "cuotas-pagos:v2"):
        with pytest.raises(ValueError):
            resolve(name, catalog, root)
    for split in ("test", "oot"):
        with pytest.raises(ValueError, match="reservada"):
            dataset.read(split)
    (dataset.directory / "oot.csv").write_text("corrupto")
    with pytest.raises(ValueError, match="oot.csv"):
        resolve(dataset.name, catalog, root)
    catalog.write_text(catalog.read_text() * 2)
    with pytest.raises(tomllib.TOMLDecodeError):
        resolve(dataset.name, catalog, root)
