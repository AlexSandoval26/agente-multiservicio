# Plan — Feature 009

- Estado · Propuesto. Pendiente de aprobación para implementar.
- Alcance de las pruebas · Clientes preseleccionados del lote histórico enmascarado de enero de 2024, con conversaciones y efectos de negocio simulados.
- Documentos vinculados · La [especificación](spec.md) y las [tareas](tasks.md) todavía describen el catálogo sintético inicial. Su alineación con este plan queda pendiente.

## Diseño propuesto

1. **Preseleccionar clientes y fijar la publicación.** Reusar la publicación enmascarada de enero de 2024. Seleccionar clientes con criterios reproducibles según las obligaciones y los hechos disponibles para cada escenario. Guardar en un manifiesto local fuera de Git el vínculo entre caso, cliente y obligaciones, junto con la versión de la publicación y la fecha de referencia. Validar las referencias y la pertenencia de cada obligación antes de ejecutar. Usar la misma selección para todos los modelos.
2. **Versionar los recorridos esperados.** Usar E01–E07 y las variantes de v2 como referencia de cobertura. Definir en cada caso la modalidad, los mensajes de prueba, las etapas en orden, las consultas, la decisión, los efectos y el estado final esperados. Registrar por turno los hechos que la respuesta debe comunicar y las afirmaciones que debe evitar. Usar un alias por caso en el catálogo. Si una variante requiere un dato o una regla que la publicación no acredita, indicar si se prueba mediante una simulación explícita o si queda pendiente.
3. **Ejecutar con el flujo normal del agente.** Reusar LangGraph, SQLite y el comparador de eventos. Consultar las obligaciones, el score y los hechos históricos mediante el MCP existente. Controlar en el entorno de pruebas las respuestas de herramientas que representan una caída, una decisión de elegibilidad vigente, un acuerdo o un traslado. Usar comprobantes de prueba para los efectos simulados. Una preaprobación histórica conserva su fecha y la elegibilidad vigente queda sin verificar salvo que el escenario incluya una respuesta explícita de prueba. Ejecutar aperturas proactivas y turnos reactivos desde las entradas habituales de la aplicación.
4. **Incorporar la redacción al flujo.** Después de resolver la acción y sus efectos, seleccionar una plantilla versionada por acción o estado. Su contrato define el propósito del mensaje, los hechos obligatorios, los campos permitidos y las afirmaciones prohibidas. Enviar a OpenRouter la plantilla, el mensaje de prueba y el contexto mínimo con marcadores autorizados. Resolver los marcadores de importes, fechas, opciones y referencias dentro del agente. Comprobar el texto resultante y conservar una respuesta determinista de respaldo ante fallos.
5. **Evaluar la respuesta de forma independiente.** Resolver los hechos esperados desde la publicación fijada y las respuestas de herramientas previstas en el guion, antes de ejecutar el agente. Contrastar el mensaje entregado con esos hechos y con los criterios del caso. Admitir variantes de redacción que preserven el contenido. Por ejemplo, al cambiar de obligación, comprobar que el mensaje use el saldo y el corte de la nueva selección.
6. **Persistir informes por ejecución.** Registrar la versión o huella de la publicación, el catálogo, el flujo, la política y las plantillas. Guardar por turno la decisión, la fuente de los hechos, los eventos, el origen del mensaje, el motivo de respaldo y el veredicto por criterio. Conservar localmente la evidencia detallada de la respuesta generada y la entregada. Usar alias y referencias de evidencia en los informes compartidos. Registrar por llamada el modelo solicitado e informado, los parámetros, la duración y el consumo disponible.
7. **Consolidar y comparar.** Extender `evaluate_agent.py` para ejecutar uno o varios casos por modelo y conservar la entrada de caso único. Reportar éxitos sobre el total de casos definidos y generar una matriz Markdown por caso y modelo con el criterio fallido y su evidencia. Ejecutar la comparación con la misma selección de clientes, publicación, guiones y plantillas. Conservar los resultados parciales si falla una llamada.

## Tecnologías y dependencias

- Reusar Python, uv, LangGraph, Pydantic, SQLite, FastAPI y LiteLLM/OpenRouter del servicio `conversational-agent`.
- Mantener el comando en `src/`, el flujo en `src/conversation/`, los adaptadores en `src/adapters/`, la integración LLM en `src/models/` y la evaluación en `src/evaluation/`, con pruebas en sus carpetas correspondientes.
- Mantener la configuración del servicio y sus archivos de bloqueo en la raíz. El plan aprovecha las dependencias existentes.

## Ejecución local

- Reusar el entorno bloqueado con `uv sync --locked --project services/conversational-agent`.
- Ejecutar desde la raíz con `uv run --locked --project services/conversational-agent python services/conversational-agent/src/evaluate_agent.py`. El modo local con `--simulated` sirve de control. La comparación real usa la configuración por modelo y requiere `OPENROUTER_API_KEY` en el backend.
- Propuesta de salida · `reports/009-cierre-evaluacion-agente/<id-ejecucion>/`. Una ejecución usa una carpeta propia y cada conversación una sesión aislada.
- Arrancar MCP sobre una copia local de la publicación histórica y usar una base de sesiones independiente para el agente de pruebas. Entregar al evaluador la ruta del manifiesto de clientes por configuración local. Reusar el montaje de la [008](../008-agente-conversacional/tasks.md#verificar-la-consulta-histórica) y aplicar las simulaciones de herramientas según el caso.

## Validación

| Requisito | Comprobación reproducible | Evidencia prevista |
| --- | --- | --- |
| R01 | Verificar que cada alias resuelve un cliente del lote fijado y que las obligaciones corresponden a ese cliente. Conciliar la cobertura de E01–E07 y los criterios pendientes. | Inventario por caso, familia y estado de habilitación. |
| R02 | Ejecutar los guiones con clientes preseleccionados. Comprobar etapas, orden, fuentes y efectos. Probar indisponibilidad y comprobantes ausentes o repetidos mediante las simulaciones del caso. | Eventos y veredictos por turno y efecto. |
| R03–R04 | Verificar el contexto enviado al LLM y comparar el mensaje entregado con los hechos históricos y las respuestas previstas en el guion. Probar cambio de obligación, redacciones equivalentes, importes o fechas alterados y confirmaciones sin comprobante. | Plantilla, respuestas y veredictos por criterio en la evidencia local. |
| R05 | Interrumpir una ejecución y revisar las referencias del informe parcial. Verificar que los informes compartidos usen alias y que las solicitudes al modelo usen marcadores para los datos del cliente. | Manifiesto local e informe compartible con evidencia rastreable. |
| R06 | Ejecutar los mismos clientes y guiones con al menos dos modelos. Conciliar totales e identificar fallos previstos del guion, fallos inesperados del proveedor y casos pendientes. | Matriz comparativa y resumen reproducible por modelo y familia. |

## Documento técnico final de la prueba

- Explicar el proceso seguido para resolver la prueba completa. Vincular los principales hallazgos, decisiones, supuestos, riesgos y conclusiones con la evidencia del [proceso del proyecto](../../docs/process.md).
- **Solución analítica.** Documentar la población y la etiqueta, la preparación de datos y variables, la selección y validación temporal del modelo, y la generación de scores para enero. Identificar el alcance de las métricas verificadas y el estado de la calificación externa.
- **Arquitectura de despliegue propuesta.** Describir los componentes, el flujo de datos y scores, la publicación para consulta y la integración con el agente. Explicar las decisiones de operación, monitoreo y recuperación, e identificar qué existe en el entorno local y qué se propone para producción.
- **Solución multiagente.** Describir el prototipo ejecutado y la arquitectura multiagente propuesta, con los roles, la coordinación y los puntos de control previstos. Explicar cómo se integran LangGraph, MCP, el contexto de cobranza, las reglas de decisión, la redacción con plantillas y el escalamiento.
- **Evidencia del agente.** Incorporar los éxitos sobre el total de casos, la cobertura E01–E07 y las diferencias por modelo. Llevar la matriz completa y los ejemplos depurados a los anexos. Vincular los turnos con la publicación, el catálogo, el recorrido esperado, los eventos, la plantilla y la respuesta entregada. Conservar los artefactos bajo `reports/009-cierre-evaluacion-agente/` y usar alias de caso en el documento.
- **Conclusiones.** Sintetizar qué se verificó, qué limitaciones quedan y qué mejoras se requieren para llevar la solución a producción. Revisar las recomendaciones con el usuario antes de cerrar el documento.
- **Opcional.** Proponer datos o atributos adicionales cuando su aporte esperado sea significativo y se pueda explicar la viabilidad y el costo de obtenerlos.
- **Extensión.** Máximo 15 páginas de texto, excluidos anexos, imágenes y tablas. Conciliar las cifras con los resultados guardados y verificar la paginación al exportar.

## Operación

- Una respuesta inválida o un error de inferencia deja registro del intento y del mensaje de respaldo, cuando aplique. Una confirmación usa el comprobante de la operación ya registrada. Una repetición de turno recupera el resultado correspondiente.
- Mantener la correspondencia entre alias y clientes, los valores concretos y las expectativas del evaluador en el entorno local. Las llamadas a OpenRouter usan el contexto de prueba con marcadores. Los acuerdos y traslados se registran únicamente en el entorno de evaluación.
- Al cerrar el incremento, reflejar alcance, diseño, comandos y evidencia en la documentación vigente.

## Decisiones pendientes

- Acordar las reglas de negocio que bloquean criterios del catálogo. Registrar por caso las decisiones que sigan abiertas.
- Revisar la cobertura de la selección antes de fijar el catálogo. Identificar los casos que requieren una respuesta de herramienta simulada y los hechos que se comprobarán directamente en la publicación.
- Acordar modelos, presupuesto, repeticiones y tratamiento de reintentos para fijar las condiciones de la comparación.
