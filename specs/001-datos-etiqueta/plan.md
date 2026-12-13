# Plan — Feature 001: EDA

- Estado: revisado; T01–T03 completadas, resto del EDA pendiente.
- Alcance: [spec.md](spec.md).

## Diseño propuesto

- Enfoque: script local con funciones pequeñas y un informe generado desde resultados calculados.
- Código: `services/propensity/eda.py` como entrada; inventario separado en `inventory.py`.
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

- Inventario R01 disponible; `--check-env` verifica el entorno y `--help` muestra la ayuda:

```bash
uv run --locked --project services/propensity python services/propensity/eda.py --inventory --input data/raw --output data/eda
uv run --locked --project services/propensity pytest services/propensity -q
```

- R01 genera `inventory.json` y `inventory.md` sin valores individuales; SHA-256 de fuentes, código y bloqueo en el JSON.
- Tipos observados: inferencia de Pandas por bloques; las diferencias de familia quedan por revisar.
- La ejecución sin un modo explícito termina con código 2; T04–T10 siguen pendientes.
- Parada: finalización del proceso o interrupción desde la terminal.
- Puertos, ejecución conjunta y dependencias de arranque: no aplican al EDA por lotes.
- Registrar comando, versiones y huellas de fuentes; declarar muestreo y semilla si se utilizan.

## Validación

- R01: comparar encabezados y tipos observados con el diccionario.
- R02: calcular faltantes y duplicados; verificar cardinalidad y cobertura antes de unir tablas.
- R03: comprobar totales de frecuencias y resúmenes; generar gráficos desde esas mismas salidas.
- R04: contrastar dominio, balance y cruces de la respuesta; preservar su valor original.
- R05: validar formatos de fecha, cobertura y evolución; separar fecha observada de disponibilidad confirmada.
- R06: contrastar campos y documentación con las necesidades de producto; registrar ausencias y ambigüedades.
- Casos sintéticos: faltantes, duplicados, uniones que multiplican filas y límites entre meses.
- Toda conclusión debe referenciar el código y su salida; no presentar inspecciones manuales como resultados.

## Operación

- Despliegue: no aplica; revisión local sin otros servicios.
- Registro: fuentes procesadas, verificaciones y errores; sin registros individuales en documentación versionada.
- Fallos: informar comprobaciones incompletas y conservar originales; no presentar un informe parcial como completo.

## Decisiones pendientes

- Implementar T04–T10; R01 registra memoria del DataFrame por bloque, no el pico de RAM del proceso.
- Cerrar preguntas de negocio con evidencia del EDA; no anticipar modelos, umbrales ni reglas.
