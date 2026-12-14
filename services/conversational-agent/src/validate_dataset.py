"""Valida casos JSON versionados y emite evidencia por caso y requisito."""

import argparse
import json
from pathlib import Path

from evaluation.dataset import validate_dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    args = parser.parse_args()
    try:
        report = validate_dataset(json.loads(args.dataset.read_text(encoding="utf-8")))
    except (OSError, KeyError, TypeError, ValueError, AttributeError) as error:
        report = {"valido": False, "error": str(error)}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["valido"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
