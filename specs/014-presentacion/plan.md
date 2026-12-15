# Plan — Feature 014 · Presentación final HTML

- Estado · Plan aprobado.
- Especificación · [spec.md](spec.md).

## Diseño propuesto

- Generar una sola página HTML autónoma desde Python.
- Incrustar CSS, JavaScript y los cuatro gráficos existentes como datos base64.
- Mantener 14 artículos de diapositiva y una navegación sin recursos externos.
- Mostrar el bloque directivo primero y marcarlo visualmente.
- Conservar el temporizador de 15 minutos y el tiempo planificado por diapositiva.

## Contenido

| Bloque | Diapositivas | Tiempo |
| --- | --- | --- |
| Directivo | 1–5 | 300 s |
| Técnico | 6–14 | 600 s |

El bloque directivo usa tres respuestas constantes:

- Qué se hizo.
- Por qué se hizo.
- Para qué sirve.

El bloque técnico desarrolla arquitectura, datos, preparación, experimentación, algoritmo, variables, evaluación, agente, demo, operación y límites.

## Tecnologías y ejecución local

- Python estándar para generar el HTML.
- CSS y JavaScript incrustados para navegación y temporizador.
- Node y Playwright Core para renderizar en Chromium.
- Reutilizar el entorno local de Chromium usado por la 012.
- No añadir dependencias ni servicios.

## Generación y validación

1. Ejecutar `generar.py`.
2. Escribir `docs/presentacion.html`.
3. Ejecutar `verificar.py`.
4. Abrir el HTML con `render.cjs` y comprobar navegación y maquetación.

La verificación comprobará:

- 14 diapositivas.
- Duraciones que suman 900 segundos.
- Bloques directivo y técnico.
- Gráficos requeridos.
- Cifras y frases esenciales.
- Ausencia de URLs externas.
- HTML incrustado y navegación funcional.

## Operación

- El HTML final queda versionado en `docs/presentacion.html`.
- El generador y las verificaciones quedan versionados.
- Ante una discrepancia, corregir la fuente o el contenido y regenerar.
- No publicar datos personales ni credenciales.


## Revisión narrativa aprobada

- Seguir una gestión de tres obligaciones desde la prioridad hasta el traslado simulado. Vincular cada decisión con su motivo, resultado y consecuencia.
- Recorrer arquitectura, calidad de datos, estabilidad, variables, selección, prueba y publicación, acciones del agente, evaluación y decisión de piloto.
- Mantener los tiempos por bloque. Contrastar las cifras con la documentación y comprobar que la evidencia aparece en la diapositiva correspondiente.

## Ajuste aprobado del problema de negocio

- Abrir con la priorización por exposición y probabilidad de pago. Presentar la propensión del mes siguiente como señal adicional propuesta por obligación.
- Distinguir opciones preaprobadas y acuerdos de pago. Explicar la solución y sus resultados antes del caso de las tres obligaciones.
- Cerrar con una propuesta para comparar ambas formas de priorización. La demo histórica no mide el impacto en cartera.

## Guion aprobado para la sustentación

- 01–05 · Problema, valor para el gestor, señal analítica, modalidades de conversación y demostración de Gradio. Un minuto por diapositiva.
- 06–07 · Desarrollo con Codex bajo revisión humana y arquitectura. Un minuto por diapositiva.
- 08–12 · Preparación, variables, selección, MLOps y política del agente. 75 segundos por diapositiva.
- 13–14 · AgentOps y decisión de piloto. 60 y 45 segundos.
- Las capturas proceden del lote sintético local. Distinguirlas del caso histórico, de la evaluación de proveedores y de los beneficios que se medirían en un piloto.
