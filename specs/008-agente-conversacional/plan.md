# Plan de la feature 008 · Agente conversacional

## Primer incremento · Dataset y validación inicial

- Estado · Aprobado. [Tareas y evidencia del incremento](tasks.md).
- Alcance · Primer incremento de la [especificación 008](spec.md).

### Diseño propuesto

1. Definir el esquema JSON de cada caso con identificador, versión, familia E01–E07, requisitos, contexto sintético y turnos. Las entradas incluyen mensajes y respuestas simuladas de los servicios.
2. Definir expectativas por turno y conversación. Incluir etapas obligatorias, opcionales y prohibidas, orden parcial, retornos, acciones, hechos que comunicar y estado final. Reservar las expectativas para el evaluador.
3. Preparar casos versionados para las siete familias. Incluir variantes de rechazo, cambio de obligación, datos contradictorios, indisponibilidad y transferencia. En E01, usar una señal sintética de pago independiente del score de propensión. Identificar los criterios pendientes de definición de negocio.
4. Implementar un validador de casos y comprobar la comparación con eventos de control. Usar esos eventos para representar recorridos correctos y desviaciones conocidas antes de conectar el agente.

El código de evaluación se ubicará en `services/conversational-agent/src/` y sus verificaciones en `services/conversational-agent/tests/`. El comando de entrada quedará en la raíz de `src/`. El grafo, la API, Gradio y el registro de eventos en ejecución se abordarán en el incremento del agente.

### Tecnologías y dependencias

- Python 3.12 y uv. Usar JSON para los casos y fijar las dependencias que requiera el validador.
- La validación inicial usa datos y eventos sintéticos locales. Se puede ejecutar sin credenciales ni conexiones a OpenRouter o MCP.

### Ejecución local

- Ejecutar el validador desde la raíz del repositorio sobre la versión del dataset elegida. Consultar los [comandos reproducibles](tasks.md#reproducción).
- Obtener un resultado por caso y criterio, con referencias a los requisitos y un estado que permita identificar fallos de validación.

### Validación

| Requisito | Comprobación del incremento | Evidencia prevista |
| --- | --- | --- |
| R01 | Validar el esquema, la unicidad de los casos, la cobertura de E01–E07 y las referencias a turnos y requisitos. | Resultado por caso y resumen de cobertura. |
| R02 | Comparar secuencias sintéticas con las expectativas. Comprobar un recorrido válido, una etapa obligatoria ausente, un orden incorrecto y una etapa prohibida. | Resultado por criterio con la etapa o transición observada. |
| R03–R04 | Comprobar el contrato de eventos con datos de control. Detectar una acción prohibida y una etapa completada sin evidencia. | Informe de comparación que identifique el turno, el criterio y el evento relevante. |

Los eventos de control verifican el evaluador. El cumplimiento del agente se medirá después con conversaciones ejecutadas y evidencia de sus herramientas.

### Operación

- Conservar la versión del dataset, el comando reproducible y los resultados por caso y requisito.
- Registrar los criterios pendientes y su efecto sobre la cobertura. Corregir casos inválidos en la fuente y volver a ejecutar la validación.

### Decisiones pendientes

- Concretar la definición de mora temprana y señal de pago, la convención del plazo de cinco días y los criterios de selección de alternativas antes de fijar las expectativas dependientes.
- Confirmar las reglas de recurrencia y las condiciones de transferencia que requieran un resultado específico.

## Segundo incremento · Primer flujo del agente

- Estado · Borrador para aprobación.
- Alcance · Consulta reactiva de saldo con dos obligaciones sintéticas y cambio de selección, según `E05_cambio_obligacion`. El [dataset v1](tasks.md) fija las entradas y las expectativas.

### Diseño propuesto

- Implementar en `services/conversational-agent/` un grafo por turno. Las etapas reciben el mensaje, interpretan la intención, identifican la obligación, consultan el contexto cuando corresponda, preparan y validan la respuesta y guardan el estado de continuación.
- Conservar en la sesión el cliente, el orden de las referencias mostradas y la selección actual. El código resuelve las posiciones y valida la pertenencia al cliente antes de consultar. Ante una selección ambigua, el agente pide aclaración.
- Usar un adaptador de consulta con respuestas sintéticas de obligaciones y saldo. El agente recibe las entradas y los resultados de consulta. El evaluador recibe además las expectativas del caso.
- El modelo interpreta el mensaje y propone una salida JSON validada por el backend. Construir la parte factual de la respuesta con obligación, monto, moneda y fecha de corte obtenidos del adaptador. Si la salida del modelo es inválida, registrar la causa y responder según el estado disponible.
- FastAPI crea sesiones y procesa turnos. Gradio consume la misma API y permite iniciar una sesión sintética independiente.

### Tecnologías y dependencias

- Python 3.12 con uv, LangGraph para las transiciones, Pydantic para los contratos y SQLite para estado y eventos. Fijar las versiones en el archivo de bloqueo del servicio.
- LiteLLM en el backend conecta con OpenRouter. Usar `OPENROUTER_API_KEY` y `AGENT_LLM_MODEL` del `.env` local. Gemma 4 26B A4B gratuito es el primer candidato. Validar su salida JSON en la aplicación.
- FastAPI, Uvicorn y Gradio para la demostración local.

### Ejecución local

- Desde la raíz, ejecutar las pruebas con un modelo simulado y el adaptador sintético. Documentar comandos, puerto y ruta de la demostración al implementar.
- Ejecutar la misma conversación con Gemma 4 mediante LiteLLM para comprobar la conexión y capturar el resultado observado. Usar solo los datos sintéticos del caso.

### Validación

| Requisito | Comprobación | Evidencia prevista |
| --- | --- | --- |
| R02–R04 | Cruzar los eventos de los tres turnos de E05 con sus expectativas en el dataset v1. | Informe por turno y criterio con referencias a los eventos. |
| R05, R07 | Preguntar por la tarjeta, elegir la primera y cambiar a la segunda. Verificar la aclaración inicial, los saldos y la fecha de corte. Probar una selección inválida. | Respuestas y consultas sintéticas asociadas a cada turno. |
| R08 | Repetir un identificador de turno y simular una respuesta inválida o un fallo del modelo. | Resultado recuperado o error identificado, con intentos registrados. |
| R09–R10 | Abrir dos sesiones desde la demo y comprobar su aislamiento. Verificar que las trazas y salidas excluyan la clave. | Prueba de interfaz y comprobación de redacción. |
| R12 | Ejecutar la primera prueba con Gemma 4 y registrar modelo configurado, modelo informado, latencia, consumo disponible y resultado de validación JSON. | Evidencia inicial de un modelo. La comparación de dos modelos corresponde a una revisión posterior. |

### Operación

- Registrar conversación, turno, etapa, intento, resultado y referencia de evidencia en SQLite.
- Mantener distinguibles una selección ambigua, una consulta ausente y un fallo del modelo. Conservar el último estado confirmado para reanudar la sesión.
- El prototipo arranca en localhost y usa únicamente perfiles sintéticos. La integración operativa de saldos y el despliegue corresponden a incrementos posteriores.

### Decisiones pendientes

- Confirmar el contrato operativo de saldos antes de integrar un servicio real. La 007 publica obligaciones y propensión.
- Negociación, elegibilidad, acuerdos y atención humana requieren planes propios para completar las demás familias.
- La revisión de este plan precede a la implementación. [AGENTS.md](../../AGENTS.md)
