# Plan — Feature 002

Plan aprobado para los [requisitos R01–R07](spec.md). Se reutilizan Python, Pandas y uv de `services/propensity/`, con código en `src/`, pruebas en `tests/` y versiones en la raíz del servicio.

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
uv run --locked --project services/propensity python services/propensity/tests/check_prepared.py 'data/prepared/<version>'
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
