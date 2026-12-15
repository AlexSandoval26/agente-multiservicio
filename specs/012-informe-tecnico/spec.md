# Feature 012 — Informe técnico de propensión y cobranza

- Estado · Segundo incremento con [plan de reescritura aprobado](plan.md).
- Componente · Compartido.

## Objetivo

- Explicar al equipo técnico y a los supervisores de negocio cómo se desarrolló un agente que valida opciones de pago y qué puede comunicar bajo cada condición.
- Permitir que una persona sin conocimiento del repositorio entienda el proceso de desarrollo, las decisiones de diseño y los resultados. Introducir el caso de una obligación al explicar la priorización proactiva.
- Explicar en cada proceso qué problema se buscaba resolver, qué alternativas se evaluaron, por qué se eligió el diseño, cómo se implementó y qué resultado se verificó.

## Alcance

La primera lectura independiente identificó la priorización como propósito principal. El segundo incremento abre con el objetivo de validar opciones de pago y explica de inmediato cómo se trabajó. Cada figura responderá una pregunta y llevará una interpretación respaldada por evidencia o una indicación de que representa una propuesta.

| Capítulo | Pregunta del lector | Recurso visual |
| --- | --- | --- |
| 1. Introducción | ¿Qué necesidad de cobranza originó el proyecto y cómo se abordó? | Objetivo y límites de la demo. |
| 2. Metodología de desarrollo | ¿Cómo se pasó de una necesidad a una funcionalidad verificada? | Ciclo de desarrollo guiado por especificaciones (SDD) con revisión humana. |
| 3. Diseño general | ¿Qué responsabilidad tiene cada componente? | Arquitectura funcional. |
| 4. Modelo de propensión | ¿Qué estima, qué se ajustó y por qué se eligió esa configuración? | Arquitectura analítica, cortes temporales y comparación de modelos. |
| 5. Arquitectura tecnológica | ¿Cómo circulan y se conservan los datos? | Vistas independientes de conversación y persistencia. |
| 6. Agente de cobranza | ¿Cuándo puede presentar una opción, explicar una restricción o solicitar una revisión? | Flujos reactivo y proactivo de opciones de pago. |
| 7. Evaluación y monitoreo | ¿Cómo se investiga una decisión y qué demostraron las pruebas? | Arquitectura de observabilidad y resultados por caso. |
| 8. Evolución futura | ¿Qué se quiere mejorar y cómo se comprobaría el cambio? | Arquitectura objetivo propuesta y ocho fichas. |
| 9. Conclusiones | ¿Qué se logró y qué decisiones siguen abiertas? | Síntesis de resultados, límites y aprendizajes. |

El incremento cubre la documentación de la solución y sus propuestas de evolución. La implementación de mejoras y la exportación a PDF corresponden a etapas posteriores.

## Entradas y salidas

- Fuentes de contexto · [Producto](../../docs/product.md), [diseño técnico](../../docs/tech.md), [proceso y resultados](../../docs/process.md) y [guía de ejecución](../../README.md).
- Fuentes de verificación · Especificaciones, planes, tareas, código, configuraciones y evidencia de ejecuciones reproducibles. Usar ejemplos sintéticos o enmascarados y excluir credenciales y datos personales.
- Entrega inicial · `docs/informe-tecnico.md` con diagramas versionables, gráficos reproducibles y un anexo que vincule los incrementos con su evidencia.
- Edición posterior · Máximo de 15 páginas de texto, excluidos anexos, imágenes y tablas. Verificar la paginación al exportar el PDF.

## Requisitos y aceptación

| ID | Dado | Cuando | Resultado verificable |
| --- | --- | --- | --- |
| R01 | Un lector nuevo | Lee la introducción y la metodología | Puede explicar el propósito del agente y cómo se trabajó. Cada término técnico se define al primer uso. Los ejemplos identifican periodo, alcance, hechos históricos y simulaciones. |
| R02 | La [integración del agente con MCP](../008-agente-conversacional/spec.md) | Se explica el SDD incremental | El ejemplo enlaza requisito, plan, revisión, aprobación, implementación y prueba. Identifica las responsabilidades humanas y del agente de desarrollo, y señala los pasos sin evidencia disponible. |
| R03 | Los [experimentos y entregas](../005-optimizacion-seleccion-modelo/tasks.md) | Se explica la selección | Se identifica la etiqueta, la unidad por obligación y mes, el horizonte, las variables decisivas y los cortes de entrenamiento, selección y evaluación. Se justifica la versión publicada y se distingue la propensión de la elegibilidad y del pago. |
| R04 | La [publicación](../007-consulta-obligaciones-propension/tasks.md) y el [arranque local](../010-arranque-servicios/tasks.md) | Se recorre el mapa | Se identifica qué produce `propensity`, qué publica y consulta `collections-mcp` y qué persiste `conversational-agent`. Las flechas indican dirección, datos, interfaz y momento de intercambio. Se distinguen las bases SQLite de cobranza y sesiones. |
| R05 | Una solicitud de opciones de pago y una apertura proactiva | Se siguen ambos diagramas | El reactivo parte de la necesidad del cliente y muestra alternativas, restricciones y elegibilidad sin verificar. El proactivo explica el disparador, el filtro, la selección, el rechazo y la autorización del traslado simulado. Se identifica qué aporta cada servicio. Las consultas de saldo quedan como pruebas complementarias. |
| R06 | Un turno con evidencia disponible | Se investiga la respuesta entregada | El lector puede localizar la decisión, las consultas y los eventos de sesión. Se explica qué registra MLflow sobre los experimentos, qué vínculos existen entre registros y qué monitoreo queda pendiente. |
| R07 | La [evaluación del agente](../009-cierre-evaluacion-agente/tasks.md) | Se comparan resultados | Se muestran catálogo, casos ejecutados y éxitos por modelo. Se distinguen fallos de comportamiento y proveedor, criterios pendientes y casos sin ejecutar. Se documenta un fallo con su efecto y se identifica cada oferta indebida detectada. |
| R08 | Las mejoras propuestas | Se revisa cada ficha | Se identifican el problema, el cambio esperado, las dependencias, las decisiones pendientes y una forma de comprobar el resultado. |
| R09 | El Markdown y sus anexos | Se revisan cifras, figuras y enlaces | Cada resultado remite al código ejecutado y a su evidencia. Los diagramas se leen en el formato acordado y las referencias indican qué archivos requieren ejecución local. |

### Criterios del segundo incremento

- R03 · Definir la etiqueta y el score antes de interpretar métricas. Comparar configuración base y ajustada, variables compartidas, parámetros modificados y motivo de selección. Explicar por separado el corte de clasificación y el filtro de sondeo.
- R04 y R06 · Presentar cinco diagramas de arquitectura legibles por separado. Identificar las conexiones entre lote y conversación, los datos que salen del entorno local y los controles de acceso actuales.
- R05 · Mostrar los motivos de descarte y selección entre las candidatas del ejemplo. Distinguir la apertura en la demo, las opciones sintéticas y el alcance de la elegibilidad histórica.
- R07 · Explicar qué evidencia existe sobre interpretación, cumplimiento de reglas, calidad del mensaje y disponibilidad técnica. Identificar dimensiones pendientes de medición y distinguir la versión del modelo de la del catálogo.
- R09 · Un segundo agente sin historial leerá solo el informe y sus figuras. Registrar qué entiende del propósito, los flujos, la selección del modelo y los límites, así como los ajustes derivados de la lectura.

### Mejoras propuestas para R08

- **Evaluación del agente.** Ampliar los casos de ambigüedad y recuperación. Comparar versiones con los mismos guiones y revisar por separado el recorrido, la acción, los efectos y el mensaje entregado.
- **Respuestas al cliente.** Revisar claridad, tono, fidelidad a los hechos y utilidad del siguiente paso. Contrastar mensajes de un mismo turno, incluidas las respuestas de respaldo, con criterios acordados con negocio.
- **Calidad del código.** Evaluar herramientas de análisis y limpieza. Comparar versiones simplificadas mediante las pruebas de comportamiento existentes.
- **Migración a la nube.** Diseñar el despliegue de los servicios, su conectividad y la persistencia. Comprobar el recorrido integrado en el entorno propuesto.
- **Integración y despliegue continuos (CI/CD).** Definir cómo validar, publicar y revertir una versión.
- **Infraestructura como código.** Describir cómo reproducir el entorno y comprobar que los servicios se comunican tras el despliegue.
- **Monitoreo.** Comparar herramientas, entre ellas Datadog, mediante la investigación de un turno fallido y sus llamadas a MCP y al LLM.
- **Persistencia.** Explorar bases de datos no relacionales para registros y eventos. Definir cómo organizar lotes, datos de negocio y sesiones, y verificar que se pueda reconstruir una consulta.

## Evaluación

- Contrastar la primera edición de la 012 y las observaciones de sus lectores con la implementación y las ejecuciones originales.
- Vincular R01–R09 con tareas y evidencia reproducible. Conciliar las métricas, periodos y denominadores con sus ejecuciones de origen.
- Verificar los enlaces, la representación de las figuras y la correspondencia de las conexiones con el código y la configuración.
- Revisar con ambos públicos si pueden explicar una decisión del agente, localizar su evidencia y reconocer los límites de la demo.

## Preguntas pendientes

- ¿Qué criterios de negocio se usarían para valorar la claridad, el tono y la utilidad de una respuesta?
- ¿Qué mejoras tienen prioridad y qué decisiones de arquitectura deben quedar abiertas en el diseño futuro?
