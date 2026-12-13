# 001 · Tareas y evidencia de cierre

**10 de 10 completadas.** [Criterios](spec.md) · [Ejecución](plan.md)

Los resultados se generan en `reports/001-eda/`. Consultar los [módulos del EDA](../../services/propensity/src/exploration/) y sus [pruebas](../../services/propensity/tests/exploration/).

| Tarea | Requisito | Evidencia |
| --- | --- | --- |
| T01 · Selección de herramientas | R01–R06 | Plan y versiones en `pyproject.toml` y `uv.lock`. |
| T02 · Entorno y CLI | R01–R06 | `eda.py --check-env` verifica CSV, Excel y HTML sintéticos. |
| T03 · Inventario | R01 | `inventory.py` y `inventory.json`. Seis CSV, cuatro hojas y seis columnas con tipos por revisar. |
| T04 · Calidad y cruces | R02 | `quality.py`, `relationships.py` y `quality.json`. Cuatro fuentes con claves repetidas y tres cruces con expansión. |
| T05 · Distribuciones | R03 | `distributions.py`, `plots.py` y [plantilla de distribuciones](../../services/propensity/src/templates/distributions.template.html). 86 gráficos y 110 descripciones para 112 campos. |
| T06 · Respuesta | R04 | `response.py` y sección `response` de `findings.json`. Balance y cruces de 568.251 filas. |
| T07 · Tiempo | R05 | `temporal.py` y sección `periods`. Cinco fuentes con fechas y una plantilla sin periodo. |
| T08 · Contexto | R06 | `context.py` y sección `context`. Campos documentados y términos de búsqueda. |
| T09 · Validación | R01–R06 | 30 pruebas pytest. Chromium verificó seis tablas y 86 gráficos sin errores de JavaScript en `html-validation.json`. |
| T10 · Síntesis | R01–R06 | `findings.py` genera [hallazgos](../../reports/001-eda/04-hallazgos/findings.md). `population.py` compara poblaciones y verifica los ID de enero. |

## Cierre

Los JSON de análisis conservan comandos y huellas. La comprobación de la plantilla valida la correspondencia de claves. El rendimiento predictivo sigue sin evaluar.

[Decisiones pendientes](../../docs/process.md) · [Recomendaciones para el modelo y el agente](../../docs/recomendaciones.md)
