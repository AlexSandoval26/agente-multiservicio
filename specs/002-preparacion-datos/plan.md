# Plan — Feature 002

La [especificación](spec.md) cubre dos etapas del modelo de propensión.

- R01–R07. Preparación aprobada y [completada](tasks.md).
- R08–R12. [Validación estadística](#validación-estadística-de-variables) aprobada y [completada](tasks.md#validación-estadística).

Se reutilizan Python, Pandas y uv de `services/propensity/`. El código y las pruebas se agrupan por [función](../../docs/experimentacion.md#código-y-pruebas). Los comandos permanecen en `src/` y las versiones en la raíz del servicio.

## Diseño y contratos

- Leer de `data/raw/` un CSV por patrón, `*_trtest.csv`, `*_oot.csv`, `*maestra_cuotas_pagos_mes_hist*.csv` y `sample_submission.csv`. Solo usar el ID de la plantilla.
- Conservar identificadores como texto. Formar el ID de enero en el [orden verificado](../../docs/recomendaciones.md). Reservar ID y periodo para trazabilidad.
- Leer el histórico por bloques. Localizar cliente y obligación actual por mes. Si una clave histórica se repite, omitir ese mes para esa clave en todas las ventanas. Evitar sumar importes ambiguos.
- Para el mes objetivo M usar los seis meses calendario anteriores. Tomar cuota del corte y pago total si sus fechas son válidas y no posteriores al corte. Admitir cero sin fechas cuando ambas estén ausentes. Conservar la cuota aunque se descarte el pago.
- Mantener vacíos los valores desconocidos. Dividir únicamente por cuota positiva. Calcular promedios y frecuencia de pagos positivos sobre pagos observados. No ajustar imputaciones ni codificaciones.
- Usar la partición experimental de [recomendaciones](../../docs/recomendaciones.md). Entrenamiento de agosto a octubre, validación en noviembre y evaluación en diciembre de 2023. Reservar enero de 2024 para inferencia.

## Variables de cada mes M

- Cuota, pago y pago relativo en M−1.
- Cambio de cuota entre M−2 y M−1. Cambio de pago entre M−3 y M−1. Restar el valor más antiguo del más reciente.
- Para tres y seis meses, contar meses con pago observado, incluido el cero. Calcular pago medio, frecuencia de pagos positivos y cuota media con los valores disponibles de cada variable.
- Meses desde el pago positivo más reciente observado en los seis meses previos. Dejar vacío si no se observó ninguno.

## Ejecución local

Desde la raíz, con los CSV extraídos y el [entorno del EDA](../001-datos-etiqueta/plan.md), ejecutar

```bash
uv run --locked --project services/propensity python services/propensity/src/prepare.py
uv run --locked --project services/propensity pytest services/propensity/tests -q
```

- Proceso por lotes independiente. Termina al escribir los resultados, sin puertos ni otros servicios. Puede ejecutarse después del EDA sin leer sus informes.
- `--input` y `--output` permiten cambiar los directorios. Salida local fuera de Git en `data/prepared/<version>/` con `train.csv`, `validation.csv`, `test.csv`, `oot.csv` y `manifest.json`.
- Fijar en cada experimento la versión impresa. Para verificarla sin recalcular, sustituir `<version>` por ese identificador.

```bash
uv run --locked --project services/propensity python services/propensity/src/prepare.py --verify 'data/prepared/<version>'
uv run --locked --project services/propensity python services/propensity/tests/preparation/check_prepared.py 'data/prepared/<version>'
```

El primer comando comprueba la versión y los cuatro CSV. El segundo concilia las fuentes originales, claves, respuestas, periodos y orden de enero. Solo el segundo necesita `data/raw/`.

## Validación y operación

- R01–R02. Probar claves inválidas, originales distintas e históricos repetidos entre bloques.
- R03–R04. Verificar ventanas, meses ausentes, cambios de año, fechas posteriores, cuota cero y aislamiento de la respuesta.
- R05–R06. Conciliar meses y etiquetas. Probar una plantilla desordenada y otra incompatible.
- R07. Identificar la versión con el SHA-256 del manifiesto sin su propio identificador. Incluir fuentes, código, entorno, predictores, particiones, distribución de etiquetas, calidad y huellas de los CSV.
- Publicar el directorio completo al finalizar. Si la versión existe, verificar y reutilizar sin escribir en ella. Ante una discrepancia, detenerse y regenerar en otra salida.
- Repetir con otro tamaño de bloque y comparar versiones y huellas. Probar cambios de entrada, corrupción de archivos y fallos antes de publicar.

## Decisiones pendientes

El corte mensual aproxima la disponibilidad. Confirmar fechas de publicación y retraso de etiquetas antes de usar estas particiones para medir rendimiento. Conservar fuera las probabilidades históricas sin procedencia temporal verificada.

## Validación estadística de variables

Comparar las 14 variables antes de entrenar. Distinguir los cambios de población de los cambios en la relación con `var_rpta_alt`.

### Datos y corte temporal

- Verificar el manifiesto, las huellas y el esquema de la [versión preparada](tasks.md). Detenerse ante discrepancias. Usar solo `predictors` como variables.
- Contar una observación por clave técnica y mes. Informar filas y clientes distintos. Un cliente puede tener varias obligaciones o meses. Presentar asociaciones descriptivas sin asumir independencia ni extrapolar a otros años.

| Partición | Análisis | Límite |
| --- | --- | --- |
| Agosto–octubre de 2023 | Entrenamiento conjunto y por mes | Única fuente para definir intervalos, referencias y redundancia. |
| Noviembre de 2023 | Contraste con entrenamiento y con octubre | Mantener los intervalos y mostrar los resultados por separado. |
| Diciembre de 2023 | Solo comprobación de integridad del archivo | Excluir sus filas de cálculos, recomendaciones y gráficos. |
| Enero de 2024 | Distribuciones y estabilidad frente a entrenamiento en una sección aparte | Calcular después de fijar las recomendaciones. Sin etiqueta ni comparación con diciembre. |

### R08 · Variación y frecuencia mensual

- Sobre valores observados calcular mínimo, cuartiles, máximo, rango intercuartílico, varianza y desviación estándar poblacionales. Contar valores distintos y distinguir una constante de una columna vacía. Conservar los extremos.
- Separar siempre ceros y faltantes. Para meses observados, antigüedad y frecuencias de pago mostrar cada valor distinto de entrenamiento y agrupar los nuevos en «otros».
- Para montos, cambios y razones usar deciles de entrenamiento sobre los valores no nulos y distintos de cero. Unificar cortes repetidos, incluir el límite derecho y extender los extremos para cubrir valores futuros. Si el valor observado es único, distinguirlo de los nuevos.
- Guardar los cortes y los conteos. Dividir cada frecuencia por el total mensual, incluidos los faltantes. Conciliar los totales antes de graficar.

### R09 · Estabilidad de la distribución

- Comparar cada mes con el entrenamiento agrupado y cada par de meses consecutivos de agosto a noviembre. Identificar los meses que forman parte de su propia referencia. El contraste de noviembre queda fuera de esa referencia.
- Calcular el [PSI](https://link.springer.com/article/10.1007/s10479-025-07024-6) como `Σ (p − q) ln(p/q)`, con proporciones de referencia y del mes. Mostrar qué intervalos explican el cambio.
- Si un intervalo está vacío en ambos grupos, omitir su contribución. Si solo está vacío en uno, señalar PSI infinito e identificar el intervalo. Evitar añadir observaciones ficticias.
- Calcular la [divergencia de Jensen-Shannon](https://docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.distance.jensenshannon.html) en bits como el promedio de las dos divergencias KL respecto de la distribución media, sin raíz cuadrada. Omitir términos de masa cero.

### R10 · Relación con la respuesta

- En entrenamiento conjunto y en cada mes de agosto a noviembre, mostrar conteos de ambas clases y tasa de etiqueta 1 global y por intervalo. Usar como denominador las filas etiquetadas del grupo correspondiente.
- Con pares observados calcular la correlación punto-biserial mediante Pearson con la etiqueta binaria y Spearman mediante rangos medios para empates. Informar cuántas filas se excluyeron.
- Con la tabla de intervalo y clase, incluidos los faltantes, calcular información mutua empírica en bits. Señalar que mide la asociación tras agrupar los valores.
- Para [WoE e IV](https://support.sas.com/documentation/cdl/en/prochp/67530/HTML/default/prochp_hpbin_details03.htm) usar proporciones por intervalo dentro de cada clase. Fijar el signo con `WoE = ln(p₁/p₀)` y calcular `IV = Σ (p₁ − p₀) WoE`.
- Ante una sola clase, marcar la asociación como no evaluable. Si un intervalo contiene solo una clase, indicar la separación y el valor infinito de WoE e IV. Excluir IV no finitos de la clasificación y explicar la causa.
- Comparar por mes el IV, los signos y magnitudes de las correlaciones y las tasas por intervalo frente a la tasa global. Mostrar el peso de los faltantes por separado. Conservar la interpretación de etiqueta histórica.

### R11 · Redundancia en entrenamiento

- Calcular matrices de Pearson y Spearman con el número de pares observados por celda. Identificar constantes y dependencias exactas.
- Estimar el [VIF](https://online.stat.psu.edu/stat462/node/180/) de cada predictor como `1/(1 − R²)` al regresarlo sobre los demás con intercepto. Usar una muestra común de filas completas para las columnas no constantes. Informar la cobertura y las columnas omitidas.
- Distinguir dependencia lineal exacta, falta de variación y muestra insuficiente. Si el cálculo es inviable, explicar el motivo sin imputar ni descartar variables del conjunto original.

### R12 · Informe y recomendaciones

- Generar el HTML interactivo desde resultados agregados. Incluir resumen, distribuciones superpuestas, evolución de percentiles, mapas de estabilidad, matrices de correlación, curvas de respuesta y clasificación por IV de entrenamiento con contraste en noviembre.
- Vincular cada recomendación con sus métricas, periodo, población y limitaciones. Aplicar estos criterios sin umbrales automáticos.

| Recomendación | Evidencia para sustentarla |
| --- | --- |
| Conservar para experimentar | Variación observable y patrón de respuesta que se mantiene en noviembre, incluso si es no lineal. |
| Revisar o transformar | Señales contradictorias, cambios de distribución o cobertura, resultados indefinidos o evidencia insuficiente. |
| Considerar para exclusión | Ausencia de variación confirmada en entrenamiento y validación, o redundancia exacta con otra variable de igual o mejor cobertura y estabilidad. |

En entrenamiento se eligen los intervalos observados con menor y mayor tasa de etiqueta 1, excluyendo faltantes. Se contrasta el orden de esas dos tasas en cada mes. Es un diagnóstico parcial de la curva y puede ser sensible a grupos pequeños.

- Revisar si el contraste desaparece o se invierte, cambia el signo de alguna correlación, falta soporte común o una métrica de asociación o VIF es inviable.
- Considerar para exclusión únicamente constantes idénticas sin faltantes y copias exactas confirmadas en ambas particiones. En copias idénticas, conservar como referencia la primera del manifiesto.
- Revisar en conjunto las variables con información compartida. La matriz orienta experimentos posteriores sin cambiar los CSV ni atribuir mejoras de F1.

### Ejecución y comprobaciones

Proceso local por lotes, sin puertos ni servicios adicionales. Usar Pandas, Plotly y NumPy disponibles en el entorno de uv. Desde la raíz, sustituir `<version>` por el [identificador validado](tasks.md).

```bash
uv run --locked --project services/propensity python services/propensity/src/validate_features.py --dataset 'data/prepared/<version>'
uv run --locked --project services/propensity pytest services/propensity/tests -q -W error
node services/propensity/tests/validation/check_validation.cjs 'reports/002-validacion/<version>/report.html'
```

- Guardar `metrics.json` y `report.html` fuera de Git en `reports/002-validacion/<version>/`. Incluir configuración, huellas del código y entorno, conteos y estados de cálculo. Representar resultados no finitos con valor nulo y motivo explícito. Omitir identificadores individuales.
- **R08–R09.** Probar ceros, faltantes, empates y valores nuevos. Verificar totales, divergencia cero ante distribuciones iguales y el caso de intervalos sin soporte común.
- **R10–R11.** Comprobar resultados conocidos con tablas sintéticas de independencia, asociación inversa, separación, una sola clase, constantes y columnas duplicadas.
- **R12.** Repetir y comparar métricas. Comprobar que alterar enero en una copia sintética conserva las recomendaciones y que el análisis estadístico nunca carga diciembre. Conciliar gráficos y matriz con el JSON y verificar la interacción en navegador.
- Publicar solo resultados completos. Ante fallos, conservar el informe anterior y comunicar el motivo en consola. Repetir con `--output` en otro directorio para comparar ambos archivos mediante `cmp`.
- La prueba de navegador usa Playwright y Chromium externos, como el EDA. Admite `REPORT_PLAYWRIGHT_MODULE`, `PLAYWRIGHT_BROWSERS_PATH` y `REPORT_BROWSER_LIB_DIR` para instalaciones fuera de las rutas predeterminadas.
