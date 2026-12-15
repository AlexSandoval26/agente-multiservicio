# Plan — Feature 012 · Informe técnico de propensión y cobranza

- Primer incremento · Aprobado y verificado técnicamente. La primera lectura independiente motivó la revisión.
- Segundo incremento · Plan de reescritura aprobado.
- Documentos · [Especificación](spec.md) y [tareas y evidencia](tasks.md).

## Diseño propuesto

Abrir con el problema de validar opciones de pago y una descripción breve del trabajo por incrementos. Explicar el método antes del primer caso. Para cada proceso, relacionar la pregunta de negocio con las alternativas, la decisión, la implementación, los resultados y sus límites.

| Capítulo | Contenido visual | Páginas de texto estimadas |
| --- | --- | ---: |
| 1. Introducción | Objetivo de negocio, método de trabajo y alcance de la demostración. | 1 |
| 2. Metodología de desarrollo | Ciclo SDD compacto y ejemplo de integración con revisión humana. | 1 |
| 3. Diseño general | Vista funcional de los tres servicios y responsabilidades. | 1 |
| 4. Modelo de propensión | Vista analítica, preparación, entrenamiento, selección y publicación. | 2 |
| 5. Arquitectura tecnológica | Vista conversacional, vista de datos y despliegue local. | 2 |
| 6. Agente de cobranza | Grafo de decisiones y dos secuencias de validación de opciones de pago. | 3 |
| 7. Evaluación y monitoreo | Vista de observabilidad, investigación de un turno y resultados por escenario. | 2 |
| 8. Evolución futura | Decisiones de negocio, arquitectura propuesta y ocho fichas de mejora. | 2 |
| 9. Conclusiones | Logros demostrados, aprendizajes y pendientes. | 1 |

- Usar fondo blanco, texto negro y acentos amarillos inspirados en la demo. Identificar los componentes con nombres y colores consistentes.
- Rotular los hechos históricos, los efectos simulados y las propuestas. Acompañar cada figura con su interpretación y referencia.
- Reservar el anexo para enlazar los incrementos con su evidencia. El límite de 15 páginas de texto excluye imágenes, tablas y anexos. Verificar la paginación en la posterior exportación a PDF.

### Cinco vistas de la arquitectura implementada

| Vista | Contenido que debe poder seguir el lector |
| --- | --- |
| Funcional | Quién calcula la propensión, quién consulta los hechos y quién autoriza la acción. |
| Analítica | Fuentes, preparación, entrenamiento, MLflow y publicación del lote. |
| Conversacional | Gradio, FastAPI, LangGraph, herramientas MCP y límite externo de OpenRouter. |
| Datos | Lecturas y escrituras en las bases de cobranza y sesiones. Identificar el lote compartido entre cálculo y consulta. |
| Observabilidad | Referencias que enlazan decisiones, eventos, consultas y comprobantes. Señalar dónde interviene el seguimiento de experimentos. |

## Tecnologías y dependencias

- Markdown para `docs/informe-tecnico.md` y Mermaid para los diagramas versionables.
- Python con uv para conciliar resultados, generar gráficos y verificar el informe. Reutilizar los entornos bloqueados y las verificaciones existentes cuando sean compatibles.
- Git para versionar el documento, sus figuras y el código de reproducción. Mantener los datos personales y las credenciales fuera del repositorio.

## Ejecución local

1. Tras aprobar el plan, añadir las tareas del segundo incremento a [tareas](tasks.md) y conservar la evidencia de T01–T08. Revisar las ejecuciones originales en `reports/`.
2. Reorganizar el Markdown. Definir al primer uso obligación, propensión, elegibilidad, modelo de lenguaje y protocolo MCP. Trasladar los identificadores de experimentos a las referencias cuando dificulten la lectura.
3. Explicar el ajuste de LightGBM con las dos configuraciones de EXP-125. Contrastar parámetros y brechas con la ronda de confirmación. Mostrar qué se conocía al elegir el modelo y qué se midió después.
4. Redibujar las cinco vistas y las dos secuencias. Usar «¿Qué opciones tengo?» y «Quiero la cuota más baja» para el flujo reactivo. Apoyar el proactivo en la sesión histórica y rotular aparte el control sintético con opción vigente.
5. Actualizar [el verificador](verificar.py) para los nueve capítulos y comprobar las figuras por su función. Regenerar gráficos con etiquetas claras de fallo técnico, fallo de conducta y ruta gratuita. Ejecutar las pruebas de conversación y evaluación y [renderizar el documento](render.cjs).
6. Solicitar una lectura independiente con un agente nuevo sin historial, limitado al Markdown y sus figuras. Pedir primero que describa lo que entendió sin anticiparle las observaciones previas. Registrar hallazgos, correcciones y verificaciones repetidas. Conservar la revisión humana de negocio como pendiente hasta recibirla.

## Validación

| Requisito | Comprobación prevista |
| --- | --- |
| R01 | Comprobar que la apertura explica el objetivo y el método. Contrastar los ejemplos con su periodo, origen y efecto registrado. |
| R02 | Rastrear la integración con MCP en la [008](../008-agente-conversacional/spec.md). Documentar las revisiones y aprobaciones acreditadas y señalar las lagunas. |
| R03 | Conciliar etiqueta, horizonte, variables, métricas y versión publicada con la [selección](../005-optimizacion-seleccion-modelo/tasks.md) y los [contrastes posteriores](../006-mejora-predictiva/tasks.md). Distinguir selección, evaluación independiente y análisis retrospectivo. |
| R04 | Contrastar cada conexión con el código, los esquemas SQLite y [Compose](../../compose.yaml). Verificar dirección, datos, interfaz y momento del intercambio. |
| R05 | Contrastar propuesta y restricciones con E02 y E03 del [catálogo](../../services/conversational-agent/src/evaluation/historical.py). Conciliar las candidatas de la apertura histórica con su score y motivo. Verificar rechazo, autorización y comprobante en los recorridos correspondientes. |
| R06 | Reconstruir un turno mediante los registros disponibles. Identificar qué se puede consultar en MCP, sesiones y MLflow y qué enlaces faltan. |
| R07 | Conciliar el [catálogo v2](../../services/conversational-agent/cases/v2.json) y la [evaluación 009](../009-cierre-evaluacion-agente/tasks.md). Contar cada caso una vez por modelo tras los reintentos. Documentar fallos, pendientes y ofertas indebidas detectadas. |
| R08 | Comprobar que las ocho fichas explican problema, cambio, dependencias, decisiones abiertas y forma de validación. |
| R09 | Verificar cifras, enlaces, anclas, rótulos y diagramas a tamaño de lectura. Contrastar el dictamen independiente con el propósito, la función del score y los límites de la demo. Registrar por separado la revisión de los lectores técnicos y de negocio. |

## Operación

- Regenerar las figuras desde las fuentes identificadas. Ante una discrepancia, registrar la causa y dejar pendiente la conclusión afectada hasta conciliarla.
- Conservar la última versión verificada y actualizar [el registro del proceso](../../docs/process.md) al cerrar el incremento.

## Decisiones pendientes

- Acordar con negocio los criterios de claridad, tono y utilidad de las respuestas.
- Priorizar las mejoras y definir las tecnologías de la arquitectura futura. Presentar Datadog como candidata para la evaluación de monitoreo.
