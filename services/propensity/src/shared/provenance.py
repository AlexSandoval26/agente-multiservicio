"""Huellas de los archivos de entrada, código y entorno del servicio."""

import hashlib
from pathlib import Path

SERVICE = Path(__file__).resolve().parents[2]


def fingerprint(path, root):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"file": path.relative_to(root).as_posix(), "bytes": path.stat().st_size, "sha256": digest}


def code_hashes(*sources):
    """Rutas relativas a src/ y configuración de uv en la raíz del servicio."""
    files = [SERVICE / "src" / name for name in (*sources, "shared/provenance.py", "shared/schema.py")]
    files.extend(SERVICE / name for name in ("uv.lock", "pyproject.toml", ".python-version"))
    return {path.relative_to(SERVICE).as_posix(): fingerprint(path, SERVICE)["sha256"] for path in files}
