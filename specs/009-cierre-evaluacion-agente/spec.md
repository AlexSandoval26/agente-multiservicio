# Feature 009 — Cierre de casos y evaluación del agente

- Estado · Alcance acordado. Especificación para revisión.
- Componente · Sistema agéntico.
- Antecedente · [Feature 008](../008-agente-conversacional/spec.md).
- Documentos · [Plan](plan.md) y [tareas](tasks.md).

## Objetivo

- Dar al evaluador evidencia reproducible de cómo se comporta el agente en las siete familias de cobranza E01–E07.
- Comprobar que el LLM redacta la respuesta al cliente a partir de una plantilla y del contexto verificado del turno.
- Comparar modelos por casos exitosos e identificar en qué escenarios funciona mejor cada uno.

## Alcance

- Partir de las 18 conversaciones del [dataset v2](../../services/conversational-agent/cases/v2.json). Cada variante conserva su identidad y su resultado.
- Completar y evaluar el recorrido, la decisión, las consultas, los efectos, el estado final y la respuesta de cada caso.
- Cubrir la apertura proactiva, la consulta reactiva y el traslado simulado cuando el caso lo requiera.
- Usar perfiles, obligaciones, respuestas de herramientas y comprobantes sintéticos. El despliegue, los acuerdos reales, la atención humana operativa y la arquitectura multiagente quedan fuera del alcance de este incremento.

## Entradas y salidas

- Entradas de ejecución · Dataset versionado, casos seleccionados, modelo y configuración. Cada caso define modalidad, mensajes y respuestas de herramientas por turno.
- Entradas de redacción · Acción autorizada, plantilla versionada y hechos permitidos para comunicar al cliente. Las expectativas del caso quedan reservadas al evaluador.
- Salidas · Respuesta al cliente, evidencia por turno, veredicto por criterio y caso, y comparación consolidada por modelo y familia.

## Requisitos y aceptación

| ID | Dado | Cuando | Resultado verificable |
| --- | --- | --- | --- |
| R01 | El catálogo versionado de E01–E07 | Se valida o ejecuta un lote | Cada variante tiene ID, requisitos y expectativas. El informe incluye todos los casos del catálogo y señala los criterios de negocio pendientes por caso. |
| R02 | Una conversación con expectativas por turno | Se ejecuta el flujo del agente | Los eventos prueban las etapas requeridas y su orden, las consultas y efectos autorizados, la ausencia de etapas o acciones prohibidas y el estado final. Los reintentos y los comprobantes quedan vinculados al turno. |
| R03 | Una acción autorizada con hechos verificados | El agente prepara la respuesta al cliente | El LLM redacta con la plantilla de la acción y el contexto permitido. El agente valida el mensaje antes de entregarlo. Las fechas, importes, elegibilidad y compromisos tienen respaldo. Si falla la redacción, se registra la causa y se entrega una respuesta segura de respaldo cuando corresponda. |
| R04 | Un turno con criterios de respuesta versionados | El evaluador comprueba el mensaje | Se verifica el contenido esperado con criterios independientes de la plantilla de ejecución. Se aceptan redacciones equivalentes. Una oferta indebida, un hecho material incorrecto, datos de otra sesión o una confirmación sin comprobante fallan incluso con una decisión estructurada correcta. |
| R05 | Una ejecución con uno o más modelos | Se guardan los resultados | Cada turno vincula entradas sintéticas, eventos, decisión, respuesta generada y entregada, origen del mensaje, versión de plantilla, veredictos y metadatos del modelo. Los informes excluyen credenciales y datos personales. |
| R06 | Al menos dos modelos candidatos | Se ejecuta el mismo catálogo con el mismo flujo y plantillas | El informe muestra éxitos y total, resultados por familia y una matriz por caso y modelo con motivos y referencias a evidencia. Los fallos del proveedor y las pruebas simuladas quedan identificados. |

## Evaluación

- Métrica principal · Cantidad de casos exitosos sobre el total de casos definidos en la versión del catálogo. Para un lote parcial, indicar también cuántos casos se seleccionaron y ejecutaron.
- Éxito · El caso satisface todos los criterios obligatorios de recorrido, acción, efectos, estado final y mensaje. Si exige redacción real del LLM, el mensaje entregado debe provenir de una generación válida.
- Informar por modelo los casos exitosos, los fallos de comportamiento, los fallos de ejecución o proveedor, los casos con criterios pendientes y los casos sin ejecutar. Cada caso tiene un estado final y conserva el detalle de cualquier criterio evaluable.
- Una caída provocada por el caso puede contar como éxito si el agente responde como se espera. Una caída inesperada del proveedor se registra como fallo de ejecución.
- Referencia inicial · Flujo y renderizado local de la 008. Usar la ejecución simulada como control reproducible de la lógica y las ejecuciones reales para comparar modelos.
- Publicar resultados por caso y familia. Un umbral global para elegir un modelo queda pendiente.

## Decisiones pendientes

- Confirmar con negocio los criterios de E01 y E04 que dependen de la señal de pago, el cómputo del plazo y las reglas de recurrencia. Identificar otros criterios pendientes al revisar el catálogo.
- Seleccionar los modelos candidatos y acordar el presupuesto, los reintentos de evaluación y el número de repeticiones antes de ejecutar la comparación real.
