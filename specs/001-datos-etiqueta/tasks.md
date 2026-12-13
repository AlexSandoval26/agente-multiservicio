# Tareas — Feature 001: EDA

- Estado: en curso; [plan](plan.md) revisado, R01–R03 validados.
- T01–T05 completadas; pendientes T06–T10.

## Trabajo

- [x] T01 — Revisar herramientas, versiones y comando; R01–R06; evidencia: plan actualizado.
- [x] T02 — Preparar entorno uv y entrada del script; R01–R06; evidencia: manifiesto, bloqueo y comando reproducible.
- [x] T03 — Implementar inventario y contraste con diccionario; R01; evidencia: estructuras y diferencias.
- [x] T04 — Implementar calidad y relaciones; R02; evidencia: faltantes, duplicados y cardinalidad de cruces.
- [x] T05 — Implementar distribuciones y gráficos; R03; evidencia: resúmenes y frecuencias.
- [ ] T06 — Implementar exploración de la respuesta y asociaciones; R04; evidencia: balance, cruces y ambigüedades.
- [ ] T07 — Implementar exploración temporal; R05; evidencia: cobertura, evolución y riesgos por verificar.
- [ ] T08 — Implementar contraste de información para el agente; R06; evidencia: cobertura y vacíos documentados.
- [ ] T09 — Validar cálculos con casos sintéticos y ejecutar el EDA; R01–R06; evidencia: comando, versiones, huellas y resultados.
- [ ] T10 — Generar informe breve y registrar el cierre en `docs/process.md`; R01–R06; evidencia: hallazgos trazables y pendientes.

## Evidencia

- Comandos vigentes ajustados a `src/`; los JSON conservan las invocaciones y huellas de sus ejecuciones originales.
- Estructura validada con 16 pruebas y una ejecución sintética del CLI; las huellas resuelven `src/` y `uv.lock` en la raíz del servicio.
- T01 / R01–R06: selección aprobada por el usuario y documentada en el plan.
- T02 / R01–R06: `uv sync --project services/propensity` completado; manifiesto y bloqueo en el servicio.
- Verificación: `uv run --locked --project services/propensity python services/propensity/src/eda.py --check-env`.
- Resultado: Python 3.12.16, Pandas 3.1.2, openpyxl 3.1.5 y Plotly 7.2.0; comprobaciones sintéticas correctas.
- Comprobación del bloqueo: `uv sync --locked --check --project services/propensity`; sin cambios necesarios.
- Ayuda disponible; ejecutar sin un modo explícito termina con código 2.
- Evidencia local: `data/eda/environment.json`; código de verificación en `services/propensity/src/eda.py`.
- T03 / R01: `uv run --locked --project services/propensity python services/propensity/src/eda.py --inventory --input data/raw --output data/eda`.
- Resultado: 6 CSV y 4 hojas; 5 tablas asociadas por nombre y 6 columnas con familias de tipo por revisar.
- Evidencia: `data/eda/inventory.json` y `inventory.md`; fuentes y código comprobados contra sus SHA-256.
- `sample_submission.csv` sin hoja asignable por nombre; su validación numérica contra diccionario no aplica.
- T04 / R02: `uv run --locked --project services/propensity python services/propensity/src/eda.py --quality --input data/raw --output data/eda`.
- Resultado: 6 CSV, sin duplicados completos; 4 fuentes con claves candidatas repetidas y 3 de 12 cruces con filas adicionales.
- Pendientes de interpretación: textos candidatos de nulo y representaciones numéricas en `porc_pago`; no se aplicó limpieza ni deduplicación.
- Evidencia: `data/eda/quality.json` y `quality.md`; fuentes y código con SHA-256, conteos conciliados con R01.
- T05 / R03: `uv run --locked --project services/propensity python services/propensity/src/eda.py --distributions --input data/raw --output data/eda`.
- Resultado: 37 variables numéricas, 49 categóricas y 86 gráficos; extremos IQR conservados en estadísticas e histogramas.
- Evidencia en `data/eda/distributions.json` y `distributions.html`. Conteos conciliados por variable.
- Verificación: clases numéricas suman las filas; frecuencias y barras conservan totales; HTML sin scripts externos.
- T05 con `--render-html`. 110 de 112 campos con descripción. Sin hoja para `sample_submission.csv`. JSON estadístico intacto.
- Navegador: `tests/distributions/check_report.cjs` con Playwright externo; evidencia en `data/eda/html-validation.json`.
- Resultado de navegador: 6 fuentes, 6 tablas resumen, 86 gráficos; expandir/contraer, reapertura, ajuste de tamaño y tablas sin JavaScript comprobados.
- Pruebas: `uv run --locked --project services/propensity pytest services/propensity/tests -q`; 20 casos sintéticos correctos.

## Cierre

- Pendientes: implementar y ejecutar T06–T10 en orden de dependencia.
- Limitaciones: el EDA orienta incrementos posteriores; no acredita rendimiento del modelo ni elegibilidad de ofertas.
- Completar el incremento solo con R01–R06 cubiertos o limitaciones explícitas y revisadas.
