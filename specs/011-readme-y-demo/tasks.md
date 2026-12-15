# Tareas · Feature 011

- Documentos · [Especificación](spec.md) y [plan](plan.md).

## Trabajo

- [x] T01 · R01 y R02 · Reorganizar el README y verificar comandos y enlaces a la guía de experimentación.
- [x] T02 · R03 · Mejorar la presentación de Gradio y verificarla en escritorio y móvil.
- [x] T03 · R04 · Verificar los flujos reactivo y proactivo con datos sintéticos.
- [x] T04 · R01–R04 · Actualizar producto, diseño técnico y proceso con los resultados del incremento.

## Evidencia

- T01 · R01 y R02 · Se conservaron los 26 bloques de comandos. Pasaron la verificación de rutas y anclas, `bash -n iniciar-servicios.sh` y `docker compose config --quiet`. [Verificador documental](../../reports/011-readme-y-demo/verificar_documentacion.py) · [Guía de experimentación](../../docs/experimentacion.md).
- T02 · R03 · Chromium verificó la posición de los botones, el foco de teclado, los estados de los controles y la ausencia de desbordamiento horizontal a 1280 × 1000 y 375 × 820. Se ajustó el evento del campo de cliente para habilitar el inicio cuando cambia su valor. [Escritorio](../../reports/011-readme-y-demo/ejecucion.Z83oRU/gradio-escritorio.png) · [Móvil](../../reports/011-readme-y-demo/ejecucion.Z83oRU/gradio-movil.png) · [Salida de la prueba](../../reports/011-readme-y-demo/ejecucion.Z83oRU/navegador.txt).
- T03 · R04 · La integración sintética verificó el saldo reactivo, la apertura y abstención proactivas, el rechazo, el traslado simulado, el cierre y una sesión nueva. Pasaron 14 pruebas de conversación, 17 de evaluación y 6 de MCP. [Resultado integrado](../../reports/011-readme-y-demo/ejecucion.Z83oRU/conversacion.json).
- T04 · R01–R04 · [Producto](../../docs/product.md) · [Diseño técnico](../../docs/tech.md) · [Proceso](../../docs/process.md#011--guía-del-repositorio-y-demo-de-cobranza).

## Reproducción local

- Ejecutar `python3 -B reports/011-readme-y-demo/verificar_documentacion.py` desde la raíz para verificar el movimiento desde el README original y los enlaces locales.
- El [lanzador de integración](../../reports/011-readme-y-demo/verificar_integracion.sh) crea bases temporales con los casos sintéticos de la 008 y llama al [verificador de navegador](../../reports/011-readme-y-demo/verificar_navegador.cjs). Requiere los entornos locales preparados, Node.js con `playwright-core` resoluble y la ruta de un Chromium en `COBRANZA_CHROMIUM`.
- La prueba de conversación usa el intérprete local de demostración. Las comprobaciones de Compose en este incremento cubren la configuración.
