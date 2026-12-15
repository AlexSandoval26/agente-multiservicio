# Tareas — Feature 009

- Estado · Propuestas. La ejecución comienza con la aprobación del [plan](plan.md).
- Trazabilidad · Los requisitos se definen en la [especificación](spec.md).

## Trabajo

- [ ] **T01 · R01.** Versionar el catálogo de aceptación a partir de v2. Conciliar sus 18 IDs, revisar las expectativas por variante y registrar las reglas de negocio pendientes. Evidencia esperada · inventario y salida del validador.
- [ ] **T02 · R01–R02.** Completar el adaptador sintético y las rutas de E01–E07. Cubrir secuencias de herramientas por turno, recuperación, aislamiento de sesiones y efectos con comprobante. Evidencia esperada · resultados locales y eventos por caso.
- [ ] **T03 · R03.** Incorporar plantillas versionadas, contexto autorizado, redacción con el LLM y validación previa a la entrega. Verificar el respaldo ante texto inválido o indisponibilidad. Evidencia esperada · pruebas que vinculen cada plantilla con el texto generado y el entregado.
- [ ] **T04 · R02, R04.** Contrastar recorridos, acciones, efectos y mensajes con expectativas independientes. Probar redacciones válidas alternativas y controles que alteren orden, hechos, ofertas o confirmaciones. Evidencia esperada · criterios y resultados reproducibles por control.
- [ ] **T05 · R05–R06.** Ejecutar lotes por modelo y persistir manifiestos, informes por caso y la matriz consolidada. Verificar totales, clasificación de fallos y recuperación de resultados parciales. Evidencia esperada · ejecución local con artefactos conciliados.
- [ ] **T06 · R02–R05.** Verificar recorridos representativos desde la API y Gradio con datos sintéticos. Comparar el historial de eventos con el mensaje visible al cliente y con el comprobante cuando corresponda. Evidencia esperada · informe por turno y resultado de la prueba de interfaz.
- [ ] **T07 · R05–R06.** Ejecutar la comparación de al menos dos modelos bajo las condiciones acordadas. Identificar los casos donde difieren y vincular cada diferencia con su criterio y evidencia. Evidencia esperada · informes reales, matriz y resumen por familia.
- [ ] **T08 · R01–R06.** Conciliar la evidencia con los requisitos y actualizar `docs/product.md`, `docs/tech.md` y `docs/process.md` al cierre. Evidencia esperada · comandos reproducibles, referencias a resultados y decisiones pendientes.

## Evidencia

- Registro pendiente de ejecución. Por cada tarea, anotar el requisito, el comando exacto, las versiones, el resultado observado y el enlace al artefacto o prueba.
- Consolidar la ejecución en `reports/009-cierre-evaluacion-agente/` con referencias desde este documento. Vincular los informes por caso a su ejecución en la matriz.

## Cierre

- Conciliar los 18 casos heredados y declarar el estado de cada caso del catálogo usado en el informe.
- Verificar que la métrica coincide con los resultados individuales y que los casos exitosos tienen evidencia del recorrido y del mensaje entregado.
- Registrar los criterios de negocio abiertos y su efecto en la cobertura. El cierre requiere resolver los criterios obligatorios del alcance aprobado.
