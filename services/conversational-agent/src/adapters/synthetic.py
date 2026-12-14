"""Entrada sintética del primer flujo, derivada del caso E05 versionado."""

import json
from pathlib import Path

SERVICE = Path(__file__).resolve().parents[2]
DEFAULT_CASE_ID = "E05_cambio_obligacion"
SUPPORTED_CASES = (DEFAULT_CASE_ID,)


def evaluation_case(case_id=DEFAULT_CASE_ID):
    dataset = json.loads((SERVICE / "cases/v1.json").read_text(encoding="utf-8"))
    return next(case for case in dataset["casos"] if case["id"] == case_id)


class SyntheticAccounts:
    def __init__(self, case=None):
        if case is None:
            case = evaluation_case()
        self.customer = case["contexto"]["cliente"]
        self.references = tuple(case["contexto"]["obligaciones"])
        self.balances = {
            reply["datos"]["obligacion"]: {
                **reply["datos"], "corte": reply["vigencia"][:10],
                "evidencia": f'{reply["fuente"]}:saldo:{reply["datos"]["obligacion"]}',
            }
            for turn in case["turnos"] for reply in turn["servicios"]
            if reply["servicio"] == "saldo" and reply["estado"] == "ok"
        }

    def list_accounts(self, customer):
        return self.references if customer == self.customer else ()

    def balance(self, customer, reference):
        if reference in self.list_accounts(customer):
            return self.balances.get(reference)
        return None
