# Propensión y cobranza

Estimar la aceptación de opciones de pago por obligación para el mes siguiente y apoyar al agente conversacional con herramientas MCP.

**[Spec 002 · Preparación de datos e ingeniería de variables](specs/002-preparacion-datos/spec.md) completada.** Disponibles las particiones y la validación estadística de los 14 predictores. El entrenamiento queda pendiente.

## Por dónde empezar

- [Recomendaciones y predicción de enero](docs/recomendaciones.md)
- [Producto y reglas](docs/product.md) · [Diseño técnico](docs/tech.md) · [Proceso y resultados](docs/process.md)
- [Instrucciones del repositorio](AGENTS.md) · [Plantillas para nuevas especificaciones](specs/templates/)

## Código y pruebas

Los cuatro comandos del servicio permanecen en [`src/`](services/propensity/src/). Cada carpeta funcional tiene su equivalente en [`tests/`](services/propensity/tests/). Las [plantillas HTML](services/propensity/src/templates/) se guardan juntas en `src/templates/`.

| Función | Código | Pruebas |
| --- | --- | --- |
| Exploración y población | [exploration](services/propensity/src/exploration/) | [exploration](services/propensity/tests/exploration/) |
| Preparación de datos | [preparation](services/propensity/src/preparation/) | [preparation](services/propensity/tests/preparation/) |
| Validación estadística | [validation](services/propensity/src/validation/) | [validation](services/propensity/tests/validation/) |
| Claves, rutas y huellas | [shared](services/propensity/src/shared/) | [shared](services/propensity/tests/shared/) |

## Reportes locales

Los informes se agrupan en `reports/` por número de especificación. Los datos permanecen en `data/`. Ambas carpetas de resultados quedan fuera de Git.

| Etapa | Informe |
| --- | --- |
| 001 · Exploración | [01 Inventario](reports/001-eda/01-inventario/inventory.md) · [02 Calidad](reports/001-eda/02-calidad/quality.md) · [03 Distribuciones](reports/001-eda/03-distribuciones/distributions.html) · [04 Hallazgos](reports/001-eda/04-hallazgos/findings.md) |
| 002 · Validación | [Informe interactivo](reports/002-validacion/d8f20f55fbd577e7ee95ba3b94a597c8c1a1ba4fda5bfe8c779e6b693a193fa9/report.html) · [Métricas](reports/002-validacion/d8f20f55fbd577e7ee95ba3b94a597c8c1a1ba4fda5bfe8c779e6b693a193fa9/metrics.json) |

## Reproducir el análisis

1. Colocar los CSV extraídos y un único `Metadata.xlsx` en `data/raw/`. Los datos locales quedan fuera de Git.
2. Seguir la [guía para ejecutar el EDA completo, repetir una etapa o correr pruebas](specs/001-datos-etiqueta/plan.md) desde la raíz.

## Preparar los datos para experimentos

Ejecutar desde la raíz con los CSV originales y el entorno de [propensity](services/propensity/).

```bash
uv run --locked --project services/propensity python services/propensity/src/prepare.py
```

Usar los archivos de `data/prepared/<version>/` y guardar el identificador impreso con cada experimento. Consultar el [plan de verificación](specs/002-preparacion-datos/plan.md) y la [versión validada](specs/002-preparacion-datos/tasks.md).

## Revisar las variables

Seguir la [guía de validación estadística](specs/002-preparacion-datos/plan.md#ejecución-y-comprobaciones) o consultar los [resultados resumidos](specs/002-preparacion-datos/tasks.md#validación-estadística). Cada versión genera su propia carpeta en `reports/002-validacion/<version>/`.
