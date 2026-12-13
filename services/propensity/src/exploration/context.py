"""R06. Contraste de necesidades del producto con campos documentados."""

from decimal import Decimal, InvalidOperation

# Candidatos de consulta. Una coincidencia no certifica vigencia ni elegibilidad.
NEEDS = {
    "Identificación": ("nit_enmascarado", "num_oblig_enmascarado"),
    "Perfil": ("segmento", "segm", "tipo_cli", "total_ing", "egresos_mes"),
    "Obligación y mora": ("producto", "valor_cuota_mes", "saldo_capital", "vlr_vencido", "dias_mora_fin"),
    "Pagos y gestión": ("pago_total", "cant_acuerdo", "promesas_cumplidas", "marca_alt_apli"),
    "Opciones preaprobadas": ("cant_alter_posibles", "desc_alternativa1", "desc_alternativa2", "desc_alternativa3",
                              "alter_posible1_2", "alter_posible2_2", "alter_posible3_2"),
}
# Búsqueda parcial en nombre y comentario. Revisar las coincidencias con negocio.
TERMS = {
    "Restricciones y elegibilidad": ("restric", "elegib", "inhabil"),
    "Vigencia y espera": ("vigencia", "espera", "vencimiento"),
    "Fechas de contacto y acuerdos": ("fecha de contacto", "fecha_contacto", "fecha_acuerdo", "fecha de acuerdo"),
}


def above_limit(groups):
    total = 0
    for value, counts in groups.items():
        try:
            number = Decimal(value)
        except InvalidOperation:
            continue
        if number.is_finite() and number > 3:
            total += counts["rows"]
    return total


def context(inventory, crosses):
    coverage = {}
    matches = {need: [] for need in TERMS}
    sheets = inventory["dictionary"]["sheets"]
    for table in inventory["tables"]:
        sheet = sheets.get(table["dictionary_sheet"], {})
        fields = {c["name"]: sheet[c["name"]]["comment"] for c in table["columns"]
                  if c["name"] in sheet and sheet[c["name"]]["comment"].strip()}
        coverage[table["file"]] = {need: [key for key in keys if key in fields] for need, keys in NEEDS.items()}
        for key, comment in fields.items():
            for need, terms in TERMS.items():
                if any(word in f"{key} {comment}".casefold() for word in terms):
                    matches[need].append({"file": table["file"], "field": key})
    options = crosses.get("cant_alter_posibles")
    return {"documented": coverage, "term_matches": matches, "search_terms": TERMS,
            "rows_over_three": above_limit(options) if options is not None else None}
