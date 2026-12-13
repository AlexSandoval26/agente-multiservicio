# Plan de ejecución · EDA

Ejecutar desde la raíz en Linux con uv 0.11.2. Las versiones están fijadas en `services/propensity/`. El análisis recorre los archivos completos por bloques y conserva los originales.

## Preparar el entorno

- Preparación desde la raíz con uv 0.11.2; el catálogo actualizado permite instalar Python 3.12.16:

```bash
uv python install 3.12.16 --python-downloads-json-url https://raw.githubusercontent.com/astral-sh/uv/main/crates/uv-python-managed/download-metadata.json
uv sync --locked --project services/propensity
uv run --locked --project services/propensity python services/propensity/src/eda.py --check-env
```

## Ejecutar el EDA completo

Colocar los CSV y el diccionario en `data/raw/`. Ejecutar en orden. Los informes se generan en `reports/001-eda/` y los escenarios de población se imprimen en consola.

```bash
uv run --locked --project services/propensity python services/propensity/src/eda.py --inventory
uv run --locked --project services/propensity python services/propensity/src/eda.py --quality
uv run --locked --project services/propensity python services/propensity/src/eda.py --distributions
uv run --locked --project services/propensity python services/propensity/src/eda.py --findings
uv run --locked --project services/propensity python services/propensity/src/population.py
uv run --locked --project services/propensity pytest services/propensity/tests -q
```

## Repetir una ejecución

Desde la raíz, elegir el modo de la tabla. Por ejemplo, para regenerar solo el HTML con las estadísticas guardadas, ejecutar

```bash
uv run --locked --project services/propensity python services/propensity/src/eda.py --render-html
```

| Modo | Entrada | Subcarpeta | Archivos |
| --- | --- | --- | --- |
| `--inventory` | CSV y diccionario | `01-inventario` | `inventory.json` e `inventory.md` |
| `--quality` | CSV y diccionario | `02-calidad` | `quality.json` y `quality.md` |
| `--distributions` | CSV y diccionario | `03-distribuciones` | `distributions.json` y `distributions.html` |
| `--render-html` | `distributions.json` y diccionario original para las descripciones | `03-distribuciones` | `distributions.html` |
| `--findings` | Originales y los tres JSON anteriores | `04-hallazgos` | `findings.json` y `findings.md` |

- Para repetir un análisis anterior, consultar `reproduce_command` en su JSON. Comparar las huellas de fuentes y código y usar el mismo `uv.lock`.
- La ejecución reemplaza las salidas de la etapa. Para conservarlas, añadir `--output reports/001-eda-replica` a los comandos de `eda.py`. Usar la misma raíz para todas las etapas. Las subcarpetas se crean automáticamente.
- Si cambian los datos, repetir el EDA completo. Para repetir solo los escenarios y la conciliación OOT, ejecutar el comando de `population.py` con los informes de `reports/001-eda/` actualizados.

## Criterios de análisis

- Estadísticas numéricas float64 sobre valores finitos; vacíos, marcadores, no convertibles y no finitos se cuentan aparte.
- Cuartiles lineales y extremos con 1,5×IQR, sin eliminar valores; criterio exploratorio de [NIST](https://www.itl.nist.gov/div898/handbook/eda/section3/boxplot.htm).
- Histogramas con regla de Sturges; veinte categorías principales y resto agrupado solo en gráficos, con frecuencias completas en JSON.
- Identificadores, fechas y campos de respuesta excluidos de R03; sus nombres y razones quedan en el informe.
- Los hashes de filas solo seleccionan posibles duplicados; se confirma igualdad de todas sus columnas en una segunda lectura.
- Claves mensuales candidatas con identificadores como texto; cruces del mismo mes y mes previo son diagnósticos, no decisiones de modelado.
- Tipos observados: inferencia de Pandas por bloques; las diferencias de familia quedan por revisar.

## Validación

Las pruebas de Python usan datos sintéticos. Para ejecutar un archivo o un caso individual desde la raíz, usar

```bash
uv run --locked --project services/propensity pytest services/propensity/tests/exploration/test_population.py -q
uv run --locked --project services/propensity pytest services/propensity/tests/shared/test_schema.py::test_submission_uses_keys_instead_of_row_order -q
```

- R01: comparar encabezados y tipos observados con el diccionario.
- R02: calcular faltantes y duplicados; verificar cardinalidad y cobertura antes de unir tablas.
- R03: comprobar totales de frecuencias y resúmenes; generar gráficos desde esas mismas salidas.
- HTML: comprobar en navegador fuentes, tablas, gráficos, controles y tamaño; contar elementos estáticos no acredita el renderizado.
- R04 cruza la respuesta original por tipo, mes, producto, rango de mora, número de opciones y aplicación. El porcentaje de 1 usa solo etiquetas binarias.
- R05 valida meses y fechas diarias. Admite el sufijo `.0` en fechas de pago y compara el mes del evento con el de corte.
- R06 contrasta campos documentados y busca términos en nombres y descripciones. Las coincidencias requieren validación de negocio.
- `--findings` necesita los tres JSON previos. Verifica fuentes y filas antes de generar el informe breve y su evidencia.
- Casos sintéticos: faltantes, duplicados, uniones que multiplican filas y límites entre meses.
- Toda conclusión debe referenciar el código y su salida; no presentar inspecciones manuales como resultados.

Para comprobar el HTML y generar `html-validation.json`, usar Node.js con Playwright externo y Chromium instalados. El HTML y el JSON de distribuciones deben estar juntos.

```bash
node services/propensity/tests/exploration/check_report.cjs reports/001-eda/03-distribuciones/distributions.html
```

Consultar [evidencia y límites](tasks.md) antes de utilizar los resultados.
