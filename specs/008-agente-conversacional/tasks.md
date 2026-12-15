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

## Consulta histórica en Gradio

- [x] Consultar por ID enmascarado el lote de enero de 2024 publicado con contexto histórico (R05, R09 y R15).
- [x] Resolver ambas modalidades con un adaptador MCP y un archivo SQLite de sesiones (R03, R09 y R15).
- [x] Mantener las pruebas de opciones vigentes y traslado en el entorno sintético (R06, R11 y R13–R15).

### Abrir la demo en Gradio

Ejecutar los comandos desde la raíz del repositorio. La SQLite de contexto contiene los scores v1 de enero de 2024 y los hechos disponibles a su corte. Si falta el archivo, seguir los pasos para publicar el contexto al final de esta sección.

En la primera terminal, iniciar MCP. El servicio lee la publicación y registra evidencia en esa SQLite.

```bash
export COBRANZA_DB="$PWD/reports/008-agente-conversacional/contexto-verificacion.sqlite"
test -s "$COBRANZA_DB" && uv run --locked --project services/collections-mcp uvicorn --app-dir services/collections-mcp/src app:app --host 127.0.0.1 --port 8011 --no-access-log
```

Configurar `OPENROUTER_API_KEY` en `services/conversational-agent/.env`. El modelo predeterminado está en [llm.yaml](../../services/conversational-agent/llm.yaml).

En la segunda terminal, iniciar el agente y abrir [Gradio](http://127.0.0.1:8010/demo/). Los valores predeterminados son MCP en el puerto 8011, fecha de gestión de simulación 2024-01-15 y una base de sesiones `reports/008-agente-conversacional/agente-historico.sqlite`. Se pueden ajustar con `AGENT_MCP_URL`, `AGENT_GESTION_FECHA` y `AGENT_DB`. Detener los procesos con Ctrl+C.

```bash
uv run --locked --project services/conversational-agent uvicorn --app-dir services/conversational-agent/src app:app --factory --host 127.0.0.1 --port 8010 --no-access-log
```

1. Elegir **Reactivo** o **Proactivo**, escribir el **ID enmascarado del cliente** de la entrega de enero y pulsar **Iniciar sesión**. Pulsar el botón nuevamente abre una sesión independiente.
2. En **Reactivo**, escribir «¿Cuánto debo?». Si hay varias obligaciones, elegir una por su posición con un mensaje como «obligación 2». El saldo de capital se muestra con su fecha de corte cuando existe.
3. En **Proactivo**, el agente aplica el corte local por obligación, configurable con `AGENT_SONDEO_CORTE` (0,70 por defecto). Si habilita el sondeo y la elegibilidad sigue sin verificar, pregunta si interesa una revisión por un gestor. Una abstención mantiene disponible la consulta reactiva.
4. Si la apertura pregunta si autorizas el traslado, responde «Sí, trasládame». OpenRouter interpreta el mensaje y LangGraph registra el traslado local simulado y cierra la sesión al obtener el comprobante. «Sí, quiero saber más» pide información y genera una pregunta de confirmación. «No gracias» registra el rechazo y también cierra el chat proactivo.

La [API del agente](http://127.0.0.1:8010/docs) permite ejecutar las mismas modalidades. `POST /revisiones/proactivas` recibe `id` y `cliente` y registra una recomendación interna. La conversación consulta OpenRouter con el turno redactado y estados de conversación. Ante fallo del modelo, conserva la sesión para reintentar. La evaluación reproducible del modelo usa casos sintéticos.

### Comparar modelos de OpenRouter

Configurar `OPENROUTER_API_KEY` en `services/conversational-agent/.env` con la plantilla local. Ejecutar el mismo caso por modelo y guardar un informe por ejecución. El modelo predeterminado se lee de [llm.yaml](../../services/conversational-agent/llm.yaml). Los parámetros `--model` y `--reasoning` prevalecen sobre las variables opcionales `AGENT_LLM_MODEL` y `AGENT_LLM_REASONING` y sobre el YAML. El caso aporta mensajes y datos sintéticos. LangGraph ejecuta el proceso, consulta el adaptador y genera los eventos. El modelo real recibe el mensaje, el historial reciente y las posiciones de las obligaciones disponibles para referirse a ellas. Las expectativas quedan en el evaluador. El informe contiene intención, modelo solicitado e informado, latencia, consumo y criterios por turno.

El comando con modelo real exige una inferencia válida por turno y deshabilita el respaldo local para esa evaluación. Un fallo del proveedor o un JSON inválido impiden que el caso pase. `--simulated` permite probar la lógica local cuando se necesita reproducirla sin proveedor.

```bash
mkdir -p reports/008-agente-conversacional
uv run --locked --project services/conversational-agent python services/conversational-agent/src/evaluate_agent.py --case E05_cambio_obligacion --model openrouter/google/gemma-4-26b-a4b-it:free > reports/008-agente-conversacional/gemma-e05-comparacion.json
uv run --locked --project services/conversational-agent python services/conversational-agent/src/evaluate_agent.py --case E05_cambio_obligacion --model openrouter/nvidia/nemotron-3.5-super-vl:free --reasoning off > reports/008-agente-conversacional/nemotron-e05-comparacion.json
```

Registrar cualquier error del proveedor como indisponibilidad o límite de uso. La comparación de calidad requiere respuestas de inferencia de los modelos evaluados.

Para comprobar el modelo predeterminado, ejecutar el mismo comando con `--case` y sin `--model` ni `--reasoning`. La [ejecución previa de E05](../../reports/008-agente-conversacional/openrouter-predeterminado-e05.json) conserva el modelo y el resultado por turno.

### Revisar resultados de la demo

Ejecutar un caso y leer el JSON por turno. Para consultar un traslado de la revisión manual, listar los comprobantes de la base de sesiones, copiar el identificador y pasarlo al visor de derivaciones.

```bash
uv run --locked --project services/conversational-agent python services/conversational-agent/src/evaluate_agent.py --simulated --case E02_alternativas
uv run --locked --project services/conversational-agent python -m sqlite3 reports/008-agente-conversacional/agente-historico.sqlite 'SELECT id, session_id FROM handoffs ORDER BY rowid DESC LIMIT 10;'
uv run --locked --project services/conversational-agent python services/conversational-agent/src/consultar_derivacion.py --db reports/008-agente-conversacional/agente-historico.sqlite --id COMPROBANTE
```

Los [resultados del recorrido sintético anterior](../../reports/008-agente-conversacional/proactivo-mcp-e2e.json) muestran las obligaciones descartadas, la seleccionada, la apertura y el cierre del chat. El [flujo visual](flujo-agentico.md) explica cómo se decide cada transición.

El aviso `ClosedResourceError` del escritor SSE del SDK MCP 1.x puede aparecer al cerrar una sesión de transporte después de entregar la respuesta. El servicio filtra ese registro específico y conserva los demás errores de MCP. La demo distingue la indisponibilidad del servicio de una abstención por score bajo. [Incidencia del SDK](https://github.com/modelcontextprotocol/python-sdk/issues/3833)

Para reproducir la carga histórica usar una copia SQLite que conserve el lote de enero publicado por la 007. La ruta de salida y su manifiesto quedan fuera de Git.

```bash
cp -n reports/007-consultas/consultas.sqlite3 reports/008-agente-conversacional/contexto-verificacion.sqlite
raw=data/raw/prueba-analitica-modelo-opciones-de-pago-season-3
out=reports/008-agente-conversacional
uv run --locked --project services/propensity python services/propensity/src/preparar_contexto_cobranza.py --periodo 2024-01 --db reports/007-consultas/consultas.sqlite3 --desarrollo "$raw/prueba_op_base_pivot_var_rpta_alt_enmascarado_trtest.csv" --maestra "$raw/prueba_op_maestra_cuotas_pagos_mes_hist_enmascarado_completa.csv" --perfiles "$raw/prueba_op_master_customer_data_enmascarado_completa.csv" --salida "$out/contexto-2024-01.json"
COBRANZA_DB="$out/contexto-verificacion.sqlite" uv run --locked --project services/collections-mcp python services/collections-mcp/src/importar_contexto.py "$out/contexto-2024-01.json"
```

La prueba de negocio usa mensajes del protocolo local con texto verificable. La evaluación abierta de redacciones, la integración con un gestor real, la autorización de opciones en producción y las decisiones operativas de corte y desempate siguen pendientes.

### Cierre de sesión tras el traslado

- Con comprobante del gestor simulado, la sesión queda cerrada en SQLite, Gradio deshabilita el envío y la API devuelve HTTP 409 ante un turno nuevo. Repetir el turno que confirmó el traslado devuelve su resultado guardado sin crear otra derivación. Una sesión nueva vuelve a habilitar el chat.
- Sin comprobante, la sesión conserva la posibilidad de reintentar. El rechazo del cliente también cierra el sondeo. [Pruebas unitarias](../../services/conversational-agent/tests/conversation/test_proactive.py) · [Evidencia integrada](../../reports/008-agente-conversacional/proactivo-mcp-e2e.json)

### Verificar la consulta histórica

Con los servicios activos y la SQLite de contexto indicada en el arranque, ejecutar la prueba desde la raíz. La prueba elige internamente un cliente enmascarado y emite resultados agregados. Probar en una copia de las bases para mantener las sesiones de revisión aparte. Se puede repetir con MCP detenido y el agente en ejecución, agregando `--mcp-caido`.

```bash
uv run --locked --project services/conversational-agent python services/conversational-agent/tests/conversation/check_historical.py --url http://127.0.0.1:8010 --mcp http://127.0.0.1:8011 --db reports/008-agente-conversacional/contexto-verificacion.sqlite
```

Los escenarios sintéticos de integración se ejecutan con [la aplicación de pruebas](../../services/conversational-agent/tests/conversation/mcp_test_app.py) y [el lote de pruebas](../../services/collections-mcp/tests/carga/preparar_demo_contexto.py), con SQLite temporales para MCP y el agente.

- El recorrido [histórico](../../reports/008-agente-conversacional/historico-e2e.json) verificó el saldo al corte, la priorización por obligación, el sondeo sin oferta, el cierre por rechazo y la respuesta 404 para un ID ausente. La [prueba de indisponibilidad](../../reports/008-agente-conversacional/historico-mcp-indisponible.json) verificó HTTP 503 y el aviso en Gradio.
- Pasaron 6 pruebas de MCP, 12 de conversación, 13 del evaluador y el [recorrido sintético integrado](../../services/conversational-agent/tests/conversation/check_demo.py), incluido el cierre de sesión al confirmar el traslado.

### Validar OpenRouter en Gradio

- [x] R07–R09 y R11 · Reproducir «Si transladame» con inferencia real. Verificar el registro local, el cierre en Gradio y el HTTP 409 para el turno siguiente.
- [x] R10, R12 y R14 · Comprobar en el informe del turno el modelo informado, la acción tipada y la validación del JSON. Verificar también qué información sale del backend con una prueba de control.
- [x] R11 y R14–R15 · Probar otra aceptación, una negativa, un mensaje ambiguo, instrucciones de manipulación y un HTTP 429 simulado.

El [verificador](../../services/conversational-agent/tests/conversation/check_openrouter.py) usa el lote y la aplicación de pruebas indicados arriba. Arrancar el agente de pruebas con `AGENT_TEST_OPENROUTER=1`, el `PYTHONPATH` de `services/conversational-agent/src` y una SQLite temporal. Ejecutar el verificador con `--url` y `--db` de esa instancia.

[Resultado con Nemotron gratuito](../../reports/008-agente-conversacional/openrouter-gradio-sondeo.json) · Cinco respuestas válidas. Hubo dos comprobantes, correspondientes a las dos aceptaciones. En el caso del incidente Gradio bloqueó el envío y la API devolvió HTTP 409 para un nuevo turno. La negativa cerró el sondeo y las otras dos respuestas quedaron en aclaración. Pasaron 13 pruebas de conversación y 13 del evaluador.

El [recorrido con la publicación histórica](../../reports/008-agente-conversacional/historico-openrouter-e2e.json) verificó también el saldo a su corte, la selección por posición, el sondeo sin oferta y el cierre por rechazo con el arranque habitual.
