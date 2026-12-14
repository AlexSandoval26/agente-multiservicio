"""Comprobar la interfaz sobre la base temporal de test_lifecycle."""

import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen


def check(root):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    base = f"http://127.0.0.1:{port}"
    args = [str(Path(sys.executable).with_name("mlflow")), "server", "--host", "127.0.0.1",
            "--port", str(port), "--workers", "1", "--no-serve-artifacts",
            "--backend-store-uri", f"sqlite:///{root / 'mlflow.db'}"]
    env = dict(os.environ, MLFLOW_ENABLE_TELEMETRY="false", MLFLOW_DISABLE_AGENT_HINT="1")
    with subprocess.Popen(args, cwd=root, env=env) as server:
        try:
            for _ in range(120):
                if server.poll() is not None:
                    raise RuntimeError("El servidor terminó antes de responder.")
                try:
                    with urlopen(base, timeout=2) as page:
                        assert b"mlflow" in page.read().lower()
                    break
                except OSError:
                    time.sleep(.5)
            else:
                raise TimeoutError("MLflow no respondió.")
            url = base + "/api/2.0/mlflow/experiments/get-by-name?experiment_name=propensity-003"
            with urlopen(url, timeout=5) as response:
                experiment = json.load(response)["experiment"]["experiment_id"]
            body = json.dumps({"experiment_ids": [experiment]}).encode()
            query = Request(base + "/api/2.0/mlflow/runs/search", body,
                            {"Content-Type": "application/json"})
            with urlopen(query, timeout=5) as response:
                return {row["info"]["run_id"] for row in json.load(response)["runs"]}
        finally:
            if server.poll() is None:
                server.terminate()


if __name__ == "__main__":
    directory = Path(sys.argv[1]).resolve()
    assert (directory / "mlflow.db").is_file()
    runs = check(directory)
    assert len(runs) == 10 and runs == check(directory)
    print("Interfaz y API locales. Diez ejecuciones sintéticas tras reiniciar.")
