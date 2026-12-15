# Tareas — Feature 012 · Informe técnico de propensión y cobranza

- Estado · [Plan aprobado](plan.md). Revisión de lectores pendiente.
- Criterios de aceptación · [Especificación R01–R09](spec.md#requisitos-y-aceptación).

## Trabajo

### Primer incremento

- [x] T01 · R01, R09 · Inventariar las fuentes, seleccionar la obligación de ejemplo y redactar el contexto y alcance de la demo.
- [x] T02 · R02 · Reconstruir el ciclo SDD de la integración con MCP. Diagramar las intervenciones humanas y del agente de desarrollo.
- [x] T03 · R03 · Explicar la preparación de datos, la selección y la publicación del modelo. Graficar periodos y resultados comparables.
- [x] T04 · R04 · Mapear los tres servicios, los intercambios por lote y por solicitud, el despliegue local y las lecturas y escrituras en SQLite.
- [x] T05 · R01, R05 · Documentar el grafo del agente de cobranza y los dos flujos de conversación. Explicar qué propone el LLM, qué valida LangGraph y qué aporta MCP.
- [x] T06 · R06, R07 · Reconstruir un turno, explicar el seguimiento de experimentos, conciliar resultados por modelo y analizar un fallo y su efecto.
- [x] T07 · R08 · Dibujar la arquitectura propuesta y elaborar fichas de evaluación del agente, respuestas al cliente, calidad del código, nube, CI/CD, infraestructura como código, monitoreo y persistencia.
- [ ] T08 · R01–R09 · Integrar el Markdown y el anexo, verificar las figuras y sus fuentes, registrar la revisión de los lectores y actualizar el proceso al cierre.

### Segundo incremento

- [x] T09 · R01–R03 · Abrir con el objetivo y el desarrollo incremental. Explicar las configuraciones del modelo.
- [x] T10 · R04–R06 · Redibujar las cinco vistas y verificar ambas modalidades de validación de opciones.
- [x] T11 · R07–R09 · Conciliar resultados, regenerar figuras, probar y renderizar.
- [x] T12 · R01, R09 · Recoger la segunda lectura independiente, incorporar ajustes y repetir verificaciones.

### Tercer incremento

- [x] T13 · R01–R03 · Presentar las dos soluciones y las decisiones de entrenamiento en viñetas breves.
- [x] T14 · R03, R06 · Conciliar variables, muestras, experimentos, hiperparámetros y resultados con MLflow y las ejecuciones guardadas.
- [x] T15 · R03, R04, R09 · Generar dos gráficos y documentar el despliegue por lote hasta MCP.
- [x] T16 · R09 · Verificar enlaces, cifras, proporción editorial y representación del informe.

## Evidencia

El [informe Markdown](../../docs/informe-tecnico.md) incluye las figuras y los diagramas. La primera tabla conserva las verificaciones de la edición original.

| Tarea | Evidencia y resultado |
| --- | --- |
| T01 | El verificador enlazó una obligación de la entrega v1 con su score 0,78280 en SQLite, su selección y el comprobante local. El anexo enlaza las fuentes de los incrementos. |
| T02 | El capítulo 2 vincula la [planificación de la 008](../008-agente-conversacional/plan.md), las [tareas T11 y T12](../008-agente-conversacional/tasks.md) y el recorrido histórico. Las aprobaciones se citan según el estado registrado en el plan. |
| T03 | La ejecución de origen de la receta ajustada coincide con evaluación y entrega. El F1 recalculado de diciembre fue 0,673257. [Gráfico](../../docs/figuras/propension.png). |
| T04 | Se contrastaron los puertos, la dependencia de salud y las rutas de las bases con Compose. La consulta SQLite verificó el lote v1 de enero y sus 112.549 filas. |
| T05 | Pasaron 14 pruebas de conversación. El control sintético descartó 0,92 por restricción y priorizó 0,81. El registro histórico confirmó saldo al corte, sondeo sin oferta y rechazo. |
| T06 | Pasaron 17 pruebas de evaluación. Se conciliaron los estados por caso con el catálogo y los consolidados, incluido el fallo del segundo turno de E06_caida. [Matriz](../../docs/figuras/casos.png). |
| T07 | El capítulo 7 recoge las ocho propuestas con problema, dependencia y forma de verificación. Las prioridades y herramientas quedan abiertas. |
| T08 | Se verificaron 42 referencias, siete capítulos, nueve diagramas Mermaid y dos figuras. Falta recoger la revisión técnica y de negocio. |

### Segundo incremento · resultados

- T09 · El documento abre con el objetivo de negocio y el método SDD. La comparación de las dos configuraciones usa las mismas 14 variables. Se verificaron tiempos, brechas y F1 de la ejecución de confirmación.
- T10 · Se verificaron las cinco vistas de arquitectura y las secuencias de opciones de pago. Se conciliaron las respuestas de E02 y las tres variantes de E03 con los resultados individuales del control local. Se comprobó la selección proactiva entre tres candidatas históricas.
- T11 · Pasaron 14 pruebas de conversación y 17 de evaluación. El verificador confirmó nueve capítulos, 45 referencias, las cifras y la configuración de Compose. Chromium renderizó diez diagramas Mermaid y dos figuras.
- T12 · Un agente sin historial recibió solo el Markdown y las figuras. Identificó el papel de la elegibilidad, el uso de la propensión para priorizar y el carácter simulado de ofertas y traslados. Se aclararon el horizonte del modelo, el proveedor externo y los denominadores de Nemotron.
- T12 · La duda sobre la prioridad de una oferta vigente llevó a ejecutar un control sintético adicional con la política existente. La deuda con 0,92 y vigencia sin verificar ganó frente a la de 0,81 con oferta vigente. El resultado fue sondeo abierto sin opción. Se repitieron la conciliación y el renderizado tras los ajustes.

### Tercer incremento · resultados

- T13 · La introducción conecta el entrenamiento con la gestión de cobranza. El capítulo 4 explica en viñetas las decisiones y compara las 14 variables de la receta congelada con sus definiciones.
- T14 · La consulta de MLflow confirmó 187 ejecuciones completadas en 20 grupos, 159 de ellas hasta la confirmación. Se excluyeron 30 originales de ejecuciones migradas y cinco intentos fallidos. Se contrastaron los 12 ajustes con los parámetros y la tabla de F1.
- T15 · Se regeneraron los gráficos de [algoritmos](../../docs/figuras/algoritmos.png) y [variables](../../docs/figuras/variables.png) a partir de las comparaciones de noviembre. El verificador enlazó la ejecución seleccionada con la entrega y contrastó el score del CSV con la publicación y la sesión.
- T16 · Se comprobaron 60 referencias del informe, 11 diagramas y cuatro gráficos. El capítulo analítico contiene 797 de 2.640 palabras de prosa (30,2 %), excluidos encabezados, enlaces, tablas, figuras y anexos. La distribución por página se verificará al exportar.

### Reproducción local

Desde la raíz en Linux, usar el entorno sincronizado con el bloqueo del agente, las fuentes DejaVu y las ejecuciones originales en `reports/`. El [verificador](verificar.py) lee los archivos siguientes en modo de consulta y regenera los cuatro PNG.

- `001-eda/` · Resumen de la etiqueta en `04-hallazgos/findings.json`.
- `003-experimentos/` · Base local de MLflow, población de la ronda inicial y comparaciones de algoritmos, pagos, variables restantes y segmento.
- `006-mejora-predictiva/` · Comparación retrospectiva de diciembre.
- `005-optimizacion/` · Resultados de la búsqueda de hiperparámetros, comparación de confirmación v1, receta congelada, evaluación, entrega y CSV final.
- `008-agente-conversacional/` · Bases de sesiones y publicación histórica, preparación de contexto y recorridos histórico y sintético.
- `009-cierre-evaluacion-agente/` · Integración, resumen de control local, consolidado de `reintentos-a97bf63b` y evidencias individuales referenciadas.
- El catálogo v2, el código y Compose proceden del repositorio. El cálculo utiliza resultados guardados de los proveedores.

```bash
agent=services/conversational-agent
uv run --locked --project "$agent" python specs/012-informe-tecnico/verificar.py
PYTHONPATH="$agent/src" GRADIO_ANALYTICS_ENABLED=False uv run --locked --project "$agent" python -m unittest discover -s "$agent/tests/conversation" -v
PYTHONPATH="$agent/src" uv run --locked --project "$agent" python -m unittest discover -s "$agent/tests/evaluation"
```

La verificación se ejecutó con el entorno ya sincronizado mediante `--offline --no-sync` y `UV_CACHE_DIR=/tmp/bancolombia-uv`. La primera ejecución aislada de conversación quedó bloqueada. La repetición local completó las 14 pruebas.

El [verificador de presentación](render.cjs) usa Node, Playwright, Chromium y el Mermaid de Gradio. Las rutas siguientes corresponden al entorno local utilizado. El argumento final permite conservar una captura temporal para revisar el documento.

```bash
LD_LIBRARY_PATH=/tmp/bancolombia-browser/libs/usr/lib/x86_64-linux-gnu NODE_PATH=/tmp/bancolombia-browser/node_modules CHROMIUM=/tmp/chromium node specs/012-informe-tecnico/render.cjs /tmp/informe012.png
```

## Cierre

- Revisión técnica pendiente · Comprobar si el lector puede reconstruir el traslado y localizar la evidencia del fallo de recuperación.
- Revisión de negocio pendiente · Confirmar si se entiende qué permite el score y cuándo hace falta aclarar la obligación.
- La paginación se comprobará al exportar a PDF en una etapa posterior.
