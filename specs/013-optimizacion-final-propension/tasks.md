# Tareas — 013

## Trabajo

- [x] T01 / R01 · Reproducir control y diagnosticar errores.
- [x] T02 / R02 · Construir y probar señales de presión financiera.
- [x] T03 / R03 · Auditar cobertura, asociación, estabilidad y redundancia.
- [x] T04 / R04 · Contrastar familias, algoritmos, pesos y ensamble.
- [x] T05 / R05 · Evaluar parsimonia, estabilidad y negocio.
- [x] T06 / R06 · Documentar decisión y verificar cierre.

## Reproducción

Desde la raíz, preparar [OpenMP](../../docs/experimentacion.md#repetir-la-ronda-exploratoria), el registro local de v1 y los artefactos de 004 y 006. Ejecutar el bloque en Bash. Cada ronda imprime su directorio. El bloque elimina solo los intermediarios de su directorio temporal al salir.

```bash
set -euo pipefail
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=1
export PYTHONPATH="$PWD/services/propensity/src"
propensity_python() { uv run --locked --project services/propensity python "$@"; }
work=$(mktemp -d)
trap 'rm -f "$work"/{base,keys,pressure}.parquet "$work"/{inputs,features}.json; rmdir "$work"' EXIT
propensity_python services/propensity/src/pressure_base "$work"
propensity_python services/propensity/src/preparation/pressure "$work"
parent=$(propensity_python services/propensity/src/pressure "$work" | tee /dev/stderr | sed -n '1p')
single=$(propensity_python services/propensity/src/pressure_single "$work" "$parent" | tee /dev/stderr | sed -n '1p')
propensity_python services/propensity/tests/evaluation/check_pressure.py "$work" "$parent" "$single"
uv run --locked --project services/propensity pytest services/propensity/tests -q -W error
```

## Entrega v3

- [Comando](../../services/propensity/src/v3) · Reconstruye la matriz 006 de 31 variables y las cuatro señales de `aumento` para agosto–enero. Ajusta LightGBM con `num_leaves=47`, `n_estimators=200` y `learning_rate=0.05` desde agosto hasta diciembre.
- El [archivo local](../../reports/013-presion/v3/resultado_prueba.csv) conserva 112.549 IDs en el orden de la plantilla. El corte es 0,3386749881891881 y hay 79.619 clases positivas.
- La versión 3 quedó registrada en `propensity-003`. El [resumen](../../reports/013-presion/v3/delivery.json) concilia la huella, el modelo y las diferencias frente a v1 y v2.
- La fecha efectiva de disponibilidad de las entradas sigue pendiente. La entrega es local y no sustituye v1, v2 ni el lote publicado del agente.
- `uv run --locked --project services/propensity pytest services/propensity/tests -q -W error` · 203 pruebas superadas.

## Cierre

### T05 / R05 · Parsimonia, estabilidad y negocio

- La familia `aumento` fue la mejor opción de noviembre y conserva una mejora positiva en diciembre frente a la combinada.
- `lightgbm47` superó a `aumento` en ambos meses. La comparación pareada quedó positiva en noviembre y diciembre.
- La reducción simple no sostuvo una ventaja frente a `aumento`; el intervalo pareado cruzó cero en ambos meses. Se conserva el conjunto completo de cuatro señales.
- [Estabilidad](../../reports/013-presion/e72983ad697d4df9913f8dbaedb5e65c/stability.csv), [intervalos](../../reports/013-presion/e72983ad697d4df9913f8dbaedb5e65c/intervals.csv) y [coherencia de negocio](../../reports/013-presion/e72983ad697d4df9913f8dbaedb5e65c/business.csv) respaldan la selección retrospectiva sin convertirla en una garantía externa.

### T06 / R06 · Decisión y cierre

- Se decide generar una entrega local v3 con `lightgbm47`, porque la mejora se sostuvo en noviembre y diciembre y la selección conserva la receta 006.
- Se ajusta agosto–diciembre, se mantiene el corte de noviembre y se genera enero sin modificar v1, v2 ni el lote publicado del agente.
- Se verificaron 112.549 IDs, el orden de la plantilla, las cinco posiciones decimales, las clases, la huella del CSV y la recarga de la versión 3.
- La disponibilidad efectiva y las unidades de las entradas siguen pendientes de confirmación operativa. La meta externa de enero continúa pendiente de calificación.
