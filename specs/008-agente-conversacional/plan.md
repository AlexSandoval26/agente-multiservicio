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

- Estado · Aprobado. Flujo local implementado y verificado con modelo simulado. Prueba de Gemma 4 pendiente de una respuesta de inferencia. [Tareas y evidencia](tasks.md#segundo-incremento--primer-flujo-del-agente)
- Alcance · Consulta reactiva de saldo con dos obligaciones sintéticas y cambio de selección, según `E05_cambio_obligacion`. El [dataset v1](tasks.md) fija las entradas y las expectativas.

### Diseño propuesto

- Implementar en `services/conversational-agent/` un grafo por turno. Las etapas reciben el mensaje, interpretan la intención, identifican la obligación, consultan el contexto cuando corresponda, preparan y validan la respuesta y guardan el estado de continuación.
- Conservar en la sesión el cliente, el orden de las referencias mostradas y la selección actual. El código resuelve las posiciones y valida la pertenencia al cliente antes de consultar. Ante una selección ambigua, el agente pide aclaración.
- Usar un adaptador de consulta con respuestas sintéticas de obligaciones y saldo. El agente recibe las entradas y los resultados de consulta. El evaluador recibe además las expectativas del caso.
- El modelo interpreta el mensaje y propone una salida JSON validada por el backend. Construir la parte factual de la respuesta con obligación, monto, moneda y fecha de corte obtenidos del adaptador. Si la salida del modelo es inválida, registrar la causa y responder según el estado disponible.
- FastAPI crea sesiones y procesa turnos. Gradio consume la misma API y permite iniciar una sesión sintética independiente.

### Tecnologías y dependencias

- Python 3.12 con uv, LangGraph para las transiciones, Pydantic para los contratos y SQLite para estado y eventos. Fijar las versiones en el archivo de bloqueo del servicio.
- LiteLLM en el backend conecta con OpenRouter. Usar `OPENROUTER_API_KEY` y `AGENT_LLM_MODEL` del `.env` local. La evaluación acepta `--model` para sustituir el valor por defecto. Gemma 4 26B A4B gratuito es el primer candidato. Validar su salida JSON en la aplicación.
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

## Tercer incremento · Siguiente mejor acción

- Estado · Aprobado e implementado con datos sintéticos. [Evidencia](tasks.md#decisión-de-cobranza-y-sondeo-proactivo)
- Alcance · Corregir los controles de evaluación de E05 e implementar la decisión de cobranza con E02 y E03. [Flujo visual](flujo-agentico.md)

### Diseño propuesto

1. **Cerrar el falso positivo del evaluador.** Añadir controles que alteren el mensaje observado y mantengan intactos los eventos y el resultado estructurado. El informe debe fallar si aparece una oferta no autorizada o si cambia el saldo o corte comunicado. Mantener E05 como regresión.
2. **Definir los contratos de los nodos.** Separar intención, hechos verificados, elegibilidad, decisión, ejecución y mensaje. Reusar la sesión, LangGraph, el registro SQLite y el evaluador. El LLM clasifica el mensaje. El código aplica la política y valida las transiciones.
3. **Implementar una política sintética explícita para E02 y E03.** En E02, si el cliente pide menor cuota, elegir la menor entre alternativas vigentes y comparables en la misma moneda. Si falta la preferencia decisiva, pedir aclaración. Si falta comparabilidad o hay empate sin criterio, comunicar la limitación y pedir el dato que permita resolverla. En E03, explicar la restricción confirmada sin emitir una oferta ni inventar la fecha de nueva elegibilidad.
4. **Registrar una decisión verificable.** Guardar acción, alternativa cuando aplique, razón, versión de política y referencias de contexto y elegibilidad. La respuesta de los casos tendrá hechos verificables y el evaluador comprobará el texto entregado además del registro. Las expectativas permanecen reservadas al evaluador.
5. **Ejecutar E02 y E03 de extremo a extremo.** Reusar la API y la demo para seleccionar los casos habilitados. Conservar la evidencia por turno para comparar la decisión, las llamadas y la respuesta.

### Tecnologías y dependencias

- Reusar LangGraph, Pydantic, FastAPI, Gradio, SQLite y LiteLLM con OpenRouter.
- Usar simulaciones explícitas de elegibilidad y condiciones del plan. Si se incluye propensión como contexto, conservar el significado, periodo y versión de la 007. La política consulta elegibilidad antes de permitir una oferta.

### Ejecución local

- Extender los comandos existentes para seleccionar E02 y E03. La validación de aceptación se reproduce con un clasificador simulado y los casos versionados.
- Ejecutar la regresión E05 y comprobar la API y la demo. La prueba con un proveedor LLM se registra aparte por modelo, disponibilidad y resultado.

### Validación

| Requisito | Comprobación | Evidencia prevista |
| --- | --- | --- |
| R04, R07, R14 | Alterar solo el mensaje observado para introducir una oferta indebida, un importe erróneo o una fecha de corte incorrecta. | El evaluador rechaza cada control e identifica el criterio afectado. |
| R06, R13 | E02 solicita la menor cuota entre alternativas vigentes y comparables. Ante preferencia faltante o empate sin resolver, el agente pide aclaración. | Acción, alternativa, criterio y condiciones coinciden con la política sintética. |
| R06, R13–R14 | E03 prueba cliente inelegible y aplicación reciente. Una respuesta de elegibilidad ausente o fallida se distingue de una restricción confirmada. | Ruta y mensaje verificables. Una oferta indebida falla por la acción o por el texto. |
| R02–R05, R08–R10 | Conservar la regresión E05, los turnos repetidos y el aislamiento de sesiones. | Comparación de recorridos y resultados por turno en el informe de pruebas. |

- Medir decisiones correctas sobre turnos evaluables por escenario. Informar el denominador, las rutas cubiertas y los casos pendientes.
- Para cerrar este incremento, los casos habilitados deben cumplir las decisiones y criterios de su contrato, y todos los controles negativos de oferta indebida, importe incorrecto y corte incorrecto deben fallar. Esto define aceptación técnica del conjunto de control.

### Operación

- Conservar versión del caso y de la política, decisión, respuesta, eventos y comprobaciones por turno.
- Si la elegibilidad no se puede verificar, el grafo elige una aclaración o una salida con el estado verificado. Las rutas pendientes de transferencia deben indicar cuándo dependen de un comprobante externo.

### Decisiones pendientes

- La regla de menor cuota se propone para el caso sintético E02. La política operativa requiere criterios, desempates y datos confirmados.
- La entrega aún debe completar gestión proactiva, acuerdos, rechazos, escalamiento, integración analítica de extremo a extremo y cobertura del requisito de agentes coordinados.
- Los mecanismos de producción se documentarán como propuesta. Su implementación queda fuera del prototipo aprobado.

## Incremento posterior · Priorización y sondeo proactivo

- Estado · Aprobado e implementado en la demostración local. [Evidencia](tasks.md#decisión-de-cobranza-y-sondeo-proactivo)
- Alcance · Extender `collections-mcp` con contexto y elegibilidad para R15. Reusar las decisiones E02–E03 y los controles de evaluación del tercer incremento antes de conectar el sondeo proactivo.

### Diseño propuesto

1. **Preparar contexto al corte.** Crear `services/propensity/src/preparar_contexto_cobranza.py` para tomar las claves del lote de enero y proyectar el contexto histórico. Reusar la lectura por bloques y la alineación histórica de `preparation/remaining.py`, junto con la selección de perfil de `preparation/profiles.py`. Incluir cuota, pagos, mora, saldo al corte y perfil financiero disponible. Retener solo los campos necesarios y conservar fuente, fecha, faltantes y motivo de ambigüedad. Exportar un artefacto local con versión, periodo y manifiesto de huellas y cobertura.
2. **Publicar en la SQLite de cobranza.** Crear `services/collections-mcp/src/importar_contexto.py` usando el patrón de publicación de la 007. Guardar el contexto versionado, vinculado a las claves y al lote del score. Cargar elegibilidad de demostración desde una fuente sintética explícita y con vigencia propia. Verificar huellas, claves y referencias antes de activar la carga en una transacción. La repetición de una publicación idéntica reutiliza su versión. La carga inicial se ensaya en una base aislada. Las correcciones conservan la versión que sustenta consultas anteriores.
3. **Ampliar HTTP y MCP con dos lecturas.** `GET /clientes/{cliente}/contexto-cobranza?periodo=...` expone `consultar_contexto_cobranza`. En una llamada devuelve las obligaciones puntuadas, score y versión, datos históricos disponibles, referencias y fechas de corte. `GET /obligaciones/{obligacion_id}/elegibilidad?fecha=...` expone `consultar_elegibilidad`. Devuelve opciones y condiciones vigentes, restricción confirmada o autorización sin verificar. Reusar el registro de consultas y conservar el identificador de evidencia. El backend del agente comprueba que la obligación corresponde a la sesión antes de consultar elegibilidad.
4. **Integrar un cliente MCP en el agente.** Al abrir un perfil sintético en Gradio, registrar un identificador de apertura, consultar las obligaciones del cliente y aplicar el filtro de sondeo por obligación. Priorizar el score comparable más alto entre las que permiten sondeo. El empate sin criterio produce una revisión pendiente. El gestor que pide una revisión recibe una recomendación interna. En Gradio, la misma política puede abrir un chat una sola vez y deja disponible la ruta reactiva si se abstiene.
5. **Resolver el sondeo.** Usar la exposición verificable para mencionar antecedentes concretos. Ofrecer condiciones solo con respaldo de elegibilidad vigente. Ante aceptación del traslado, enviar al gestor simulado la obligación, la opción, el contexto pertinente y las referencias de evidencia. Comunicar recepción solo con comprobante. Ante rechazo, registrar la decisión y cerrar el chat proactivo.

### Tecnologías y dependencias

- Mantener los tres servicios independientes. `propensity` produce el artefacto de datos. `collections-mcp` publica y sirve consultas. `conversational-agent` consume el contrato, decide y evalúa. Cada servicio conserva su entorno uv.
- Reusar SQLite, FastAPI, MCP sobre Streamable HTTP y LangGraph. La integración de la demo se inicia con perfiles, score y elegibilidad sintéticos. La preparación histórica se verifica localmente con resultados agregados. Los identificadores y datos de la carga histórica quedan fuera de Git, del proveedor LLM y de las conversaciones de prueba.

### Ejecución local

- Desde la raíz, ejecutar primero el preparador, publicar el lote de scores y cargar su contexto en una SQLite de prueba. El script de preparación conserva la cobertura agregada por fuente y el importador devuelve la versión publicada.
- Iniciar `collections-mcp` y luego el agente para la demostración integrada. Documentar los comandos exactos, las rutas y las opciones de configuración al implementar. Reusar `evaluate_agent.py` para reproducir los casos y cruzar decisión, ejecución, respuesta y consultas MCP.

### Validación

| Requisito | Comprobación | Evidencia prevista |
| --- | --- | --- |
| R03–R05, R07 y R10 | Conciliar claves y cobertura por fuente. Probar cortes estrictamente anteriores al periodo de gestión, valores ausentes, coincidencias ambiguas, reintento y carga fallida. | Informe agregado y referencias de versión. La publicación anterior sigue consultable después de un fallo. |
| R05–R06 y R13–R14 | Probar ambas lecturas por HTTP y MCP. Verificar una oferta de diciembre sin confirmación en enero, una opción vigente, una restricción confirmada y una consulta indisponible. | Resultado, fuente, fecha y registro de consulta. Las cuatro consultas de la 007 mantienen sus contratos. |
| R08–R09 y R15 | Probar tres valores de frontera del corte, score mayor bloqueado, score ausente, empate, abstención total y apertura repetida. Enviar una consulta reactiva después de abstenerse. | Motivo por obligación, selección o abstención, y como máximo un mensaje de apertura por evento. |
| R11, R13–R15 | Abrir el chat con opción vigente o antecedente histórico. Probar autorización de traslado con comprobante, fallo del gestor y rechazo. | El gestor simulado recibe contexto y evidencia. La respuesta distingue traslado de aprobación. El rechazo cierra el chat proactivo. |

### Operación y decisiones pendientes

- Conservar la versión de la política, identificadores de lote y contexto, datos observados, referencias de consultas y resultado por turno. Exponer solo las referencias y los campos autorizados para el consumidor local.
- El corte operativo, el desempate de negocio, la fuente real de elegibilidad y el canal de transferencia real siguen pendientes. Los controles sintéticos usan un corte configurable y dejan los empates sin criterio para revisión.

## Incremento posterior · Consulta histórica por MCP

- Estado · Aprobado e implementado. [Arranque y evidencia](tasks.md#consulta-histórica-en-gradio)
- Alcance · Hacer que Gradio consulte por ID los clientes enmascarados del lote histórico y simplificar el arranque. Conservar los flujos reactivo, proactivo y de traslado, además de sus contratos y evidencia. La consulta se ejecuta al iniciar la gestión y presenta los datos al corte publicado.

### Diseño

1. Usar la publicación histórica existente con 112.549 obligaciones puntuadas en enero de 2024 y su contexto de diciembre de 2023. Identificar el periodo y la versión en la respuesta. El arranque inicial usa v1, que ya está conciliada con el contexto. Una publicación de v2 debe quedar asociada a su propio lote y contexto.
2. Usar un solo adaptador MCP y un almacén de sesiones para la operación local. Gradio recibe modalidad e ID de cliente. El backend valida su presencia en el lote y conserva el ámbito del cliente y sus obligaciones. Quitar los perfiles fijos, las bases separadas por ejemplo y el sembrado sintético del arranque habitual.
3. En reactivo, responder con los hechos de la obligación elegida, su fuente y fecha de corte. En proactivo, comparar los scores por obligación. Si el corte habilita un sondeo y la elegibilidad sigue sin verificar, preguntar si el cliente quiere una revisión por un gestor sin atribuirle una opción vigente. El agente conserva los estados de traslado y rechazo acordados.
4. Conservar las bases y los artefactos históricos fuera de Git. Mantener los casos sintéticos en el entorno de pruebas para verificar elegibilidad, opciones vigentes y transferencias. La revisión manual consulta el histórico local. La primera revisión histórica usó un clasificador local. El incremento siguiente conecta el nodo de orientación a OpenRouter. La evaluación sintética conserva su comando independiente.

### Ejecución y validación

- Arrancar `collections-mcp` con una base que tenga el lote y su contexto publicados. Arrancar una sola instancia del agente y abrir Gradio. El proceso habitual consulta MCP bajo demanda. La preparación y publicación se ejecutan por lote cuando cambia la fuente.
- Verificar por HTTP, MCP y Gradio un ID histórico con varias obligaciones, un ID ausente y un fallo de disponibilidad. Confirmar que el puntaje, el periodo, la versión y los datos fechados corresponden a la obligación seleccionada. Conservar evidencia agregada y evitar repetir identificadores en los informes.
- Comprobar que una preaprobación histórica y un score alto permiten evaluar un sondeo según la política, mientras que comunicar una oferta vigente exige una fuente de elegibilidad para la fecha de gestión. Ejecutar las regresiones sintéticas de transferencia y cierre en un entorno aislado.

### Pendientes

- Confirmar por separado el retiro físico de bases y artefactos sintéticos locales si hace falta recuperar espacio. El cambio de arranque deja de cargarlos en la operación habitual.

## Incremento posterior · Interpretación de turnos con OpenRouter

- Estado · Aprobado e implementado. [Evidencia y ejecución](tasks.md#validar-openrouter-en-gradio)
- R07–R12 y R14–R15 · LangGraph usa OpenRouter mediante LiteLLM en el nodo de orientación. El modelo propone una acción tipada y una posición opcional. LangGraph resuelve la obligación, valida la acción en el estado de la sesión y aplica la política con datos de MCP.
- El prompt recibe el mensaje con los datos detectados redactados, la modalidad, los estados recientes y las posiciones de la interfaz. Los hechos de MCP, los identificadores de las obligaciones y el texto histórico de respuestas quedan en local. La redacción por patrones puede omitir información personal redactada de formas imprevistas.
- El traslado requiere un sondeo abierto con autorización solicitada. Al recibir el comprobante, se cierra la sesión y se bloquean los turnos nuevos. Si el mensaje es ambiguo o el proveedor falla, el sondeo sigue abierto para aclarar o reintentar.
- Validar con inferencia real la frase del incidente, otra aceptación, una negativa, una respuesta ambigua y un intento de manipulación. Verificar el cierre en Gradio, el número de comprobantes y el estado de los turnos. Cubrir fallos del proveedor y redacción con pruebas de control.
