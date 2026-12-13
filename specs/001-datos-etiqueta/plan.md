# Plan — Feature 001: EDA

- T01–T10 ejecutadas. Ver [evidencia y pendientes](tasks.md).
- Alcance: [spec.md](spec.md).

## Diseño propuesto

- Enfoque: script local con funciones pequeñas y un informe generado desde resultados calculados.
- Código: `services/propensity/src/eda.py` como entrada; módulos en `src/` y pruebas por componente en `tests/` del servicio.
- Entradas: `data/raw/`, solo lectura; evitar contar el ZIP y su contenido como fuentes distintas.
- Salidas: `data/eda/`, con informe, evidencia agregada, tablas y gráficos HTML interactivos; excluidas de Git.
- Orden: estructura → calidad y relaciones → distribuciones y respuesta → tiempo → cobertura para el agente.
- Documentar hipótesis y pendientes; no trasladar automáticamente el EDA a decisiones de modelado.

## Tecnologías y dependencias

- Selección aprobada: tres dependencias de ejecución y pytest para desarrollo; funciones pequeñas.

| Herramienta | Versión validada | Uso |
| --- | --- | --- |
| [Python](https://www.python.org/downloads/release/python-31216/) | 3.12.16 | Ejecución |
| uv | 0.11.2, ya instalado | Entorno y bloqueo |
| [Pandas](https://pypi.org/project/pandas/) | 3.1.2 | Lectura, resúmenes, agrupaciones y cruces |
| [openpyxl](https://pypi.org/project/openpyxl/) | 3.1.5 | Lectura del diccionario Excel |
| [Plotly Express](https://pypi.org/project/plotly/) | 7.2.0, extra `express` | Gráficos interactivos desde resultados agregados |
| [pytest](https://pypi.org/project/pytest/) | 9.2.0, desarrollo | Pruebas sintéticas con fixtures y `assert` |

- Justificación: Pandas concentra el análisis tabular; openpyxl permite leer Excel y Plotly Express simplifica los gráficos.
- Leer columnas necesarias y usar bloques cuando haga falta; verificar conteos y duplicados entre bloques.
- Medir memoria durante el EDA; no asumir que cargar todas las tablas juntas es viable.
- Exportar gráficos a HTML autocontenido para consulta local, sin servidor.
- Python y dependencias instalados con uv; versiones fijadas en `.python-version`, `pyproject.toml` y `uv.lock` del servicio.
- Validación T02: CSV, agrupación, Excel y HTML con datos sintéticos; no acredita el EDA completo.
- Mantener código corto; separar archivos solo cuando ayude a entenderlo.

## Ejecución local

- Preparación desde la raíz con uv 0.11.2; el catálogo actualizado permite instalar Python 3.12.16:

```bash
uv python install 3.12.16 --python-downloads-json-url https://raw.githubusercontent.com/astral-sh/uv/main/crates/uv-python-managed/download-metadata.json
uv sync --locked --project services/propensity
```

- Ejecutar en orden desde la raíz. El modo `--check-env` verifica el entorno.

```bash
uv run --locked --project services/propensity python services/propensity/src/eda.py --inventory --input data/raw --output data/eda
uv run --locked --project services/propensity python services/propensity/src/eda.py --quality --input data/raw --output data/eda
uv run --locked --project services/propensity python services/propensity/src/eda.py --distributions --input data/raw --output data/eda
uv run --locked --project services/propensity python services/propensity/src/eda.py --findings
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
- La ejecución sin un modo explícito termina con código 2.
- Parada: finalización del proceso o interrupción desde la terminal.
- Puertos, ejecución conjunta y dependencias de arranque: no aplican al EDA por lotes.
- Registrar comando, versiones y huellas de fuentes; declarar muestreo y semilla si se utilizan.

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

## Operación

- Despliegue: no aplica; revisión local sin otros servicios.
- Registro: fuentes procesadas, verificaciones y errores; sin registros individuales en documentación versionada.
- Fallos: informar comprobaciones incompletas y conservar originales; no presentar un informe parcial como completo.

## Decisiones pendientes

- Acordar la etiqueta, la fecha de disponibilidad, los marcadores y el tratamiento de claves repetidas.
- R01 registra memoria del DataFrame por bloque; R02 también mide el pico RSS del proceso en Linux.
- Cerrar preguntas de negocio con evidencia del EDA; no anticipar modelos, umbrales ni reglas.
