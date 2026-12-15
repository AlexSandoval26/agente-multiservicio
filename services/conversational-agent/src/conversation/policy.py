"""Reglas comprobables de la política sintética de cobranza."""

from pydantic import BaseModel, ConfigDict, Field


class Option(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    id: str = Field(min_length=1)
    cuota: int = Field(gt=0)
    moneda: str = Field(pattern=r"^[A-Z]{3}$")
    preaprobada: bool = False
    cuota_referencia: int | None = Field(default=None, gt=0)


POLICY_VERSION = "008-politica-local-v1"


def decide_eligibility(evidence, low_installment):
    decision = {"accion": "informar_indisponibilidad", "motivo": "sin_verificar",
                "politica": POLICY_VERSION, "evidencia": evidence.get("evidencia")}
    if evidence["estado"] == "restringida" and evidence["motivo"] in {"opcion_reciente", "sin_elegibilidad"}:
        decision.update(accion="explicar_restriccion", motivo=evidence["motivo"])
        return "restriccion_explicada", decision
    if evidence["estado"] != "vigente":
        return "elegibilidad_sin_verificar", decision
    options = [Option.model_validate(option) for option in evidence["opciones"]]
    decision.update(accion="aclarar_preferencia", motivo="preferencia_o_comparabilidad")
    if not low_installment or not options or len({option.moneda for option in options}) != 1:
        return "espera_preferencia", decision
    ordered = sorted(options, key=lambda option: option.cuota)
    if len(ordered) > 1 and ordered[0].cuota == ordered[1].cuota:
        return "espera_preferencia", decision
    decision.update(accion="ofrecer", motivo="menor_cuota_comparable",
                    opcion=ordered[0].model_dump(include={"id", "cuota", "moneda"}))
    return "propuesto", decision
