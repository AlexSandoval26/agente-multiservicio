"""Contrato de interpretación y acceso configurable a OpenRouter."""

import os
from pathlib import Path
from time import perf_counter
from typing import Literal

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, ValidationError

SERVICE = Path(__file__).resolve().parents[2]


class Intent(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    accion: Literal["consultar_saldo", "seleccionar", "negociar", "menor_cuota", "aceptar_traslado", "rechazar", "otra"]
    posicion: int | None = Field(ge=1)


class ModelFailure(Exception):
    def __init__(self, reason, metadata):
        super().__init__(reason)
        self.metadata = metadata


def openrouter(model_override=None):
    load_dotenv(SERVICE / ".env")
    model = model_override or os.environ.get("AGENT_LLM_MODEL", "")
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not model.startswith("openrouter/") or not api_key:
        raise ValueError("Configura AGENT_LLM_MODEL de OpenRouter y OPENROUTER_API_KEY")

    # Usar el catálogo incluido en LiteLLM y desactivar diagnósticos de peticiones.
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    os.environ.setdefault("LITELLM_TELEMETRY", "False")
    import litellm

    litellm.suppress_debug_info = True

    def interpret(message, choices, selected):
        metadata = {"modelo_solicitado": model}
        start = perf_counter()
        try:
            result = litellm.completion(
                model=model, api_key=api_key, timeout=15, num_retries=0,
                temperature=0, max_tokens=300, response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": (
                        "Clasifica el mensaje de un cliente de cobranza. Devuelve solo un objeto JSON "
                        'con "accion" igual a consultar_saldo, seleccionar, negociar, menor_cuota, aceptar_traslado, rechazar u otra y '
                        '"posicion" entera desde 1 o null. Usa seleccionar ante una referencia '
                        "ordinal explícita a la lista, incluso «ahora la segunda». Usa "
                        "consultar_saldo cuando pregunta por su deuda sin elegir una posición. "
                        "Usa negociar si pide opciones, menor_cuota si expresa esa preferencia, "
                        "aceptar_traslado si acepta el traslado y rechazar si declina. Usa otra fuera del flujo."
                    )},
                    {"role": "user", "content": f"Opciones en orden: {choices}. Selección previa: {selected}. Mensaje: {message}"},
                ],
            )
            metadata["modelo_informado"] = result.model
            if result.usage:
                metadata["consumo"] = {
                    key: getattr(result.usage, key, None)
                    for key in ("prompt_tokens", "completion_tokens", "total_tokens")
                }
            intent = Intent.model_validate_json(result.choices[0].message.content)
            metadata["json_valido"] = True
            return intent, metadata
        except ValidationError:
            metadata["json_valido"] = False
            raise ModelFailure("json_invalido", metadata) from None
        except Exception as error:
            status = getattr(error, "status_code", None)
            metadata["tipo_error"] = type(error).__name__
            if isinstance(status, int):
                metadata["estado_http"] = status
            reason = {400: "peticion_rechazada", 401: "credencial_rechazada", 429: "limite_de_uso"}.get(
                status, "modelo_indisponible"
            )
            raise ModelFailure(reason, metadata) from None
        finally:
            metadata["duracion_ms"] = round((perf_counter() - start) * 1000)

    return interpret
