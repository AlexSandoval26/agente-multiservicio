"""Comprueba Gradio, una consulta vía MCP y la sesión tras reiniciar."""

import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen


def abrir(ruta, datos):
    request = Request(
        "http://127.0.0.1:8010" + ruta,
        data=json.dumps(datos).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=10) as response:
        if response.status != 201:
            raise RuntimeError("La API no creó la apertura solicitada.")
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidencia", type=Path)
    parser.add_argument("--reinicio", action="store_true")
    args = parser.parse_args()

    with urlopen("http://127.0.0.1:8010/demo/", timeout=10) as response:
        if response.status != 200 or b"gradio" not in response.read().lower():
            raise RuntimeError("Gradio no devolvió la página de la demo.")

    cliente = {"cliente": "sintetico_sondeo"}
    apertura = abrir("/conversaciones/proactivas", dict(cliente, id="prueba-arranque-010"))
    scores = sorted(item["score"] for item in apertura["obligaciones"])
    if not apertura["conversacion"] or scores != [0.5, 0.81, 0.92]:
        raise RuntimeError("La apertura proactiva vía MCP no devolvió una sesión.")

    if args.reinicio:
        anterior = json.loads(args.evidencia.read_text())
        if apertura != anterior:
            raise RuntimeError("El reinicio cambió la sesión o su apertura.")
        if not abrir("/conversaciones", cliente).get("conversacion"):
            raise RuntimeError("No se pudo volver a consultar la publicación vía MCP.")
        print("Gradio, sesión recuperada y nueva consulta vía MCP tras el reinicio.")
    else:
        args.evidencia.write_text(json.dumps(apertura, ensure_ascii=False, indent=2) + "\n")
        print("Gradio y apertura vía MCP verificados.")


if __name__ == "__main__":
    main()
