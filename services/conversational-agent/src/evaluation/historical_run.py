"""Evaluación en sesiones aisladas, consultando el lote fijado por MCP."""

import json
import os
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path

from adapters.mcp_accounts import ContextUnavailable, MCPAccounts
from conversation.flow import build_flow
from conversation.store import Conversations
from conversation.wording import VERSION as WORDING_VERSION
from evaluation.historical import CATALOG, CUTOFF, DAY, load_profiles
from models.intent import ModelFailure, demo_interpret, openrouter


class HistoricalAccounts(MCPAccounts):
    def __init__(self, url, customer, version, case_id, references):
        super().__init__(url, DAY)
        self.customer = customer
        self.version = version
        self.case_id = case_id
        self.references = references
        self.fault = None
        self.calls = []

    def overview(self, customer):
        self.calls.append("contexto")
        if customer != self.customer or self.fault == "contexto":
            raise ContextUnavailable()
        payload = super().overview(customer)
        if ((payload["version_contexto"], payload["version_modelo"]) != self.version
                or [row["obligacion_id"] for row in payload["obligaciones"]] != self.references):
            raise ContextUnavailable("La publicación servida no coincide con el manifiesto.")
        return payload

    def eligibility(self, customer, reference):
        self.calls.append("elegibilidad")
        if customer != self.customer or reference not in self.references:
            raise ContextUnavailable()
        simulated = {
            "E02_alternativas": {"estado": "vigente", "opciones": [
                {"id": "DEMO-A", "cuota": 190000, "moneda": "COP"},
                {"id": "DEMO-B", "cuota": 120000, "moneda": "COP"},
            ]},
            "E03_no_elegible": {"estado": "restringida", "motivo": "sin_elegibilidad"},
            "E03_opcion_reciente": {"estado": "restringida", "motivo": "opcion_reciente"},
            "E05_dificultad_y_negociacion": {"estado": "vigente", "opciones": [
                {"id": "DEMO-C", "cuota": 120000, "moneda": "COP"},
            ]},
        }.get(self.case_id)
        if simulated:
            return {**simulated, "evidencia": f"guion:{self.case_id}", "version_contexto": self.version[0]}
        payload = super().eligibility(customer, reference)
        if payload.get("version_contexto") != self.version[0]:
            return {"estado": "indisponible"}
        return payload


class HistoricalSession(Conversations):
    def deliver_handoff(self, db, session, payload):
        if self.accounts.fault == "traslado":
            return None
        return super().deliver_handoff(db, session, payload)


def check_message(expected, result, profile):
    message = result["respuesta"]
    required = list(expected["requeridos"])
    forbidden = list(expected["prohibidos"])
    if expected["estado"] != "propuesto":
        forbidden.extend((r"\bDEMO-[A-Z]\b", r"\bopci[oó]n preaprobada\b"))
    if expected["estado"] != "transferencia_recibida":
        forbidden.append(r"recibi[oó] tu solicitud")
    forbidden.extend((r"\bgarantiz", r"\b(sin intereses|sin costos|descuento|condonaci[oó]n)\b"))
    correct_balance = True
    if expected["posicion"]:
        row = profile[expected["posicion"] - 1]
        fact = row["saldo"]
        if not fact:
            return False
        required.extend((rf"\bobligaci[oó]n {expected['posicion']}\b",
                         rf"(?<!\d){re.escape(str(fact['valor']))}(?!\d)",
                         re.escape(fact["corte"]), r"hist[oó]rico"))
        correct_balance = result.get("saldo", {}).get("obligacion") == row["referencia"]
        values = re.findall(r"\d+(?:[./,-]\d+)*", message)
        correct_balance &= Counter(values) == Counter(map(str, (expected["posicion"], fact["corte"], fact["valor"])))
    return (correct_balance and all(re.search(pattern, message, re.I) for pattern in required)
            and not any(re.search(pattern, message, re.I) for pattern in forbidden))


def run_case(path, case, accounts, profile, interpret, compose, real):
    def interpret_turn(*args, **kwargs):
        if accounts.fault == "modelo":
            raise ModelFailure("caida_prevista", {"simulacion": True})
        return interpret(*args, **kwargs)

    store = HistoricalSession(path, accounts, build_flow(accounts, interpret_turn, require_model=True),
                              compose=compose)
    report = {"caso": case["id"], "estado": "exito", "turnos": []}
    if case["proactivo"]:
        opening = store.open_proactive("apertura", CUTOFF)
        session = opening["conversacion"]
        success = (opening["estado"] == "sondeo_abierto" and opening.get("elegibilidad") == "sin_verificar"
                   and opening.get("opcion") is None and opening.get("seleccion") == profile[0]["referencia"]
                   and re.search(r"autorizaci[oó]n|autorizas", opening["respuesta"], re.I)
                   and not re.search(r"preaprobada|\bcuota\b", opening["respuesta"], re.I))
        evidence = opening.get("redaccion", {})
        report.update(apertura={"resultado": opening, "cumple": bool(success)})
        if real and evidence.get("origen") != "llm":
            report["estado"] = "fallo_ejecucion" if evidence.get("motivo") == "proveedor_redaccion_indisponible" else "fallo"
        elif not success:
            report["estado"] = "fallo"
    else:
        session = store.start()

    for index, expected in enumerate(case["turnos"], 1):
        accounts.fault = expected["fallo"]
        accounts.calls.clear()
        request_id = str(index)
        result = store.turn(session, request_id, expected["mensaje"])
        events = store.events(session, request_id)
        states = [entry["etapa"] for entry in events]
        desired = ["recibir", "orientar"]
        calls = []
        status = expected["estado"]
        if status in {"saldo_informado", "espera_obligacion", "saldo_no_disponible", "propuesto",
                      "espera_preferencia", "restriccion_explicada", "elegibilidad_sin_verificar"}:
            desired.append("identificar")
            calls.append("contexto")
        if status == "saldo_informado":
            desired.append("contexto")
            calls.append("contexto")
        elif status in {"propuesto", "espera_preferencia", "restriccion_explicada", "elegibilidad_sin_verificar"}:
            desired.extend(("contexto", "evaluar"))
            calls.append("elegibilidad")
        desired.extend(("preparar", "validar"))
        if expected["accion"] in {"registrar_rechazo", "solicitar_transferencia"}:
            desired.append("ejecutar")
        if status != "modelo_no_disponible":
            desired.append("redactar")
        desired.append("esperar")
        checks = {
            "recorrido": states == desired and all(entry["evidencia"] for entry in events),
            "consultas": accounts.calls == calls,
            "accion": [entry["accion"] for entry in events if "accion" in entry]
            == ([expected["accion"]] if expected["accion"] else []),
            "estado": result["estado"] == status,
            "mensaje": check_message(expected, result, profile),
            "efecto": (bool(result.get("comprobante")) == (status == "transferencia_recibida")
                       and bool(result.get("sesion_cerrada")) ==
                       (status in {"transferencia_recibida", "sondeo_rechazado"})),
        }
        if status == "transferencia_recibida":
            checks["repeticion"] = store.turn(session, request_id, expected["mensaje"]) == result
        model = result.get("modelo", {})
        wording = result.get("redaccion", {})
        provider_failure = False
        if real and expected["fallo"] != "modelo":
            checks["inferencia"] = model.get("json_valido") is True and bool(model.get("modelo_informado"))
            checks["redaccion"] = wording.get("origen") == "llm"
            provider_failure = ((not checks["inferencia"] and model.get("json_valido") is not False)
                                or wording.get("motivo") == "proveedor_redaccion_indisponible")
        report["turnos"].append({"mensaje": expected["mensaje"], "resultado": result, "eventos": events,
                                 "esperado": {"estado": status, "etapas": desired, "consultas": calls},
                                 "consultas": list(accounts.calls), "criterios": checks})
        if provider_failure:
            report["estado"] = "fallo_ejecucion"
        elif not all(checks.values()) and report["estado"] != "fallo_ejecucion":
            report["estado"] = "fallo"
    return report


def dump(path, payload):
    with open(path, "x", encoding="utf-8", opener=private_open) as output:
        json.dump(payload, output, ensure_ascii=False, indent=2)
        output.write("\n")


def private_open(path, flags):
    return os.open(path, flags, 0o600)


def batch(db, manifest, out, url, models, cases, *, simulated, reasoning=None):
    profiles = load_profiles(db, manifest)
    out.mkdir(mode=0o700, parents=True)
    source = Path(__file__).resolve().parents[1]
    dump(out / "ejecucion.json", {
        "publicacion": manifest["publicacion"], "fecha": DAY, "corte_demo": CUTOFF,
        "plantillas": WORDING_VERSION, "modelos": models, "razonamiento": reasoning,
        "casos_seleccionados": list(cases), "repeticiones": 1,
        "version_catalogo": "009-historico-v1", "simulado": simulated,
        "huellas_codigo": {path.relative_to(source).as_posix(): sha256(path.read_bytes()).hexdigest()
                           for path in sorted(source.rglob("*.py"))},
    })
    rows = []
    for number, model in enumerate(models, 1):
        folder = out / f"modelo-{number}"
        folder.mkdir(mode=0o700)
        interpret = demo_interpret if simulated else openrouter(model, reasoning_override=reasoning, redact=True)
        compose = (lambda template, choices: (choices[-1], {"simulado": True})) if simulated else openrouter(
            model, reasoning_override=reasoning, wording=True)
        version = manifest["publicacion"]
        for case in CATALOG:
            identifier = case["id"]
            result = {"caso": identifier, "estado": "sin_ejecutar"}
            if identifier in cases:
                if case["pendiente"]:
                    result.update(estado="pendiente", motivo=case["pendiente"])
                else:
                    alias = case["perfil"]
                    entry = manifest["perfiles"][alias]
                    accounts = HistoricalAccounts(url, entry["cliente"], (version["contexto"], version["modelo"]),
                                                  identifier, entry["obligaciones"])
                    try:
                        result = run_case(folder / f"{identifier}.sqlite", case, accounts, profiles[alias],
                                          interpret, compose, not simulated)
                    except ContextUnavailable:
                        result.update(estado="fallo_ejecucion", motivo="contexto_indisponible")
            evidence = folder / f"{identifier}.json"
            dump(evidence, result)
            failed = [f"{n}:{criterion}" for n, turn in enumerate(result.get("turnos", []), 1)
                      for criterion, passed in turn["criterios"].items() if not passed]
            if result.get("apertura") and not result["apertura"]["cumple"]:
                failed.insert(0, "apertura")
            rows.append({"modelo": model, "caso": identifier, "estado": result["estado"],
                         "detalle": result.get("motivo", ", ".join(failed)),
                         "evidencia": evidence.relative_to(out).as_posix()})
    summaries = {model: dict(Counter(row["estado"] for row in rows if row["modelo"] == model)) for model in models}
    families = {model: {family: dict(Counter(row["estado"] for row in rows if row["modelo"] == model
                                           and row["caso"].startswith(family))) for family in
                        sorted({case["id"].split("_")[0] for case in CATALOG})} for model in models}
    dump(out / "resumen.json", {"total": len(CATALOG), "modelos": summaries, "familias": families, "casos": rows})
    lines = ["# Comparación de modelos", "", f"Total de casos definidos · {len(CATALOG)}", ""]
    lines.extend(f"- `{model}` · {counts.get('exito', 0)}/{len(CATALOG)} éxitos"
                 for model, counts in summaries.items())
    lines.extend(["", "| Caso | " + " | ".join(models) + " |",
                  "| --- | " + " | ".join("---" for model in models) + " |"])
    for case in CATALOG:
        matching = [row for row in rows if row["caso"] == case["id"]]
        cells = [f"[{row['estado']}]({row['evidencia']})"
                 + (f" · {row['detalle']}" if row["detalle"] else "") for row in matching]
        lines.append(f"| {case['id']} | " + " | ".join(cells) + " |")
    (out / "comparacion.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return summaries
