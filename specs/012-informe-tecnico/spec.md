# Feature 012 — Informe técnico de propensión y cobranza

- Estado · Borrador para revisión con alcance aprobado.
- Componente · Compartido.

## Objetivo

- Dar al equipo técnico y a los supervisores de negocio una explicación del proyecto centrada en las decisiones del agente de cobranza.
- Seguir una obligación desde el cálculo de su propensión hasta el mensaje al cliente y el registro del turno.
- Explicar en cada proceso qué problema se buscaba resolver, qué alternativas se evaluaron, por qué se eligió el diseño, cómo se implementó y qué resultado se verificó.

## Alcance

El informe tendrá siete capítulos. Cada figura responderá una pregunta del capítulo y llevará una conclusión respaldada por evidencia o una indicación de que representa una propuesta.

| Capítulo | Pregunta del lector | Recurso visual |
| --- | --- | --- |
| 1. Propósito y alcance | ¿Qué decisión de cobranza apoya la demo y hasta dónde llega? | Recorrido de una obligación de ejemplo. |
| 2. Desarrollo con agentes | ¿Cómo pasó una necesidad de negocio a una feature verificada? | Ciclo de desarrollo guiado por especificaciones (SDD) con puntos de revisión humana. |
| 3. Propensión | ¿Qué estima el modelo y por qué se publicó esa versión? | Línea de tiempo de los datos y gráfico de resultados por periodo. |
| 4. Arquitectura implementada | ¿Cómo llega el contexto al agente y dónde se guarda la actividad? | Mapa de servicios, interfaces, bases y flujos de datos. |
| 5. Decisiones del agente | ¿Qué puede decir y hacer el agente en cada turno? | Secuencias reactiva y proactiva con decisiones, controles y efectos. |
| 6. Monitoreo y evaluación | ¿Cómo se investiga un turno y qué demostraron las pruebas? | Recorrido de los registros y resultados por modelo y caso. |
| 7. Evolución propuesta | ¿Qué se quiere mejorar y cómo se comprobaría el cambio? | Arquitectura objetivo propuesta y fichas de mejora. |

El incremento cubre la documentación de la solución y sus propuestas de evolución. La implementación de mejoras y la exportación a PDF corresponden a etapas posteriores.

## Entradas y salidas

- Fuentes de contexto · [Producto](../../docs/product.md), [diseño técnico](../../docs/tech.md), [proceso y resultados](../../docs/process.md) y [guía de ejecución](../../README.md).
- Fuentes de verificación · Especificaciones, planes, tareas, código, configuraciones y evidencia de ejecuciones reproducibles. Usar ejemplos sintéticos o enmascarados y excluir credenciales y datos personales.
- Entrega inicial · `docs/informe-tecnico.md` con diagramas versionables, gráficos reproducibles y un anexo que vincule los incrementos con su evidencia.
- Edición posterior · Máximo de 15 páginas de texto, excluidos anexos, imágenes y tablas. Verificar la paginación al exportar el PDF.

## Requisitos y aceptación

| ID | Dado | Cuando | Resultado verificable |
| --- | --- | --- | --- |
| R01 | Una obligación de ejemplo | El lector sigue su recorrido | Identifica el objetivo de negocio, el periodo de los datos, la decisión y su alcance. Distingue hechos históricos, simulaciones y propuestas. |
| R02 | La [integración del agente con MCP](../008-agente-conversacional/spec.md) | Se explica el SDD incremental | El ejemplo enlaza requisito, plan, revisión, aprobación, implementación y prueba. Identifica las responsabilidades humanas y del agente de desarrollo, y señala los pasos sin evidencia disponible. |
| R03 | Los [experimentos y entregas](../005-optimizacion-seleccion-modelo/tasks.md) | Se explica la selección | Se identifica la etiqueta, la unidad por obligación y mes, el horizonte, las variables decisivas y los cortes de entrenamiento, selección y evaluación. Se justifica la versión publicada y se distingue la propensión de la elegibilidad y del pago. |
| R04 | La [publicación](../007-consulta-obligaciones-propension/tasks.md) y el [arranque local](../010-arranque-servicios/tasks.md) | Se recorre el mapa | Se identifica qué produce `propensity`, qué publica y consulta `collections-mcp` y qué persiste `conversational-agent`. Las flechas indican dirección, datos, interfaz y momento de intercambio. Se distinguen las bases SQLite de cobranza y sesiones. |
| R05 | Una consulta reactiva y un contacto proactivo | Se siguen ambos diagramas | Se ve cómo Gradio y la API reciben el turno, qué aporta MCP, qué propone el LLM y qué controla LangGraph. Se explica la selección entre obligaciones, la elegibilidad sin verificar, el rechazo y la autorización del traslado simulado. |
| R06 | Un turno con evidencia disponible | Se investiga la respuesta entregada | El lector puede localizar la decisión, las consultas y los eventos de sesión. Se explica qué registra MLflow sobre los experimentos, qué vínculos existen entre registros y qué monitoreo queda pendiente. |
| R07 | La [evaluación del agente](../009-cierre-evaluacion-agente/tasks.md) | Se comparan resultados | Se muestran catálogo, casos ejecutados y éxitos por modelo. Se distinguen fallos de comportamiento y proveedor, criterios pendientes y casos sin ejecutar. Se documenta un fallo con su efecto y se identifica cada oferta indebida detectada. |
| R08 | Las mejoras propuestas | Se revisa cada ficha | Se identifican el problema, el cambio esperado, las dependencias, las decisiones pendientes y una forma de comprobar el resultado. |
| R09 | El Markdown y sus anexos | Se revisan cifras, figuras y enlaces | Cada resultado remite al código ejecutado y a su evidencia. Los diagramas se leen en el formato acordado y las referencias indican qué archivos requieren ejecución local. |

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

- Usar como referencia el informe de la 009 y contrastar su contenido con la implementación y las verificaciones posteriores.
- Vincular R01–R09 con tareas y evidencia reproducible. Conciliar las métricas, periodos y denominadores con sus ejecuciones de origen.
- Verificar los enlaces, la representación de las figuras y la correspondencia de las conexiones con el código y la configuración.
- Revisar con ambos públicos si pueden explicar una decisión del agente, localizar su evidencia y reconocer los límites de la demo.

## Preguntas pendientes

- ¿Qué criterios de negocio se usarían para valorar la claridad, el tono y la utilidad de una respuesta?
- ¿Qué mejoras tienen prioridad y qué decisiones de arquitectura deben quedar abiertas en el diseño futuro?
