# Plan de ejecución · EDA

Ejecutar desde la raíz en Linux con uv 0.11.2. Las versiones están fijadas en `services/propensity/`. El análisis recorre los archivos completos por bloques y conserva los originales.

## Ejecución local

- Preparación desde la raíz con uv 0.11.2; el catálogo actualizado permite instalar Python 3.12.16:

```bash
uv python install 3.12.16 --python-downloads-json-url https://raw.githubusercontent.com/astral-sh/uv/main/crates/uv-python-managed/download-metadata.json
uv sync --locked --project services/propensity
uv run --locked --project services/propensity python services/propensity/src/eda.py --check-env
```

Colocar los CSV y el diccionario en `data/raw/`. Ejecutar en orden. Los informes se generan en `data/eda/` y los escenarios de población se imprimen en consola.

```bash
uv run --locked --project services/propensity python services/propensity/src/eda.py --inventory
uv run --locked --project services/propensity python services/propensity/src/eda.py --quality
uv run --locked --project services/propensity python services/propensity/src/eda.py --distributions
uv run --locked --project services/propensity python services/propensity/src/eda.py --findings
uv run --locked --project services/propensity python services/propensity/src/population.py
uv run --locked --project services/propensity pytest services/propensity/tests -q
```

- R01 genera `inventory.json` y `inventory.md` sin valores individuales; SHA-256 de fuentes, código y bloqueo en el JSON.
- R02 genera `quality.json` y `quality.md`: vacíos, marcadores candidatos de nulo, representación numérica, duplicados globales y cruces.
- R03 genera `distributions.json` con estadísticas completas y `distributions.html` para consulta.
- El HTML presenta todas las fuentes en secciones plegables, con tablas resumen, exclusiones y botones de expandir/contraer.
- `--render-html` reutiliza el JSON y consulta el diccionario original sin leer CSV ni recalcular estadísticas.
- Estadísticas numéricas float64 sobre valores finitos; vacíos, marcadores, no convertibles y no finitos se cuentan aparte.
- Cuartiles lineales y extremos con 1,5×IQR, sin eliminar valores; criterio exploratorio de [NIST](https://www.itl.nist.gov/div898/handbook/eda/section3/boxplot.htm).
- Histogramas con regla de Sturges; veinte categorías principales y resto agrupado solo en gráficos, con frecuencias completas en JSON.
- Identificadores, fechas y campos de respuesta excluidos de R03; sus nombres y razones quedan en el informe.
- Los hashes de filas solo seleccionan posibles duplicados; se confirma igualdad de todas sus columnas en una segunda lectura.
- Claves mensuales candidatas con identificadores como texto; cruces del mismo mes y mes previo son diagnósticos, no decisiones de modelado.
- Tipos observados: inferencia de Pandas por bloques; las diferencias de familia quedan por revisar.
## Validación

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

La validación opcional en Chromium requiere Playwright externo y su navegador instalado.

```bash
node services/propensity/tests/distributions/check_report.cjs data/eda/distributions.html
```

Consultar [evidencia y límites](tasks.md) antes de utilizar los resultados.
