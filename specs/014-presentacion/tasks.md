# Tareas — Feature 014 · Presentación final HTML

- Estado · Plan aprobado.
- Criterios · [spec.md](spec.md#requisitos-y-aceptación).

## Trabajo

- [x] T01 / R01 · Crear la especificación, el plan y la estructura de tareas.
- [x] T02 / R01–R04 · Implementar las 14 diapositivas y la distribución de tiempo.
- [x] T03 / R02–R03 · Construir el bloque directivo con las dos soluciones.
- [x] T04 / R04–R05 · Incorporar arquitectura, implementación y evidencia técnica.
- [x] T05 / R06 · Generar un HTML autónomo con gráficos incrustados.
- [x] T06 / R07 · Verificar duración, contenido, navegación y recursos externos.
- [x] T07 / R07 · Renderizar en Chromium y revisar la maquetación.
- [x] T08 / R01–R07 · Actualizar documentación y cerrar la feature.

## Evidencia

- Tarea y requisito: `T01–T08 / R01–R07`.
- Verificación ejecutada:
  - `uv run --locked --project services/conversational-agent python specs/014-presentacion/generar.py`
  - `uv run --locked --project services/conversational-agent python specs/014-presentacion/verificar.py`
  - `LD_LIBRARY_PATH=/tmp/bancolombia-browser/libs/usr/lib/x86_64-linux-gnu NODE_PATH=/tmp/bancolombia-browser/node_modules CHROMIUM=/tmp/chromium node specs/014-presentacion/render.cjs docs/presentacion.html /tmp/presentacion014.png`
- Resultado:
  - 14 diapositivas, 900 segundos, 5 directivas y 9 técnicas.
  - Cinco usos de cuatro gráficos incrustados y sin recursos externos.
  - Chromium confirmó navegación y ausencia de desbordamiento.
- Referencia: `spec.md`, `plan.md`, `tasks.md`, `generar.py`, `verificar.py` y `render.cjs`.

## Cierre

- Pendientes: ninguno.
- Limitaciones: el HTML final queda en `docs/presentacion.html` y conserva los límites de la evidencia local.


## Revisión de contenido y diseño · R01–R07

- [x] T09 / R02–R05 · Sustituir las definiciones por resultados y decisiones. Separar estabilidad poblacional, brecha de generalización y prueba temporal. Explicar los contratos entre servicios y los controles con escenarios simulados.
- [x] T10 / R05 · Contrastar cifras con las tareas 002 y 005 y el informe. A partir de 40.151 aciertos positivos, 32.082 falsos positivos y 6.890 omisiones, verificar precisión, sensibilidad, F1 y diferencias con noviembre y el corte de 0,5.
- [x] T11 / R01, R06–R07 · Repetir los tres comandos de la sección de evidencia. Las capturas llevan el número de diapositiva como sufijo.

Resultado de la revisión

- 14 diapositivas y 900 segundos planificados, con 300 para el bloque directivo y 600 para el técnico.
- Cuatro gráficos incrustados, cada uno una vez. Clic para ampliar y Esc para cerrar.
- Chromium verificó navegación y ampliación sin desbordamientos a 1280 × 720, 1440 × 900 y 1920 × 1080.
- La comparación usa las cifras publicadas. La brecha de entrenamiento y validación procede de los resultados originales, redondeados por separado. No se reentrenaron modelos.

## Recorrido de una gestión de cobranza

- [x] T12 / R02–R03 · Abrir con las tres deudas del caso reconstruido en la 012. Separar prioridad, vigencia y autorización. Retomar el comprobante al justificar el piloto.
- [x] T13 / R04–R05 · Relacionar los cruces y la etiqueta de la 001 con la preparación de la 002. Distinguir la exploración de la 003 y la 004, la prueba de la 005 y los análisis retrospectivos de la 006 y la 013.
- [x] T14 / R04–R05 · Vincular la publicación de la 007, los controles de la 008 y los resultados de la 009 con el alcance operativo de la demo.
- [x] T15 / R01, R05–R07 · El verificador contrasta cifras con el proceso, las tareas 002 y 005 y el informe. Comprueba textos y cifras por diapositiva, además de los tiempos y gráficos. La coherencia del argumento se revisa por separado.

## Problema de negocio y alcance del piloto

- [x] T16 / R02–R04 · Reordenar las cinco diapositivas ejecutivas según el enunciado confirmado. Pasar de la priorización actual a las reglas, la solución, los resultados y el caso integrado.
- [x] T17 / R01, R05–R07 · Repetir los comandos de generación, verificación y renderización. Se comprobaron la ubicación de las reglas, las cifras y el alcance propuesto del piloto. Se mantuvieron 300 y 600 segundos, cuatro gráficos y navegación sin desbordamiento a 1280 × 720, 1440 × 900 y 1920 × 1080.

## Guion y demostración de Gradio

- [x] T18 / R02–R04 · Diferenciar la consulta reactiva del sondeo proactivo. Mostrar el caso histórico en la 03 y las capturas sintéticas en la 05. Separar el método de desarrollo con Codex (06) del grafo del agente de cobranza (12).
- [x] T19 / R04–R06 · Capturar en Gradio una consulta de saldo y un traslado autorizado. La prueba local confirmó la respuesta de 75.000 y el cierre del sondeo con envío deshabilitado. No usa OpenRouter ni realiza una derivación real.
- [x] T20 / R01, R05–R07 · Conciliar tiempos individuales, matriz de diciembre, ubicación de evidencias y contenido binario de las seis imágenes con sus archivos de origen.

### Reproducir las capturas

Desde la raíz, con los entornos uv de los servicios preparados y los puertos locales 18010 y 18011 disponibles, ejecutar el comando usado en este entorno.

```bash
LD_LIBRARY_PATH=/tmp/bancolombia-browser/libs/usr/lib/x86_64-linux-gnu NODE_PATH=/tmp/bancolombia-browser/node_modules CHROMIUM=/tmp/chromium bash specs/014-presentacion/capturar.sh
```

El lanzador usa el lote de prueba de la 008 y guarda las capturas en `docs/figuras/gradio-reactivo.png` y `docs/figuras/gradio-proactivo.png`. Solo hace falta si se renuevan las capturas. Para regenerar la presentación con las existentes, ejecutar los tres comandos de la sección de evidencia.

Resultado de la revisión final · Se reprodujo el mismo HTML en dos generaciones. Chromium verificó navegación y ampliación de los seis recursos en 1280 × 720, 1440 × 900 y 1920 × 1080 sin desbordamiento. El reparto planificado es de 300 y 600 segundos. La duración oral requiere ensayo.

## Diagramas y propuestas de evolución

- [x] T21 / R02–R04 · Separar los ciclos de gestión (04), el intercambio entre servicios (07) y las rutas del turno (12). Contrastar con proactive.py, flow.py, store.py y el adaptador MCP de conversational-agent.
- [x] T22 / R03–R05 · Resumir en la 14 las propuestas de la sección 8 del informe y la comparación prevista para el piloto. La selección de herramientas queda abierta.
- [x] T23 / R06–R07 · Comprobar cuatro SVG incrustados, sus etiquetas, ampliación y cierre. Comparar cada artículo HTML con la versión anterior. Cambió el contenido de 04, 07, 12 y 14.
