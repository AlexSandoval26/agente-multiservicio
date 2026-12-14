"""Valida casos JSON versionados y emite evidencia por caso y requisito."""

import argparse
import json
from collections import Counter
from pathlib import Path

from evaluation.contracts import FAMILIES, require, validate_case


def validate_dataset(dataset):
    version = dataset["version"]
    require(isinstance(version, str) and bool(version), "versión de dataset requerida")
    results = []
    identifiers = Counter(case.get("id") for case in dataset["casos"])
    for case in dataset["casos"]:
        errors = []
        try:
            validate_case(case)
            require(case["version"] == version, "versión distinta de la del dataset")
            require(identifiers[case["id"]] == 1, "identificador duplicado")
        except (KeyError, TypeError, ValueError, AttributeError) as error:
            errors.append(str(error))
        results.append({
            "id": case.get("id"), "familia": case.get("familia"),
            "requisitos": case.get("requisitos"), "valido": not errors, "errores": errors,
            "criterios_pendientes": sum(
                len(turn["esperado"].get("pendientes", [])) for turn in case["turnos"]
            ) if not errors else None,
        })
    coverage = Counter(result["familia"] for result in results if result["valido"])
    links = Counter(requirement for result in results if result["valido"]
                    for requirement in result["requisitos"])
    missing = sorted(FAMILIES - coverage.keys())
    return {
        "version": version, "valido": not missing and all(result["valido"] for result in results),
        "cobertura": dict(sorted(coverage.items())), "familias_faltantes": missing,
        "referencias_por_requisito": dict(sorted(links.items())),
        "casos": results,
    }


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
