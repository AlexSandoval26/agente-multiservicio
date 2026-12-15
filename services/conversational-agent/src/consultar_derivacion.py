"""Consulta el contexto de una derivación al gestor simulado."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, required=True)
    parser.add_argument("--id", required=True)
    args = parser.parse_args()
    with closing(sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        record = db.execute("SELECT payload FROM handoffs WHERE id=?", (args.id,)).fetchone()
    if record is None:
        parser.error("No se encontró esa derivación.")
    print(json.dumps(json.loads(record[0]), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
