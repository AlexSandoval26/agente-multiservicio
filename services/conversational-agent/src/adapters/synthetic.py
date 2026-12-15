"""Entrada sintética del primer flujo, derivada del caso E05 versionado."""

import json
from pathlib import Path

SERVICE = Path(__file__).resolve().parents[2]
DEFAULT_CASE_ID = "E05_cambio_obligacion"
SUPPORTED_CASES = (DEFAULT_CASE_ID, "E02_alternativas", "E03_no_elegible",
                   "E03_opcion_reciente", "E03_elegibilidad_ausente")


def evaluation_case(case_id=DEFAULT_CASE_ID, version="2"):
    dataset = json.loads((SERVICE / f"cases/v{version}.json").read_text(encoding="utf-8"))
    return next(case for case in dataset["casos"] if case["id"] == case_id)


class SyntheticAccounts:
    def __init__(self, case=None):
        if case is None:
            case = evaluation_case()
        self.customer = case["contexto"]["cliente"]
        self.period = case["contexto"]["contacto"][:10]
        self.references = tuple(case["contexto"]["obligaciones"])
        self.balances = {
            reply["datos"]["obligacion"]: {
                **reply["datos"], "corte": reply["vigencia"][:10],
                "evidencia": f'{reply["fuente"]}:saldo:{reply["datos"]["obligacion"]}',
            }
            for turn in case["turnos"] for reply in turn["servicios"]
            if reply["servicio"] == "saldo" and reply["estado"] == "ok"
        }
        replies = {reply["servicio"]: reply for turn in case["turnos"] for reply in turn["servicios"]}
        eligibility = replies.get("elegibilidad", {})
        data = eligibility.get("datos", {})
        simulation = replies.get("simulacion", {}).get("datos", {})
        self.eligibility_data = {"estado": "sin_verificar", "evidencia": "elegibilidad_sintetica"}
        if eligibility.get("estado") == "ok":
            if data.get("motivo"):
                self.eligibility_data.update(estado="restringida", motivo=data["motivo"])
            else:
                options = [{"id": key, "cuota": simulation["cuotas"][key], "moneda": simulation["moneda"]}
                           for key in data.get("opciones", []) if key in simulation.get("cuotas", {})]
                self.eligibility_data.update(estado="vigente", opciones=options)

    def list_accounts(self, customer):
        return dict.fromkeys(self.references) if customer == self.customer else {}

    def balance(self, customer, reference):
        if reference in self.list_accounts(customer):
            return self.balances.get(reference)
        return None

    def eligibility(self, customer, reference):
        if reference not in self.list_accounts(customer):
            return {"estado": "sin_verificar"}
        return self.eligibility_data
