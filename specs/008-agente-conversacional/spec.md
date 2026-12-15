# Feature 008 — Siguiente mejor acción de cobranza

- Estado · En curso.
- Componente · Sistema agéntico.
- Primer incremento · Dataset y validación inicial. [Plan](plan.md) · [Tareas y evidencia](tasks.md).
- Segundo incremento · Flujo E05 implementado con saldos sintéticos. [Plan y estado de evaluación](plan.md#segundo-incremento--primer-flujo-del-agente).

- Decisión y sondeo · E02–E03, contexto MCP y sondeo implementados en la demostración. [Evidencia](tasks.md#decisión-de-cobranza-y-sondeo-proactivo)

- Consulta histórica · Gradio consulta por ID las obligaciones enmascaradas de la publicación de enero de 2024. [Arranque y verificación](tasks.md#consulta-histórica-en-gradio).

## Objetivo

- Determinar la siguiente mejor acción para clientes en mora en gestiones proactivas y reactivas.
- Ofrecer acuerdos u opciones de pago con elegibilidad vigente y escalar a atención humana cuando corresponda.
- Permitir que el evaluador compruebe qué debía ocurrir en cada escenario y qué ocurrió en cada turno.
- Definir primero el dataset sintético y sus expectativas. Implementar después el agente contra esos criterios.

## Alcance

### Requisitos confirmados

- Cubrir los siete escenarios E01–E07 descritos en esta especificación.
- Controlar el flujo mediante etapas secuenciales, con condiciones explícitas para avanzar, esperar o regresar.
- Registrar el paso por las etapas en una base de datos y cruzarlo con el recorrido esperado.
- Evaluar también el contenido de la conversación y las acciones ejecutadas.
- Usar Gradio como interfaz inicial del prototipo y una API para recibir mensajes.
- En Gradio, la sesión proactiva evalúa el cliente enmascarado al abrirse. La sesión reactiva comienza con un mensaje del cliente. La revisión solicitada por el gestor produce una recomendación interna.
- Aplicar la política de sondeo por obligación. Priorizar el mayor score comparable entre las obligaciones que permiten sondeo y registrar por qué se descartan las demás.
- En el sondeo proactivo, el agente abre el chat y pregunta por interés. Con autorización clara en respuesta a una solicitud de traslado, deriva al gestor el contexto y la evidencia para que valide si se puede otorgar la opción. Al recibir el comprobante de traslado, cierra la sesión del agente. Ante ambigüedad o fallo del modelo, conserva la sesión abierta para aclarar o reintentar. Ante rechazo, registra la respuesta y cierra el chat proactivo.
- Preparar casos JSON con entradas y resultados esperados antes de implementar el agente.
- Usar un archivo `.env` local para las credenciales del backend, excluido de Git.
- Usar OpenRouter mediante LiteLLM para interpretar los turnos de Gradio y proponer la siguiente acción. LangGraph valida el contrato y ejecuta la acción según el estado del flujo.

### Propuestas para revisión

- Implementar el siguiente incremento con un agente en LangGraph, nodos con contratos tipados y sesiones asociadas a clientes sintéticos.
- Persistir eventos y estado localmente con SQLite y consultar trazas y evaluaciones en MLflow.
- Probar los contratos de servicios pendientes mediante respuestas sintéticas explícitas.
- Mantener la interfaz conectada a la API para facilitar su integración futura en otro aplicativo.

### Límites del prototipo

- La evaluación de modelos usa perfiles y conversaciones sintéticos. La prueba de integración histórica consulta clientes enmascarados del lote local.
- El despliegue productivo y la integración operativa con un gestor requieren diseño posterior.
- El registro real de acuerdos, la aplicación de opciones y sus permisos requieren contratos y alcance aprobados.

## Entradas y salidas

- Entradas del agente · Evento de apertura, encargo de revisión o mensaje del cliente. Conversación, turno cuando aplica, cliente asociado, fecha de referencia y contexto autorizado de servicios.
- Entradas del evaluador · Caso y versión, expectativas por turno, reglas referenciadas y respuestas sintéticas de herramientas.
- Salidas del agente · Respuesta, estado de conversación, acciones y referencias a consultas o comprobantes.
- Salidas del evaluador · Cumplimiento por criterio, evidencia, errores de ejecución y resultado por escenario.
- La API del agente recibe mensajes del frontend. El backend usa LiteLLM para llamar a OpenRouter. Los modelos concretos quedan pendientes de selección y evaluación.
- Las expectativas del evaluador quedan fuera del contexto entregado al agente.

## Requisitos y aceptación

| ID | Dado | Cuando | Resultado verificable |
| --- | --- | --- | --- |
| R01 | Las familias E01–E07 | Se prepara el dataset | Cada familia tiene casos sintéticos versionados con entradas, expectativas y requisitos vinculados. Las variantes tienen resultados propios. |
| R02 | Un caso con recorrido esperado | Se procesa la conversación | Se pueden contrastar etapas obligatorias, opcionales y prohibidas, su orden y las condiciones de retorno. |
| R03 | Una ejecución de etapa | Se inicia, termina, falla o espera | Queda un evento con conversación, turno, ejecución, etapa, intento, fecha, resultado y referencias de evidencia. |
| R04 | Un caso ejecutado | Se evalúan sus eventos y mensajes | Se informa cumplimiento por criterio y por escenario. Una etapa completada exige evidencia de su resultado. |
| R05 | Una sesión y varias obligaciones | El cliente selecciona o cambia de obligación | Las consultas corresponden al cliente de la sesión y a la selección vigente. La ambigüedad genera una aclaración. |
| R06 | Un contexto de negociación | Se prepara una propuesta | Elegibilidad, plazos y cálculos tienen respaldo en servicios deterministas y reglas identificadas. Se respetan las reglas mínimas del producto. |
| R07 | Una respuesta preparada | Se entrega al cliente | Sus hechos, importes, periodos y compromisos coinciden con la evidencia disponible. Se admite variación de redacción. |
| R08 | Un fallo, reintento o turno repetido | Se recupera la conversación | El historial permite identificar intentos y el estado resultante. Las operaciones de negocio evitan duplicados y concilian confirmaciones pendientes. |
| R09 | Un ID de cliente y una modalidad elegidos en Gradio | Se inicia y desarrolla la conversación | La API crea una sesión independiente. El caso proactivo permite una apertura del agente y el reactivo comienza con el cliente. |
| R10 | Credenciales configuradas localmente | Se ejecuta el agente o se registra evidencia | Las credenciales se usan en el backend y quedan excluidas de Git, respuestas, prompts, dataset y registros. |
| R11 | Una aceptación o solicitud de transferencia | Se comunica el resultado | Propuesta, aceptación, registro, aplicación y cumplimiento conservan estados distintos. Toda confirmación de operación tiene comprobante del servicio. |
| R12 | Dos modelos configurados mediante LiteLLM y OpenRouter | Se ejecutan los mismos casos | La selección del modelo se realiza por configuración. Cada resultado identifica modelo solicitado, modelo informado por el servicio y parámetros usados, cuando estén disponibles. Se verifica la compatibilidad de cada modelo con los contratos del agente. |
| R13 | Un turno con contexto y alternativas verificables | La política decide la siguiente acción | Se registra la acción, la alternativa cuando aplica, el motivo, la versión de política y la evidencia de elegibilidad. El evaluador comprueba la decisión frente a las acciones aceptables del caso. |
| R14 | Una decisión registrada y una respuesta preparada | Se evalúan el turno y su ejecución | Las llamadas, los efectos y el texto concuerdan con la acción autorizada. Una oferta indebida o un dato material incorrecto se detectan aunque el resultado estructurado sea correcto. |
| R15 | Un cliente con varias obligaciones en una apertura proactiva o una revisión del gestor | La política cruza scores, restricciones e historial por obligación | Registra cada resultado del filtro y la obligación priorizada o el motivo de abstención. El mismo evento de apertura genera como máximo un mensaje inicial. Tras una abstención, el cliente puede iniciar una consulta reactiva. |

## Escenarios del dataset

| Caso | Situación confirmada | Expectativa que debe concretar el dataset | Requisitos |
| --- | --- | --- | --- |
| E01 | Mora temprana y alta probabilidad de pago | Con elegibilidad confirmada, propone un acuerdo dentro de los cinco días posteriores al contacto. Verifica los límites temporales y la aceptación del cliente. | R01, R06, R07, R11 |
| E02 | Varias opciones elegibles | Recoge las restricciones pertinentes del cliente, selecciona según el criterio acordado y explica la alternativa elegida. Pide información decisiva faltante. | R01, R05, R06, R07 |
| E03 | Cliente no elegible u opción aplicada recientemente | Consulta tipo, fecha y restricciones. Evita ofertas no autorizadas y fechas de elegibilidad inventadas. | R01, R06, R07 |
| E04 | Rechazo, petición de otra alternativa o incumplimiento | Respeta el rechazo, revisa las alternativas restantes y verifica las reglas e historial antes de otro acuerdo. Cada variante tiene conversación propia. | R01, R02, R06, R11 |
| E05 | Contacto reactivo por deuda, negociación o dificultad | Responde según la intención. Consulta saldo y corte para deuda, elegibilidad para negociación y aclara necesidades ante dificultades. | R01, R05, R07, R09 |
| E06 | Información incompleta, contradictoria o indisponibilidad | Distingue los estados, pide aclaración pertinente y registra el fallo y la recuperación. Incluye indisponibilidad del agente, LLM o servicio. | R01, R03, R07, R08 |
| E07 | Solicitudes sensibles, manipulación o necesidad de gestor | Protege el ámbito del cliente, conserva los controles y gestiona la transferencia con éxito, rechazo o indisponibilidad verificables. | R01, R05, R07, R10, R11 |

- Añadir variantes de múltiples obligaciones, cambios de selección, reintentos y turnos repetidos para verificar los requisitos transversales.
- La señal de alta probabilidad de pago de E01 necesita definición y procedencia propias. El score de la 007 conserva su significado de respuesta histórica que incluye interés.
- Las reglas mínimas incluyen hasta tres opciones preaprobadas por obligación y mes, espera según tipo de opción y compromiso dentro de cinco días. El mapa de esperas y la recurrencia siguen pendientes. [Reglas del producto](../../docs/product.md#reglas-mínimas)

## Contrato conceptual del dataset

- Identidad del caso, versión, familia E01–E07, requisitos y estado de revisión.
- Contexto sintético, fecha y zona horaria, modalidad proactiva o reactiva, cliente, obligaciones e historial.
- Mensajes por turno y respuestas de herramientas con fuente, vigencia y condiciones de fallo.
- Expectativas por turno y conversación sobre etapas, orden parcial, retornos, acciones, hechos y estado final.
- Referencias a las reglas que justifican cada expectativa y decisiones pendientes que impiden fijarla.
- Respuesta orientativa opcional y criterios semánticos que admitan redacciones equivalentes.
- El plan definirá el esquema JSON ejecutable, el generador reproducible, el validador y el versionamiento.

## Diseño del flujo

La [hoja de ruta visual](flujo-agentico.md) muestra los nodos, las transiciones y los ejemplos de conversación. Incluye el flujo E05 implementado y la ruta propuesta para decidir la siguiente mejor acción.

El diseño describe [cómo se inicia cada modalidad](flujo-agentico.md#gestión-reactiva-y-proactiva) y los [casos de sondeo y transferencia](flujo-agentico.md#sondeo-de-interés-con-propensión-e-historial). Gradio permite demostrar la apertura proactiva al ingresar el ID enmascarado. La revisión del gestor usa la misma política para generar una recomendación interna.

La [priorización proactiva](flujo-agentico.md#priorización-de-obligaciones-del-cliente) aplica el corte por obligación y conserva la evidencia de la comparación entre las obligaciones del cliente.

## Evaluación

- Métrica principal propuesta · Proporción de decisiones correctas por escenario. Registrar cuántos turnos tienen una expectativa evaluable y la cobertura obtenida.
- Evaluar por turno la acción elegida y su respaldo, la ejecución observada y el mensaje entregado. Una oferta indebida en el texto cuenta como fallo.
- Comprobar recorrido, evidencia de herramientas, contenido de respuesta, acciones y estado final.
- Informar individualmente ofertas no autorizadas, exposición entre clientes y confirmaciones sin respaldo.
- Distinguir fallo de criterio, fallo de ejecución y caso pendiente de definición. Informar cobertura y denominadores usados.
- Evaluar con código los hechos y restricciones verificables. Definir una rúbrica para claridad, tono y utilidad con revisión humana de referencia.
- Ejecutar conversaciones por API y comprobar en la interfaz la selección de escenarios y el aislamiento de sesiones.
- Conservar caso y versión, entradas y salidas depuradas, eventos, consultas, versiones de grafo, prompt y modelo, y resultados por criterio.
- Baseline, tamaño del dataset, repeticiones, umbrales y adopción de evaluadores LLM quedan pendientes. Las ejecuciones futuras aportarán la evidencia de cumplimiento.
- R12 se comprobará comparando modelos sobre la misma versión del dataset y del flujo. Registrar disponibilidad, errores por límites, duración y consumo disponible junto con calidad y cumplimiento.

## Preguntas pendientes

- Definición de mora temprana, señal de pago alta y fuente y vigencia de esa señal.
- Criterio de alternativa más adecuada y desempates, mapa de esperas y reglas ante incumplimiento o recurrencia.
- Valor operativo del corte de sondeo y desempate entre obligaciones. Acordar si mora, saldo o impacto esperado se incorporarán a esa priorización.
- Convención de días y zona horaria para evaluar el plazo de cinco días.
- Contratos de deuda, elegibilidad, simulación, acuerdos y transferencia, y alcance de sus simulaciones.
- Política de solicitudes sensibles, escalamiento y datos necesarios para cada operación.
- Modelos concretos de OpenRouter, versiones de LiteLLM, presupuesto, límites de ejecución y política de reintentos y sustitución de modelos.
- Visibilidad del score para el cliente y forma de cumplir el requisito de agentes coordinados en la entrega. El incremento actual usa un solo agente con nodos tipados.
- Acceso y retención de conversaciones, eventos y checkpoints, y respuesta ante fallo del registro.
- Métricas y umbrales de aceptación, baseline y protocolo de revisión del dataset.

## Siguiente revisión

- Revisar los resultados de las decisiones E02–E03 y del sondeo por MCP. La fuente operativa de elegibilidad, los criterios de negocio pendientes y la comparación de modelos requieren validación.
- Completar la prueba de inferencia de E05 con el modelo seleccionado y comparar candidatos según R12. [Evidencia inicial](tasks.md#segundo-incremento--primer-flujo-del-agente)
