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

El comando usa `E05_cambio_obligacion` si se omite `--case` y el modelo configurado en `llm.yaml` si se omite `--model` y no hay una configuración de entorno. `--help` muestra los casos habilitados. Para comparar candidatos, usar un archivo de informe por ejecución.

## Decisión de cobranza y sondeo proactivo

### Trabajo

- [x] T09 · R04, R07 y R14 · Detectar ofertas añadidas al texto y errores de monto o corte aunque el evento y el saldo estructurado sean correctos.
- [x] T10 · R06 y R13–R14 · Ejecutar E02 y tres variantes de E03 con elegibilidad sintética. Mantener la regresión E05.
- [x] T11 · R03, R05–R06 y R10 · Preparar contexto histórico, publicar una versión en SQLite y consultas de contexto y elegibilidad por HTTP y MCP.
- [x] T12 · R08–R09, R11 y R15 · Priorizar una obligación, abrir el sondeo simulado, registrar revisión interna y verificar traslado o cierre.
- [ ] T13 · R12 · Comparar el desempeño de dos proveedores de inferencia sobre los casos habilitados.
- [x] T14 · R04, R12–R14 · Ejecutar los casos habilitados con inferencia real obligatoria por turno. Conservar la intención informada y detectar cualquier uso de respaldo local.

### Evidencia

- El [dataset v2](../../services/conversational-agent/cases/v2.json) conserva las siete familias y contiene 18 conversaciones. Su [validación local](../../reports/008-agente-conversacional/validacion-v2.json) separa cobertura y criterios pendientes. Ejecutamos E02, E03 con restricción confirmada, opción reciente y servicio indisponible, y E05 con un clasificador simulado. Los cinco casos cumplieron sus criterios.
- La [preparación histórica](../../reports/008-agente-conversacional/preparacion-contexto.json) conservó las 112.549 obligaciones del lote de enero. Encontró cuota para 112.354, pago utilizable para 112.344, saldo de capital de diciembre para 29.040 y razón de egresos sobre ingresos para 86.318. La réplica SQLite concilió las 112.549 claves y dos importaciones de ese artefacto devolvieron la misma versión.
- En el [recorrido Gradio–agente–MCP](../../reports/008-agente-conversacional/proactivo-mcp-e2e.json), la obligación con score 0,92 quedó restringida y la de 0,50 quedó bajo el corte sintético de 0,70. Se priorizó 0,81. Se comprobó la distinción entre revisión interna y apertura, el traslado con comprobante, la repetición de apertura y el cierre por rechazo.
- [Pruebas MCP](../../reports/008-agente-conversacional/pruebas-mcp.txt) · [Pruebas del agente](../../reports/008-agente-conversacional/pruebas-agente-008.txt) · [Pruebas del evaluador](../../reports/008-agente-conversacional/pruebas-evaluacion-008.txt).
- Nemotron 3.5 Super VL gratuito con razonamiento desactivado pasó cinco conversaciones en modo de inferencia real. Los ocho turnos devolvieron JSON válido sin respaldo local. [E02](../../reports/008-agente-conversacional/openrouter-nemotron-real-E02_alternativas.json) · [E03 no elegible](../../reports/008-agente-conversacional/openrouter-nemotron-real-E03_no_elegible.json) · [E03 opción reciente](../../reports/008-agente-conversacional/openrouter-nemotron-real-E03_opcion_reciente.json) · [E03 elegibilidad ausente](../../reports/008-agente-conversacional/openrouter-nemotron-real-E03_elegibilidad_ausente.json) · [E05](../../reports/008-agente-conversacional/openrouter-nemotron-real-E05_cambio_obligacion.json).

### Abrir la demo en Gradio

Los comandos se ejecutan desde la raíz. La demo usa datos fabricados en una SQLite separada. Arrancar primero MCP en una terminal.

```bash
export COBRANZA_DB="$PWD/reports/008-agente-conversacional/mcp-demo.sqlite"
export COBRANZA_LOG="$PWD/reports/008-agente-conversacional/mcp-demo-fallos.jsonl"
uv run --locked --project services/collections-mcp python services/collections-mcp/src/preparar_demo_contexto.py
uv run --locked --project services/collections-mcp uvicorn --app-dir services/collections-mcp/src app:app --host 127.0.0.1 --port 8011 --no-access-log
```

En otra terminal iniciar Gradio y abrir `http://127.0.0.1:8010/demo/`. `POST /revisiones/proactivas` registra una recomendación interna y devuelve un mensaje propuesto cuando aplica.

```bash
export AGENT_DB="$PWD/reports/008-agente-conversacional/agente-demo.sqlite"
export AGENT_DEMO_MCP=http://127.0.0.1:8011/mcp
export AGENT_DEMO_MODEL=simulado
uv run --locked --project services/conversational-agent uvicorn --app-dir services/conversational-agent/src app:app --factory --host 127.0.0.1 --port 8010
```

- Elegir **Reactivo** o **Proactivo**, escribir el **ID del cliente** y pulsar **Iniciar sesión**. También se puede elegir un ejemplo del menú. Para probar un ID escrito, usar `100008`, un cliente sintético que no aparece entre los ejemplos. Volver a pulsar el botón crea otra sesión independiente y limpia el historial visible.
- En **Reactivo** el chat queda vacío hasta la primera pregunta. En **Proactivo**, el agente evalúa el perfil y escribe primero si procede el sondeo. Si el cliente dice «Sí, quiero saber más», el agente pide autorización. Responder «Sí autorizo» para trasladar al gestor simulado o «No gracias» para cerrar el chat. Con el perfil de score bajo, el agente se abstiene y el chat sigue disponible.
- Volver a ejecutar `preparar_demo_contexto.py` después de actualizar el repositorio. Publica los perfiles sintéticos de la demo y el ID `100008`. El agente comprueba los IDs escritos contra el lote sintético de MCP.
- El clasificador simulado permite recorrer el flujo sin credencial ni cuota de OpenRouter. FastAPI publica su interfaz en `http://127.0.0.1:8010/docs`.

### Arranque integrado con OpenRouter

La demo mantiene dos procesos activos. `collections-mcp` sirve los datos sintéticos y `conversational-agent` sirve Gradio y su API. `propensity` prepara datos y scores por lote cuando se necesitan. El arranque de esta demo usa el lote sintético que publica `preparar_demo_contexto.py`.

En una terminal, desde la raíz, preparar y arrancar MCP.

```bash
export COBRANZA_DB="$PWD/reports/008-agente-conversacional/mcp-demo.sqlite"
export COBRANZA_LOG="$PWD/reports/008-agente-conversacional/mcp-demo-fallos.jsonl"
uv run --locked --project services/collections-mcp python services/collections-mcp/src/preparar_demo_contexto.py
uv run --locked --project services/collections-mcp uvicorn --app-dir services/collections-mcp/src app:app --host 127.0.0.1 --port 8011 --no-access-log
```

Configurar `OPENROUTER_API_KEY` en `services/conversational-agent/.env` local. El agente lee el modelo predeterminado de [`llm.yaml`](../../services/conversational-agent/llm.yaml). En otra terminal, desde la raíz, arrancar Gradio con OpenRouter.

```bash
unset AGENT_DEMO_MODEL
export AGENT_DB="$PWD/reports/008-agente-conversacional/agente-demo.sqlite"
export AGENT_DEMO_MCP=http://127.0.0.1:8011/mcp
uv run --locked --project services/conversational-agent uvicorn --app-dir services/conversational-agent/src app:app --factory --host 127.0.0.1 --port 8010
```

Abrir `http://127.0.0.1:8010/demo/`. LangGraph aplica las reglas de apertura proactiva. El modelo interpreta el mensaje del cliente al responder al sondeo o escribir en un chat reactivo. El backend valida la intención y construye el mensaje con datos verificados. Para cambiar el modelo en Gradio, editar `llm.yaml` y reiniciar el agente. MCP puede seguir activo. Detener cada proceso con Ctrl+C en su terminal.

La configuración predeterminada de **Nemotron 3.5 Super VL gratuito** está en `llm.yaml`.

```yaml
model: openrouter/nvidia/nemotron-3.5-super-vl:free
reasoning: "off"
```

Los parámetros `--model` y `--reasoning` prevalecen al evaluar. Las variables opcionales `AGENT_LLM_MODEL` y `AGENT_LLM_REASONING` prevalecen sobre el YAML cuando están configuradas. Si solo se elige otro modelo, se usa el razonamiento del proveedor para ese candidato. Al migrar una instalación anterior, quitar las dos variables de modelo del `.env` para que el agente use el YAML y conservar `OPENROUTER_API_KEY`.

E05 pasó sus tres turnos con inferencia real leyendo este YAML como configuración predeterminada. [Informe de ejecución](../../reports/008-agente-conversacional/openrouter-predeterminado-e05.json)

### Comparar modelos de OpenRouter

Ejecutar el mismo caso por modelo y guardar un informe por ejecución. El caso aporta mensajes y datos sintéticos. LangGraph ejecuta el proceso, consulta el adaptador y genera los eventos. El modelo real recibe el mensaje, el historial reciente y las posiciones de las obligaciones disponibles para referirse a ellas. Las expectativas quedan en el evaluador. El informe contiene intención, modelo solicitado e informado, latencia, consumo y criterios por turno.

El comando con modelo real exige una inferencia válida por turno y deshabilita el respaldo local para esa evaluación. Un fallo del proveedor o un JSON inválido impiden que el caso pase. `--simulated` permite probar la lógica local cuando se necesita reproducirla sin proveedor.

```bash
mkdir -p reports/008-agente-conversacional
uv run --locked --project services/conversational-agent python services/conversational-agent/src/evaluate_agent.py --case E05_cambio_obligacion --model openrouter/google/gemma-4-26b-a4b-it:free > reports/008-agente-conversacional/gemma-e05-comparacion.json
uv run --locked --project services/conversational-agent python services/conversational-agent/src/evaluate_agent.py --case E05_cambio_obligacion --model openrouter/nvidia/nemotron-3.5-super-vl:free --reasoning off > reports/008-agente-conversacional/nemotron-e05-comparacion.json
```

Registrar cualquier error del proveedor como indisponibilidad o límite de uso. La comparación de calidad requiere respuestas de inferencia de los modelos evaluados.

El backend resuelve respuestas claras de interés, autorización y rechazo en el sondeo. Si OpenRouter falla durante una consulta, el agente puede reconocer localmente expresiones conocidas de saldo, selección o negociación. Gradio indica si un HTTP 429 activó ese respaldo y el informe conserva el error del proveedor.

### Revisar resultados de la demo

Ejecutar un caso y leer el JSON por turno. Para consultar un traslado de la revisión manual, listar los comprobantes de la base proactiva, copiar el identificador y pasarlo al visor de derivaciones.

```bash
uv run --locked --project services/conversational-agent python services/conversational-agent/src/evaluate_agent.py --simulated --case E02_alternativas
uv run --locked --project services/conversational-agent python -m sqlite3 reports/008-agente-conversacional/agente-demo-proactivo.sqlite 'SELECT id, session_id FROM handoffs ORDER BY rowid DESC LIMIT 10;'
uv run --locked --project services/conversational-agent python services/conversational-agent/src/consultar_derivacion.py --db reports/008-agente-conversacional/agente-demo-proactivo.sqlite --id COMPROBANTE
```

Los [resultados del recorrido integrado](../../reports/008-agente-conversacional/proactivo-mcp-e2e.json) muestran las obligaciones descartadas, la seleccionada, la apertura y el cierre del chat. El [flujo visual](flujo-agentico.md) explica cómo se decide cada transición.

El aviso `ClosedResourceError` del escritor SSE del SDK MCP 1.x puede aparecer al cerrar una sesión de transporte después de entregar la respuesta. El servicio filtra ese registro específico y conserva los demás errores de MCP. La demo distingue la indisponibilidad del servicio de una abstención por score bajo. [Incidencia del SDK](https://github.com/modelcontextprotocol/python-sdk/issues/3833)

Para reproducir la carga histórica usar una copia SQLite que conserve el lote de enero publicado por la 007. La ruta de salida y su manifiesto quedan fuera de Git.

```bash
raw=data/raw/prueba-analitica-modelo-opciones-de-pago-season-3
out=reports/008-agente-conversacional
uv run --locked --project services/propensity python services/propensity/src/preparar_contexto_cobranza.py --periodo 2024-01 --db reports/007-consultas/consultas.sqlite3 --desarrollo "$raw/prueba_op_base_pivot_var_rpta_alt_enmascarado_trtest.csv" --maestra "$raw/prueba_op_maestra_cuotas_pagos_mes_hist_enmascarado_completa.csv" --perfiles "$raw/prueba_op_master_customer_data_enmascarado_completa.csv" --salida "$out/contexto-2024-01.json"
COBRANZA_DB="$out/contexto-verificacion.sqlite" uv run --locked --project services/collections-mcp python services/collections-mcp/src/importar_contexto.py "$out/contexto-2024-01.json"
```

La prueba de negocio usa mensajes del protocolo local con texto verificable. La evaluación abierta de redacciones, la integración con un gestor real, la autorización de opciones en producción y las decisiones operativas de corte y desempate siguen pendientes.

### Cierre de sesión tras el traslado

- Con comprobante del gestor simulado, la sesión queda cerrada en SQLite, Gradio deshabilita el envío y la API devuelve HTTP 409 ante un turno nuevo. Repetir el turno que confirmó el traslado devuelve su resultado guardado sin crear otra derivación. Una sesión nueva vuelve a habilitar el chat.
- Sin comprobante, la sesión conserva la posibilidad de reintentar. El rechazo del cliente también cierra el sondeo. [Pruebas unitarias](../../services/conversational-agent/tests/conversation/test_proactive.py) · [Evidencia integrada](../../reports/008-agente-conversacional/proactivo-mcp-e2e.json)
