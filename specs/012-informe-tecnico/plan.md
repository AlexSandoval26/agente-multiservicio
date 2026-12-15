# Plan — Feature 012 · Informe técnico de propensión y cobranza

- Primer incremento · Aprobado y verificado técnicamente. La primera lectura independiente motivó la revisión.
- Segundo incremento · Reescritura verificada y segunda lectura independiente registrada.
- Tercer incremento · Plan de ampliación analítica aprobado. Usar viñetas breves para explicar cómo y por qué se tomó cada decisión.
- Documentos · [Especificación](spec.md) y [tareas y evidencia](tasks.md).

## Diseño propuesto

Abrir con el objetivo de apoyar la cobranza mediante predicción y conversación. Presentar el entrenamiento del modelo de propensión, la validación de opciones por el agente y el método de trabajo incremental. Un diagrama introductorio mostrará cómo el servicio de consultas entrega al agente las puntuaciones del lote y la evidencia de elegibilidad por vías diferenciadas.

| Capítulo | Contenido visual | Páginas de texto estimadas |
| --- | --- | ---: |
| 1. Introducción | Dos soluciones, integración y alcance de la demostración. | 0,5 |
| 2. Metodología de desarrollo | Ciclo SDD compacto y ejemplo de integración con revisión humana. | 1 |
| 3. Diseño general | Vista funcional de los tres servicios y responsabilidades. | 0,5 |
| 4. Solución analítica | Ocho etapas desde el problema predictivo hasta la publicación del modelo. | 4,5 |
| 5. Arquitectura tecnológica | Vista conversacional, vista de datos y despliegue local. | 1,5 |
| 6. Agente de cobranza | Grafo de decisiones y dos secuencias de validación de opciones de pago. | 3 |
| 7. Evaluación y monitoreo | Vista de observabilidad, investigación de un turno y resultados por escenario. | 2 |
| 8. Evolución futura | Decisiones de negocio, arquitectura propuesta y ocho fichas de mejora. | 1,5 |
| 9. Conclusiones | Resultados y límites del modelo y del agente. | 0,5 |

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

### Tercer incremento · ampliación del componente analítico

1. Registrar las tareas y fuentes en [tareas](tasks.md). Vincular los resultados locales de las etapas 001–006 con cada decisión del capítulo 4.
2. Actualizar la introducción, el diagrama de integración y la metodología. Usar la evaluación de una variable de pago como ejemplo del ciclo hipótesis, prueba, revisión y decisión.
3. Desarrollar el capítulo analítico siguiendo la tabla. En las conclusiones, conectar la versión publicada con la priorización proactiva y la consulta de elegibilidad.
4. Ampliar [el verificador](verificar.py) y [la comprobación visual](render.cjs) para los gráficos adicionales. Ejecutar la conciliación, renderizar y registrar resultados y limitaciones.

| Etapa | Decisión que explicará el informe | Evidencia de referencia |
| --- | --- | --- |
| Problema | Definir población, unidad por obligación y mes, horizonte y etiqueta. | [Definición de la etiqueta](../001-datos-etiqueta/tasks.md) |
| Exploración | Explicar la diferencia entre exposición, interés y aceptación y cómo tratar historias incompletas. | [Preparación y calidad](../002-preparacion-datos/tasks.md) |
| Ingeniería de variables | Contrastar perfil, pagos de otras obligaciones, producto, gestión y mora. Incluir señales descartadas y sus motivos. | [Rondas de variables](../004-ingenieria-variables/tasks.md) |
| Experimentación | Comparar las ocho configuraciones iniciales con el corte de 0,5 y con el umbral seleccionado para cada una. | [Ronda exploratoria](../003-componentes-experimentacion/tasks.md) |
| Optimización | Distinguir los cambios de hiperparámetros del ajuste del umbral de clasificación. | [Búsqueda de configuraciones](../005-optimizacion-seleccion-modelo/tasks.md) |
| Selección | Explicar el desempate entre las dos configuraciones de EXP-125 por brecha, incertidumbre y tiempo de inferencia. | [Confirmación de noviembre](../005-optimizacion-seleccion-modelo/tasks.md) |
| Resultados | Separar evaluación de diciembre, análisis retrospectivo y calificación externa pendiente de enero. | [Contrastes posteriores](../006-mejora-predictiva/tasks.md) |
| MLOps | Rastrear datos, receta, umbral, artefacto y ejecución hasta la publicación de v1. Explicar el reajuste de v2. | [Experimentación](../../docs/experimentacion.md) y [publicación](../007-consulta-obligaciones-propension/tasks.md) |

### Segundo incremento · ejecución anterior

1. Tras aprobar el plan, añadir las tareas del segundo incremento a [tareas](tasks.md) y conservar la evidencia de T01–T08. Revisar las ejecuciones originales en `reports/`.
2. Reorganizar el Markdown. Definir al primer uso obligación, propensión, elegibilidad, modelo de lenguaje y protocolo MCP. Trasladar los identificadores de experimentos a las referencias cuando dificulten la lectura.
3. Explicar el ajuste de LightGBM con las dos configuraciones de EXP-125. Contrastar parámetros y brechas con la ronda de confirmación. Mostrar qué se conocía al elegir el modelo y qué se midió después.
4. Redibujar las cinco vistas y las dos secuencias. Usar «¿Qué opciones tengo?» y «Quiero la cuota más baja» para el flujo reactivo. Apoyar el proactivo en la sesión histórica y rotular aparte el control sintético con opción vigente.
5. Actualizar [el verificador](verificar.py) para los nueve capítulos y comprobar las figuras por su función. Regenerar gráficos con etiquetas claras de fallo técnico, fallo de conducta y ruta gratuita. Ejecutar las pruebas de conversación y evaluación y [renderizar el documento](render.cjs).
6. Solicitar una lectura independiente con un agente nuevo sin historial, limitado al Markdown y sus figuras. Pedir primero que describa lo que entendió sin anticiparle las observaciones previas. Registrar hallazgos, correcciones y verificaciones repetidas. Conservar la revisión humana de negocio como pendiente hasta recibirla.

## Validación

- R01, R02 y R04 · Comprobar que los capítulos iniciales explican las dos soluciones y quién calcula, publica y consulta la puntuación.
- R03 y R09 · Generar dos gráficos adicionales desde los resultados originales. El primero comparará las configuraciones de la ronda inicial. El segundo mostrará el aporte de los grupos de variables frente al control de cada ronda. Verificar población, periodo y corte antes de comparar resultados.
- R03 y R06 · Conciliar la ejecución elegida con la evaluación independiente, el archivo de predicciones y el lote disponible en MCP. Mantener identificados los análisis retrospectivos.
- R09 · Estimar la proporción de texto del capítulo 4 excluyendo tablas, figuras y anexos. Revisar legibilidad y enlaces en Markdown. La paginación definitiva se comprobará al exportar.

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
