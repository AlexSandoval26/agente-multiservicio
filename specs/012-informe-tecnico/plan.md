# Plan — Feature 012 · Informe técnico de propensión y cobranza

- Estado · Borrador para revisión. Ejecución pendiente de aprobación.
- Documentos · [Especificación](spec.md) y [tareas y evidencia](tasks.md).

## Diseño propuesto

Seguir una obligación desde el cálculo de su propensión hasta la respuesta del agente y el registro del turno. Abrir cada proceso con la pregunta de negocio. Explicar las alternativas evaluadas, la decisión, su implementación, los resultados y las limitaciones.

| Capítulo | Contenido visual | Páginas de texto estimadas |
| --- | --- | ---: |
| 1. Contexto y objetivos | Recorrido de la obligación y alcance de la demo. | 1 |
| 2. Desarrollo agéntico | Ciclo SDD incremental, revisiones humanas y evolución de las features. | 2 |
| 3. Modelo de propensión | Preparación de datos, cortes temporales, experimentos y selección del modelo. | 2 |
| 4. Arquitectura e integración | Procesamiento por lotes, servicios, bases de datos y despliegue local. | 2 |
| 5. Agente de cobranza | Grafo de LangGraph, secuencias reactiva y proactiva y decisiones de negocio. | 4 |
| 6. Monitoreo y evaluación | Reconstrucción de un turno, seguimiento en MLflow y resultados por modelo y escenario. | 2 |
| 7. Evolución propuesta | Arquitectura en nube, despliegue, observabilidad y ocho fichas de mejora. | 2 |

- Usar fondo blanco, texto negro y acentos amarillos inspirados en la demo. Identificar los componentes con nombres y colores consistentes.
- Rotular los hechos históricos, los efectos simulados y las propuestas. Acompañar cada figura con su interpretación y referencia.
- Reservar el anexo para enlazar los incrementos con su evidencia. El límite de 15 páginas de texto excluye imágenes, tablas y anexos. Verificar la paginación en la posterior exportación a PDF.

## Tecnologías y dependencias

- Markdown para `docs/informe-tecnico.md` y Mermaid para los diagramas versionables.
- Python con uv para conciliar resultados, generar gráficos y verificar el informe. Reutilizar los entornos bloqueados y las verificaciones existentes cuando sean compatibles.
- Git para versionar el documento, sus figuras y el código de reproducción. Mantener los datos personales y las credenciales fuera del repositorio.

## Ejecución local

1. Desde la raíz del repositorio en Linux, localizar los informes de `reports/` mediante las referencias de cada incremento. Registrar versiones, rutas y comandos de origen.
2. Seleccionar un ejemplo enmascarado o sintético con evidencia de su recorrido. Identificar los tramos que solo se puedan ilustrar con casos independientes.
3. Desarrollar los capítulos según T01–T08. Leer los resultados locales, conciliar las cifras y generar las figuras a partir de los datos verificados.
4. Renderizar el Markdown y los diagramas. Conservar en [tareas](tasks.md) los comandos exactos, sus resultados y las referencias necesarias para repetir la verificación.

## Validación

| Requisito | Comprobación prevista |
| --- | --- |
| R01 | Contrastar el ejemplo con su periodo, origen y efecto registrado. |
| R02 | Rastrear la integración con MCP en la [008](../008-agente-conversacional/spec.md). Documentar las revisiones y aprobaciones acreditadas y señalar las lagunas. |
| R03 | Conciliar etiqueta, horizonte, variables, métricas y versión publicada con la [selección](../005-optimizacion-seleccion-modelo/tasks.md) y los [contrastes posteriores](../006-mejora-predictiva/tasks.md). Distinguir selección, evaluación independiente y análisis retrospectivo. |
| R04 | Contrastar cada conexión con el código, los esquemas SQLite y [Compose](../../compose.yaml). Verificar dirección, datos, interfaz y momento del intercambio. |
| R05 | Comparar ambas secuencias con eventos de prueba. Verificar selección, elegibilidad, rechazo, autorización y comprobante del traslado simulado. |
| R06 | Reconstruir un turno mediante los registros disponibles. Identificar qué se puede consultar en MCP, sesiones y MLflow y qué enlaces faltan. |
| R07 | Conciliar el [catálogo v2](../../services/conversational-agent/cases/v2.json) y la [evaluación 009](../009-cierre-evaluacion-agente/tasks.md). Contar cada caso una vez por modelo tras los reintentos. Documentar fallos, pendientes y ofertas indebidas detectadas. |
| R08 | Comprobar que las ocho fichas explican problema, cambio, dependencias, decisiones abiertas y forma de validación. |
| R09 | Verificar cifras, referencias, anclas, figuras y legibilidad. Revisar con ambos públicos si pueden explicar la decisión y localizar la evidencia. |

## Operación

- Regenerar las figuras desde las fuentes identificadas. Ante una discrepancia, registrar la causa y dejar pendiente la conclusión afectada hasta conciliarla.
- Conservar la última versión verificada y actualizar [el registro del proceso](../../docs/process.md) al cerrar el incremento.

## Decisiones pendientes

- Acordar con negocio los criterios de claridad, tono y utilidad de las respuestas.
- Priorizar las mejoras y definir las tecnologías de la arquitectura futura. Presentar Datadog como candidata para la evaluación de monitoreo.
