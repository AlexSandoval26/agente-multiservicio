"""Decisión del sondeo proactivo en la demostración local."""

from conversation.policy import POLICY_VERSION, Option
from adapters.mcp_accounts import ContextUnavailable


def assess_opening(accounts, customer, threshold):
    result = {"estado": "sondeo_omitido", "politica": POLICY_VERSION, "corte": threshold,
              "obligaciones": [], "respuesta": ""}
    try:
        overview = accounts.overview(customer)
    except ContextUnavailable:
        return dict(result, motivo="contexto_indisponible")
    if not overview["obligaciones"]:
        return dict(result, motivo="sin_obligaciones")
    result["consulta"] = overview.get("consulta")
    result["periodo"] = overview.get("periodo")
    result["modelo_score"] = overview.get("version_modelo")
    candidates = []
    for obligation in overview["obligaciones"]:
        reference = obligation["obligacion_id"]
        score = obligation.get("score")
        item = {"obligacion_id": reference, "score": score}
        result["obligaciones"].append(item)
        if not isinstance(score, (int, float)) or not 0 <= score <= 1:
            item["motivo"] = "score_sin_verificar"
        elif score < threshold:
            item["motivo"] = "score_bajo"
        else:
            eligibility = accounts.eligibility(customer, reference)
            version = overview.get("version_contexto")
            if version is not None and eligibility.get("version_contexto") != version:
                eligibility = {"estado": "indisponible", "evidencia": eligibility.get("evidencia")}
            item.update(consulta=eligibility.get("evidencia"), elegibilidad=eligibility["estado"])
            if eligibility["estado"] in {"restringida", "indisponible"}:
                item["motivo"] = "restriccion" if eligibility["estado"] == "restringida" else "consulta_indisponible"
            else:
                item["motivo"] = "candidata"
                candidates.append((obligation, eligibility))
    if not candidates:
        unavailable = any(item["motivo"] == "consulta_indisponible" for item in result["obligaciones"])
        return dict(result, motivo="elegibilidad_indisponible" if unavailable else "sin_candidatas")
    highest = max(obligation["score"] for obligation, _ in candidates)
    preferred = [(item, eligibility) for item, eligibility in candidates if item["score"] == highest]
    if len(preferred) != 1:
        return dict(result, motivo="empate_sin_criterio")
    obligation, eligibility = preferred[0]
    selected = obligation["obligacion_id"]
    product = (obligation.get("producto") or "").upper()
    description = {"ROTATIVOS": "crédito rotativo terminado", "TARJETA": "tarjeta terminada"}
    label = f"tu {description.get(product, 'obligación terminada')} en {obligation['numero'][-4:]}"
    options = eligibility.get("opciones", []) if eligibility["estado"] == "vigente" else []
    antecedents = [item for item in obligation.get("antecedentes", [])
                   if item["exposicion"] == "confirmada" and item.get("opcion")]
    # Con varias opciones vigentes el sondeo puede abrirse sin fijar una todavía.
    offer = options[0]["id"] if len(options) == 1 else None
    if offer:
        option = Option.model_validate(options[0])
        qualifier = "preaprobada" if option.preaprobada else "vigente"
        opening = (f"Hola. Identificamos una opción de pago {qualifier} para {label}. "
                   "Un gestor puede explicarte en qué consiste, sus condiciones y los pasos a seguir si decides continuar.")
    elif len(antecedents) == 1:
        offer = antecedents[0]["opcion"]
        opening = (f"Hola. Podemos retomar una opción de pago que ya conversamos para {label}. "
                   "Un gestor puede confirmar si sigue disponible y explicarte sus condiciones.")
    else:
        opening = (f"Hola. Identificamos una oportunidad para revisar opciones de pago para {label}. "
                   "Un gestor puede confirmar qué alternativas están disponibles para ti y explicarte sus condiciones.")
    opening += " ¿Me autorizas a trasladar este chat a un gestor para que te ayude?"
    for item in result["obligaciones"]:
        if item["motivo"] == "candidata":
            item["motivo"] = "priorizada" if item["obligacion_id"] == selected else "menor_propension"
    return dict(result, estado="sondeo_abierto", respuesta=opening, seleccion=selected, opcion=offer,
                elegibilidad=eligibility["estado"], motivo="mayor_propension_comparable",
                contexto_gestor={"hechos": obligation.get("hechos", {}), "antecedentes": antecedents,
                                 "vigencia": eligibility.get("hasta"), "consulta": eligibility.get("evidencia")})
