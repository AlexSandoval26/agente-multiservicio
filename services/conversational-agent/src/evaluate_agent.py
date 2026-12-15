"""Evalúa un caso compatible con el agente y emite el informe en JSON."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from adapters.synthetic import DEFAULT_CASE_ID, SUPPORTED_CASES, evaluation_case
from app import create_store
from models.intent import demo_interpret
from evaluation.runner import evaluate
from models.intent import openrouter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=SUPPORTED_CASES, default=DEFAULT_CASE_ID,
                        help="Caso del dataset. Por defecto: %(default)s.")
    parser.add_argument("--model", help="Modelo LiteLLM. Por defecto usa llm.yaml o AGENT_LLM_MODEL.")
    parser.add_argument("--reasoning", choices=("default", "off"),
                        help="Control de razonamiento. Por defecto usa llm.yaml o AGENT_LLM_REASONING.")
    parser.add_argument("--simulated", action="store_true", help="Usa el clasificador local de la demostración.")
    args = parser.parse_args()
    if args.simulated and (args.model or args.reasoning):
        parser.error("Elige --simulated o configura un modelo real.")
    try:
        interpret = demo_interpret if args.simulated else openrouter(args.model, reasoning_override=args.reasoning)
    except ValueError as error:
        parser.error(str(error))
    with TemporaryDirectory() as temp:
        case = evaluation_case(args.case)
        store = create_store(Path(temp) / "evaluation.sqlite", interpret, case=case, require_model=not args.simulated)
        report = evaluate(store, case, require_model=not args.simulated)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["cumple"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
