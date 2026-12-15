# Tareas — Feature 009

- Estado · En curso con el [plan aprobado](plan.md).
- Trazabilidad · Los requisitos se definen en la [especificación](spec.md).

## Trabajo

- [x] **T01 · R01.** Fijar la publicación enmascarada y los clientes preseleccionados. Versionar el catálogo de aceptación a partir de v2 y registrar las reglas de negocio pendientes.
- [ ] **T02 · R01–R02.** Ejecutar las rutas de E01–E07 con MCP histórico y operaciones simuladas. Cubrir consultas por turno, recuperación, aislamiento de sesiones y efectos con comprobante. Evidencia esperada · resultados locales y eventos por caso.
- [x] **T03 · R03.** Incorporar plantillas versionadas, contexto autorizado, redacción con el LLM y validación previa a la entrega. Verificar el respaldo ante texto inválido o indisponibilidad.
- [x] **T04 · R02, R04.** Contrastar recorridos, acciones, efectos y mensajes con expectativas independientes. Probar cambios de saldo y fecha, redacciones válidas alternativas, ofertas indebidas y solicitudes de traslado.
- [x] **T05 · R05–R06.** Ejecutar lotes por modelo y persistir manifiestos, informes por caso y la matriz consolidada. Preservar el detalle por caso ante fallos del proveedor.
- [x] **T06 · R02–R05.** Verificar recorridos representativos desde la API y Gradio con clientes preseleccionados y diálogos simulados.
- [x] **T07 · R05–R06.** Ejecutar la comparación de dos modelos. Identificar diferencias y conservar los límites de cobertura causados por errores del proveedor.
- [ ] **T08 · R01–R06.** Conciliar la evidencia con los requisitos, actualizar la documentación vigente y preparar el documento técnico final de toda la prueba. Evidencia esperada · documento paginado, anexos, comandos reproducibles y decisiones pendientes.

## Evidencia

- T01–T02 · El [control local](../../reports/009-cierre-evaluacion-agente/control-local/resumen.json) obtuvo 15 éxitos en 18 variantes. El manifiesto local fijó dos clientes enmascarados. Quedaron pendientes E01 y dos variantes de E04 por reglas de negocio.
- T03–T04 · Pasaron 13 pruebas de conversación y 17 de evaluación. Los [controles de la 009](../../services/conversational-agent/tests/evaluation/test_historical.py) verifican marcadores, respaldo, hechos alterados y cobertura del catálogo.
- T05–T07 · La [matriz de OpenRouter](../../reports/009-cierre-evaluacion-agente/comparacion-modelos/comparacion.md) conserva el resultado por caso y las referencias a cada turno. Nemotron obtuvo 10/18 y Gemma 1/18. Hubo respuestas HTTP 429. La [integración local](../../reports/009-cierre-evaluacion-agente/integracion.json) verificó la consulta de saldo en Gradio y el traslado idempotente por API.
- T07 · Los [reintentos por modelo](../../reports/009-cierre-evaluacion-agente/reintentos-9935c11d/comparacion.md) cubrieron los 18 pares modelo–caso con fallo de ejecución de la ronda inicial. Nemotron completó los cuatro casos que le faltaban. Su resultado consolidado fue 14 éxitos y un fallo de comportamiento en 15 casos ejecutables. Gemma mantuvo los 14 fallos HTTP 429 por caso. El [contraste adicional con enrutamiento gratuito](../../reports/009-cierre-evaluacion-agente/reintentos-a97bf63b/comparacion.md) obtuvo 3 éxitos y 12 fallos de ejecución. El proveedor usó modelos distintos por llamada.
- T08 · [Informe ejecutivo para revisión](../../reports/009-cierre-evaluacion-agente/documento-tecnico.pdf). El relato enlaza el análisis, el modelo, la arquitectura, MLOps, AgentOps y la validación con decisiones y evidencia. Se verificaron siete páginas de informe y tres de anexos. Las conclusiones y las condiciones para un piloto quedan para revisión conjunta.

## Reproducción

Arrancar MCP en localhost sobre una copia de la publicación histórica, según la [008](../008-agente-conversacional/tasks.md#verificar-la-consulta-histórica). Usar la ruta de esa misma copia para la selección y las ejecuciones. Desde la raíz:

```bash
db=reports/008-agente-conversacional/contexto-verificacion.sqlite
out=reports/009-cierre-evaluacion-agente
agent=services/conversational-agent
uv run --locked --project "$agent" python "$agent/src/evaluate_agent.py" historico --db "$db" --manifest "$out/seleccion-v1.json" --prepare
uv run --locked --project "$agent" python "$agent/src/evaluate_agent.py" historico --db "$db" --manifest "$out/seleccion-v1.json" --simulated --out "$out/control-repeticion"
uv run --locked --project "$agent" python "$agent/src/evaluate_agent.py" historico --db "$db" --manifest "$out/seleccion-v1.json" --reasoning off --model openrouter/nvidia/nemotron-3.5-super-vl:free --model openrouter/google/gemma-4-26b-a4b-it:free --out "$out/modelos-repeticion"
PYTHONPATH="$agent/src" uv run --locked --project "$agent" python "$agent/tests/conversation/check_historical_009.py" --db "$db" --manifest "$out/seleccion-v1.json" --mcp http://127.0.0.1:8011/mcp
```

Para repetir, reutilizar el manifiesto ya preparado y elegir carpetas de salida nuevas. El manifiesto vincula clientes a casos y permanece fuera de Git.

Para regenerar el informe a partir del Markdown y las figuras locales, ejecutar desde la raíz con Pillow y las fuentes DejaVu instaladas. El segundo comando concilia las cuatro ejecuciones por caso, el F1 de diciembre, el lote de enero, las referencias y la paginación.

```bash
uv run --locked --project services/conversational-agent python reports/009-cierre-evaluacion-agente/exportar_documento.py
python3 -B reports/009-cierre-evaluacion-agente/verificar_informe.py
```

## Cierre

- Conciliar los 18 casos heredados y declarar el estado de cada caso del catálogo usado en el informe.
- Verificar que la métrica coincide con los resultados individuales y que los casos exitosos tienen evidencia del recorrido y del mensaje entregado.
- Registrar los criterios de negocio abiertos y su efecto en la cobertura. El cierre requiere resolver los criterios obligatorios del alcance aprobado.
