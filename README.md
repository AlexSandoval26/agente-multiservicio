# Propensión y cobranza

Estimar la aceptación de opciones de pago por obligación para el mes siguiente y apoyar al agente conversacional con herramientas MCP.

**[Spec 002 · Preparación de datos](specs/002-preparacion-datos/spec.md) cerrada.** El entrenamiento y el agente quedan para los siguientes incrementos.

## Por dónde empezar

- [Recomendaciones y predicción de enero](docs/recomendaciones.md)
- [Producto y reglas](docs/product.md) · [Diseño técnico](docs/tech.md) · [Proceso y resultados](docs/process.md)
- [Instrucciones del repositorio](AGENTS.md) · [Plantillas para nuevas especificaciones](specs/templates/)

## Reproducir el análisis

1. Colocar los CSV extraídos y un único `Metadata.xlsx` en `data/raw/`. Los datos locales quedan fuera de Git.
2. Seguir la [guía para ejecutar el EDA completo, repetir una etapa o correr pruebas](specs/001-datos-etiqueta/plan.md) desde la raíz.
3. Abrir [hallazgos](data/eda/findings.md) y [gráficos interactivos](data/eda/distributions.html) generados localmente.

## Preparar los datos para experimentos

Ejecutar desde la raíz con los CSV originales y el entorno de [propensity](services/propensity/).

```bash
uv run --locked --project services/propensity python services/propensity/src/prepare.py
```

Usar los archivos de `data/prepared/<version>/` y guardar el identificador impreso con cada experimento. Consultar el [plan de verificación](specs/002-preparacion-datos/plan.md) y la [versión validada](specs/002-preparacion-datos/tasks.md).
