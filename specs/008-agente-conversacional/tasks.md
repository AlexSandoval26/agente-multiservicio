# Tareas de la feature 008 · Dataset y validación inicial

## Trabajo

- [x] T01 · R01 · Generar y versionar los casos E01–E07.
- [x] T02 · R01 · Validar el contrato, la versión y la consistencia del dataset.
- [x] T03 · R02–R04 · Comparar recorridos y acciones con eventos sintéticos de control.
- [x] T04 · R01–R04 · Conservar el procedimiento y la evidencia de las verificaciones.

## Evidencia

- T01 y T02 · El generador reproduce el [JSON v1](../../services/conversational-agent/cases/v1.json) byte a byte. El validador aceptó 17 casos en las siete familias y registró cuatro criterios pendientes en E01, E02 y E04.
- T03 y T04 · Pasaron nueve pruebas. Los controles detectaron cobertura incompleta, identificadores duplicados, turnos fuera de secuencia, etapas ausentes o fuera de orden, acciones prohibidas, falta de evidencia y eventos de ejecuciones mezcladas.
- [Informe de validación local](../../reports/008-agente-conversacional/validacion-v1.json) · [Resultados de pruebas locales](../../reports/008-agente-conversacional/pruebas-v1.txt). Los comandos regeneran ambos archivos fuera de Git.

## Reproducción

Desde la raíz del repositorio con uv y Python 3.12 disponibles.

```bash
mkdir -p reports/008-agente-conversacional
uv run --locked --offline --project services/conversational-agent python services/conversational-agent/src/validate_dataset.py services/conversational-agent/cases/v1.json > reports/008-agente-conversacional/validacion-v1.json
PYTHONPATH=services/conversational-agent/src uv run --locked --offline --project services/conversational-agent python -m unittest discover -s services/conversational-agent/tests/evaluation -v > reports/008-agente-conversacional/pruebas-v1.txt 2>&1
```

La primera prueba compara la salida del generador con el JSON versionado. Este comando permite reproducir el archivo.

```bash
uv run --locked --offline --project services/conversational-agent python services/conversational-agent/cases/generate_v1.py > services/conversational-agent/cases/v1.json
```

## Cierre del incremento

- Los resultados corresponden al dataset y al comparador con eventos de control. La aceptación del agente requiere conversaciones ejecutadas.
- El JSON contiene los hechos esperados y las afirmaciones que se deben evitar. La evaluación semántica, la captura de eventos desde el grafo y las integraciones corresponden al incremento del agente.
- Quedan pendientes los criterios de mora temprana y señal de pago, la convención del quinto día, el criterio de selección de alternativas y las reglas de recurrencia.

## Segundo incremento · Primer flujo del agente

### Trabajo

- [x] T05 · R02–R05 y R07 · Implementar y verificar el recorrido E05 con un modelo y saldos sintéticos.
- [x] T06 · R03, R08–R10 · Persistir turnos y eventos en SQLite. Verificar repetición idempotente, salida ante fallo del modelo e independencia de sesiones en FastAPI y Gradio.
- [x] T07 · R10 y R12 · Cargar OpenRouter desde el backend y permitir un modelo por ejecución. Registrar el modelo solicitado, el modelo informado, el consumo disponible y el resultado del contrato JSON.
- [ ] T08 · R12 · Completar la evaluación con respuestas de inferencia y comparar candidatos. Gemma 4 gratuito devolvió HTTP 429 en los tres turnos del primer intento.

### Evidencia

- Los controles locales resuelven los tres turnos de E05 y contrastan el recorrido, la aclaración y los saldos de 120000 y 90000 COP con sus fechas de corte. También comprueban una posición inválida, ausencia de consulta de saldo en ese turno, reenvío de un turno y recuperación tras una salida JSON inválida.
- Los endpoints de Gradio se verificaron con dos sesiones independientes. Una prueba del adaptador verifica la prioridad de `--model` y la ausencia de la clave en los metadatos del resultado.
- [Ejecución de Gemma 4](../../reports/008-agente-conversacional/gemma-e05.json) · Los tres turnos registraron `limite_de_uso`. El informe conserva el estado de error, los eventos y la latencia observada. La ejecución carece de respuestas de inferencia para juzgar aciertos del modelo.
- [Pruebas locales del agente](../../reports/008-agente-conversacional/pruebas-e05.txt).

### Reproducción del agente

Desde la raíz con Python 3.12, uv y el `.env` local del servicio. La demo queda en `http://127.0.0.1:8010/demo/`. La API documentada queda en `/docs`. Detener con Ctrl+C.

```bash
uv sync --locked --project services/conversational-agent
uv run --locked --project services/conversational-agent uvicorn --app-dir services/conversational-agent/src app:app --factory --host 127.0.0.1 --port 8010
```

La API abre una sesión con `POST /conversaciones` y recibe mensajes en `POST /conversaciones/{conversacion}/turnos`. Cada mensaje lleva `id` y `mensaje`. SQLite se guarda en `reports/008-agente-conversacional/conversaciones.sqlite`. Para elegir otra ruta al inicio, configurar `AGENT_DB` en el entorno del proceso.

```bash
mkdir -p reports/008-agente-conversacional
PYTHONPATH=services/conversational-agent/src uv run --locked --offline --project services/conversational-agent python -m unittest discover -s services/conversational-agent/tests/conversation -v > reports/008-agente-conversacional/pruebas-e05.txt 2>&1
uv run --locked --project services/conversational-agent python services/conversational-agent/src/evaluate_agent.py --case E05_cambio_obligacion --model openrouter/google/gemma-4-26b-a4b-it:free > reports/008-agente-conversacional/gemma-e05.json
```

El comando usa `E05_cambio_obligacion` si se omite `--case` y `AGENT_LLM_MODEL` si se omite `--model`. `--help` muestra los casos que admite la implementación actual. Para comparar candidatos, usar un archivo de informe por ejecución.
