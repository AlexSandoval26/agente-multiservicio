# Tareas — Feature 001: EDA

- Estado: en curso; [plan](plan.md) revisado y entorno validado.
- T01–T02 completadas; análisis pendiente de T03–T10.

## Trabajo

- [x] T01 — Revisar herramientas, versiones y comando; R01–R06; evidencia: plan actualizado.
- [x] T02 — Preparar entorno uv y entrada del script; R01–R06; evidencia: manifiesto, bloqueo y comando reproducible.
- [ ] T03 — Implementar inventario y contraste con diccionario; R01; evidencia: estructuras y diferencias.
- [ ] T04 — Implementar calidad y relaciones; R02; evidencia: faltantes, duplicados y cardinalidad de cruces.
- [ ] T05 — Implementar distribuciones y gráficos; R03; evidencia: resúmenes y frecuencias.
- [ ] T06 — Implementar exploración de la respuesta y asociaciones; R04; evidencia: balance, cruces y ambigüedades.
- [ ] T07 — Implementar exploración temporal; R05; evidencia: cobertura, evolución y riesgos por verificar.
- [ ] T08 — Implementar contraste de información para el agente; R06; evidencia: cobertura y vacíos documentados.
- [ ] T09 — Validar cálculos con casos sintéticos y ejecutar el EDA; R01–R06; evidencia: comando, versiones, huellas y resultados.
- [ ] T10 — Generar informe breve y registrar el cierre en `docs/process.md`; R01–R06; evidencia: hallazgos trazables y pendientes.

## Evidencia

- T01 / R01–R06: selección aprobada por el usuario y documentada en el plan.
- T02 / R01–R06: `uv sync --project services/propensity` completado; manifiesto y bloqueo en el servicio.
- Verificación: `uv run --locked --project services/propensity python services/propensity/eda.py --check-env`.
- Resultado: Python 3.12.16, Pandas 3.1.2, openpyxl 3.1.5 y Plotly 7.2.0; comprobaciones sintéticas correctas.
- Comprobación del bloqueo: `uv sync --locked --check --project services/propensity`; sin cambios necesarios.
- Ayuda disponible; ejecutar sin `--check-env` termina con código 2 e informa que el EDA está pendiente.
- Evidencia local: `data/eda/environment.json`; código de verificación en `services/propensity/eda.py`.
- EDA sobre fuentes: pendiente; registrar por tarea requisito, comando, resultado y evidencia agregada.

## Cierre

- Pendientes: implementar y ejecutar T03–T10 en orden de dependencia.
- Limitaciones: el EDA orienta incrementos posteriores; no acredita rendimiento del modelo ni elegibilidad de ofertas.
- Completar el incremento solo con R01–R06 cubiertos o limitaciones explícitas y revisadas.
