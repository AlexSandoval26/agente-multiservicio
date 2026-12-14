# Plan de la feature 008 · Dataset y validación inicial

- Estado · Borrador para aprobación.
- Alcance · Primer incremento de la [especificación 008](spec.md).

## Diseño propuesto

1. Definir el esquema JSON de cada caso con identificador, versión, familia E01–E07, requisitos, contexto sintético y turnos. Las entradas incluyen mensajes y respuestas simuladas de los servicios.
2. Definir expectativas por turno y conversación. Incluir etapas obligatorias, opcionales y prohibidas, orden parcial, retornos, acciones, hechos que comunicar y estado final. Reservar las expectativas para el evaluador.
3. Preparar casos versionados para las siete familias. Incluir variantes de rechazo, cambio de obligación, datos contradictorios, indisponibilidad y transferencia. En E01, usar una señal sintética de pago independiente del score de propensión. Identificar los criterios pendientes de definición de negocio.
4. Implementar un validador de casos y comprobar la comparación con eventos de control. Usar esos eventos para representar recorridos correctos y desviaciones conocidas antes de conectar el agente.

El código de evaluación se ubicará en `services/conversational-agent/src/` y sus verificaciones en `services/conversational-agent/tests/`. El comando de entrada quedará en la raíz de `src/`. El grafo, la API, Gradio y el registro de eventos en ejecución se abordarán en el incremento del agente.

## Tecnologías y dependencias

- Python 3.12 y uv. Usar JSON para los casos y fijar las dependencias que requiera el validador.
- La validación inicial usa datos y eventos sintéticos locales. Se puede ejecutar sin credenciales ni conexiones a OpenRouter o MCP.

## Ejecución local

- Ejecutar el validador desde la raíz del repositorio sobre la versión del dataset elegida. Documentar el comando exacto junto con su implementación.
- Obtener un resultado por caso y criterio, con referencias a los requisitos y un estado que permita identificar fallos de validación.

## Validación

| Requisito | Comprobación del incremento | Evidencia prevista |
| --- | --- | --- |
| R01 | Validar el esquema, la unicidad de los casos, la cobertura de E01–E07 y las referencias a turnos y requisitos. | Resultado por caso y resumen de cobertura. |
| R02 | Comparar secuencias sintéticas con las expectativas. Comprobar un recorrido válido, una etapa obligatoria ausente, un orden incorrecto y una etapa prohibida. | Resultado por criterio con la etapa o transición observada. |
| R03–R04 | Comprobar el contrato de eventos con datos de control. Detectar una acción prohibida y una etapa completada sin evidencia. | Informe de comparación que identifique el turno, el criterio y el evento relevante. |

Los eventos de control verifican el evaluador. El cumplimiento del agente se medirá después con conversaciones ejecutadas y evidencia de sus herramientas.

## Operación

- Conservar la versión del dataset, el comando reproducible y los resultados por caso y requisito.
- Registrar los criterios pendientes y su efecto sobre la cobertura. Corregir casos inválidos en la fuente y volver a ejecutar la validación.

## Decisiones pendientes

- Concretar la definición de mora temprana y señal de pago, la convención del plazo de cinco días y los criterios de selección de alternativas antes de fijar las expectativas dependientes.
- Confirmar las reglas de recurrencia y las condiciones de transferencia que requieran un resultado específico.
- Derivar las tareas de este borrador tras su revisión. La aprobación explícita del plan precede a la generación de datos y a la implementación. [AGENTS.md](../../AGENTS.md)
