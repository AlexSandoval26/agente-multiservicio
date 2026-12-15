"""Evalúa un caso compatible con el agente y emite el informe en JSON."""

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from adapters.synthetic import DEFAULT_CASE_ID, SUPPORTED_CASES, evaluation_case
from app import create_store
from models.intent import demo_interpret
from evaluation.runner import evaluate
from models.intent import openrouter
from evaluation.historical import CATALOG, preselect
from evaluation.historical_run import batch, dump


def historical_main(argv):
    parser = argparse.ArgumentParser(description="Evalúa recorridos sobre clientes históricos preseleccionados.")
    parser.add_argument("--db", required=True, type=Path, help="Copia SQLite de la publicación histórica.")
    parser.add_argument("--manifest", required=True, type=Path, help="Manifiesto privado de clientes.")
    parser.add_argument("--prepare", action="store_true", help="Fija la selección desde la publicación.")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--mcp", default="http://127.0.0.1:8011/mcp")
    parser.add_argument("--case", choices=[case["id"] for case in CATALOG], action="append")
    parser.add_argument("--model", action="append", default=[])
    parser.add_argument("--reasoning", choices=("default", "off"))
    parser.add_argument("--simulated", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.prepare:
            args.manifest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            dump(args.manifest, preselect(args.db))
            return 0
        if not args.out or args.simulated == bool(args.model) or len(set(args.model)) != len(args.model):
            parser.error("Indica --out y elige --simulated o uno o más modelos distintos.")
        cases = tuple(dict.fromkeys(args.case or [case["id"] for case in CATALOG]))
        manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
        results = batch(args.db, manifest, args.out, args.mcp, args.model or ["simulado"], cases,
                        simulated=args.simulated, reasoning=args.reasoning)
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps({"resultados": results, "informe": str(args.out / "comparacion.md")}, ensure_ascii=False))
    return int(any(counts.get("fallo", 0) or counts.get("fallo_ejecucion", 0) for counts in results.values()))


def main():
    if sys.argv[1:2] == ["historico"]:
        return historical_main(sys.argv[2:])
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
