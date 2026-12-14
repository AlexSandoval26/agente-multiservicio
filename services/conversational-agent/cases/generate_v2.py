"""Casos v2. Extiende la decisión de cobranza sin modificar v1."""
import json

from generate_v1 import NEGOTIATE, case, cases, service, turn


def dataset():
    items = list(cases())
    items.append(case(
        "E03_elegibilidad_ausente", "R06 R07 R13 R14",
        turn("¿Qué acuerdo puedo hacer?", NEGOTIATE, "elegibilidad_sin_verificar",
             ["Explica que no se pudo verificar una opción vigente"],
             services=(service("elegibilidad", "indisponible"),),
             forbidden=("ofrecer", "registrar_acuerdo")),
    ))
    for item in items:
        item["version"] = "2"
        if item["familia"] in ("E02", "E03"):
            item["requisitos"] = sorted(set(item["requisitos"]) | {"R13", "R14"})
        if item["id"] == "E02_alternativas":
            item["turnos"][1]["esperado"]["opcion"] = "op_a"
            item["turnos"][1]["esperado"]["pendientes"] = ["Confirmar desempate y política operativa."]
    return {"version": "2", "casos": items}


if __name__ == "__main__":
    print(json.dumps(dataset(), ensure_ascii=False, indent=2))
