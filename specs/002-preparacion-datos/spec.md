# Feature 002 — Preparación de datos e ingeniería de variables

- Preparación completada (R01–R07). [Plan aprobado](plan.md) y [evidencia de la versión validada](tasks.md).
- Validación estadística completada (R08–R12). [Resultados y limitaciones](tasks.md#validación-estadística).

## Objetivo y alcance

Preparar una fila por obligación y mes de gestión con el mismo cálculo histórico en desarrollo y en enero. Conservar la población del EDA y evaluar qué variables conviene usar antes de entrenar.

Quedan fuera la eliminación automática de variables, el ajuste de transformaciones para el modelo, el entrenamiento, el umbral, las predicciones y el agente.

## Entradas y salidas

- CSV de desarrollo, enero, cuotas y pagos, y plantilla de ID.
- Una versión local de los datos reutilizable entre experimentos. Incluye cuatro CSV y un manifiesto con procedencia, calidad y huellas SHA-256.
- Horizonte de un mes. Clave técnica de cliente, obligación original, obligación actual y mes.
- Referencia experimental con `var_rpta_alt` original. Su interpretación como aceptación sigue pendiente.

## Preparación de datos · Completada

| Requisito | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| R01 · Población | Filas originales | Se valida la base | Cada clave ampliada es única y completa. Se conserva toda etiqueta binaria y se detiene la ejecución ante datos inválidos. |
| R02 · Cruces | Historial con posibles repeticiones | Se incorpora cada mes | Se conservan las filas objetivo y se contabilizan las claves históricas ambiguas. |
| R03 · Variables | Cuotas y pagos previos | Se calculan ventanas de uno, tres y seis meses | Se obtienen montos, cambios, frecuencia y antigüedad del pago observado. |
| R04 · Corte | Faltantes y eventos fuera de corte | Se calcula un mes | Se distingue cero de ausencia, se descartan pagos no verificables y se excluyen datos del mes objetivo y posteriores. |
| R05 · Particiones | Agosto a diciembre de 2023 | Se separa el desarrollo | Los periodos son sucesivos, sin solapamientos ni pérdidas. |
| R06 · Enero | Base sin etiqueta y plantilla | Se aplica el mismo cálculo | Hay una fila por ID en orden de plantilla, con idénticos predictores y sin etiqueta. |
| R07 · Versionamiento | Mismas fuentes, código y entorno | Se repite el proceso | Coinciden versión y huellas. Cambiar los datos genera otra versión. Un archivo alterado se detecta sin sobrescribir la versión existente. |

## Validación estadística de variables · Completada

Verificar la integridad y el esquema de la versión preparada. Evaluar los 14 predictores del manifiesto sin modificar las particiones. Reservar el ID y el periodo para trazabilidad y agrupación.

- **Entrenamiento, agosto a octubre de 2023.** Definir intervalos y referencias, analizar redundancia y formular recomendaciones iniciales.
- **Validación, noviembre de 2023.** Contrastar la estabilidad y la asociación con la respuesta usando las definiciones de entrenamiento.
- **Prueba, diciembre de 2023.** Reservar para la evaluación final. Excluir de análisis, gráficos y selección de variables.
- **Enero de 2024.** Mostrar su distribución por separado. No usarla para seleccionar variables.

| Requisito | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| R08 · Variación y frecuencia | Cada predictor por mes | Se resume su distribución | Se muestran varianza, desviación estándar, percentiles, rango intercuartílico, valores distintos, extremos y constantes. Las frecuencias absolutas y relativas distinguen ceros y faltantes y concilian con el total mensual. |
| R09 · Estabilidad poblacional | Una referencia de entrenamiento | Se comparan distribuciones mensuales | Se informan el índice de estabilidad poblacional (PSI) y la divergencia de Jensen-Shannon con intervalos comunes y referencia explícita. |
| R10 · Asociación con la respuesta | Entrenamiento y validación | Se contrasta cada predictor con la etiqueta | Se calculan correlaciones punto-biserial y de Spearman, información mutua, peso de evidencia (WoE) y valor informativo (IV). Se comparan por mes las correlaciones, el IV y las tasas de etiqueta 1 por intervalo y globales, con sus conteos. |
| R11 · Redundancia | Predictores de entrenamiento | Se evalúa su dependencia | Se presentan la matriz de correlaciones y el factor de inflación de la varianza (VIF). Se explica cualquier dependencia exacta o cálculo inviable. |
| R12 · Informe y recomendaciones | Resultados agregados | Se consulta el HTML interactivo | El resumen enlaza distribuciones superpuestas, evolución de percentiles, mapas de estabilidad, correlaciones, curvas de respuesta y clasificación por capacidad discriminante. La matriz justifica cada recomendación con evidencia y limitaciones. |

La matriz distinguirá entre conservar, revisar o transformar y considerar para exclusión. Ninguna exclusión se decidirá por una sola métrica.

## Evaluación y pendientes

- Comparar claves, etiquetas, filas y periodos contra los CSV originales. Verificar cálculos con casos sintéticos.
- Conciliar el informe con resultados agregados reproducibles por versión, variable, población, mes y número de observaciones. Omitir identificadores individuales.
- Probar distribuciones idénticas y desplazadas, constantes, faltantes, intervalos vacíos, una sola clase y redundancia. Explicar las métricas indefinidas sin sustituirlas por cero.
- Verificar que diciembre queda excluido y que cambiar enero no altera las recomendaciones.
- Documentar los límites de interpretar asociaciones con pocos meses y varias filas por cliente.
- El [plan técnico](plan.md#validación-estadística-de-variables) documenta referencias, intervalos, estimadores y criterios de revisión. No se fijaron umbrales automáticos.
- Confirmar unidad de negocio, interés sin aceptación, oferta desconocida, publicación de históricos y maduración de etiquetas antes de evaluar el modelo.
- El F1 y su mínimo quedan para el incremento de modelado.
