"""Validación descriptiva de las variables preparadas. No ajusta un modelo."""

import argparse
from pathlib import Path

from shared.report_paths import VALIDATION as VALIDATION_REPORTS
from validation.analysis import analyze, publish


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=VALIDATION_REPORTS)
    args = parser.parse_args()
    try:
        if (args.output.resolve().is_relative_to(args.dataset.resolve())
                or args.output.resolve() == args.dataset.resolve().parent):
            raise ValueError("La salida debe estar fuera de los datos preparados.")
        result = analyze(args.dataset)
        destination = publish(result, args.output)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(f"{len(result['features'])} predictores · {destination / 'report.html'}")


if __name__ == "__main__":
    main()
