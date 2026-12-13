"""Preparar conjuntos mensuales para modelado e inferencia, sin entrenar."""

import argparse
import json
from pathlib import Path

from preparation.datasets import prepare, verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=Path("data/raw"))
    parser.add_argument("--output", type=Path, default=Path("data/prepared"))
    parser.add_argument("--chunk-size", type=int, default=100_000)
    parser.add_argument("--verify", type=Path, help="Verificar una versión local sin prepararla de nuevo.")
    args = parser.parse_args()
    try:
        report = verify(args.verify) if args.verify else prepare(args.input, args.output, args.chunk_size)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(json.dumps({"version": report["version"],
                      "rows": {k: v["rows"] for k, v in report["outputs"].items()}}))


if __name__ == "__main__":
    main()
