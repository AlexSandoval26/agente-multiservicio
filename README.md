# Propensión y cobranza

Estimar la aceptación de opciones de pago por obligación para el mes siguiente y apoyar al agente conversacional con herramientas MCP.

**[Spec 001 · EDA](specs/001-datos-etiqueta/spec.md) cerrada.** El modelo y el agente quedan para los siguientes incrementos.

## Por dónde empezar

- [Recomendaciones y predicción de enero](docs/recomendaciones.md)
- [Producto y reglas](docs/product.md) · [Diseño técnico](docs/tech.md) · [Proceso y resultados](docs/process.md)
- [Instrucciones del repositorio](AGENTS.md) · [Plantillas para nuevas especificaciones](specs/templates/)

## Reproducir el análisis

1. Colocar los CSV extraídos y un único `Metadata.xlsx` en `data/raw/`. Los datos locales quedan fuera de Git.
2. Seguir el [guía para ejecutar el EDA completo, repetir una etapa o correr pruebas](specs/001-datos-etiqueta/plan.md) desde la raíz.
3. Abrir [hallazgos](data/eda/findings.md) y [gráficos interactivos](data/eda/distributions.html) generados localmente.

El servicio [propensity](services/propensity/) contiene el código en `src/`, las pruebas directamente en `tests/` y la configuración de uv en su raíz.
