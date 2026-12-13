# Feature 002 — Preparación de datos e ingeniería de variables

- Completada. [Tareas y evidencia](tasks.md).
- Componente del modelo de propensión.

## Objetivo y alcance

Preparar para el equipo de modelado una fila por obligación y mes de gestión con el mismo cálculo histórico en desarrollo y en enero. Conservar la población suministrada del EDA.

Quedan fuera el ajuste de transformaciones aprendidas, el entrenamiento, el umbral, las predicciones y el agente.

## Entradas y salidas

- CSV de desarrollo, enero, cuotas y pagos, y plantilla de ID.
- Una versión local de los datos reutilizable entre experimentos. Incluye cuatro CSV y un manifiesto con procedencia, calidad y huellas SHA-256.
- Horizonte de un mes. Clave técnica de cliente, obligación original, obligación actual y mes.
- Referencia experimental con `var_rpta_alt` original. Su interpretación como aceptación sigue pendiente.

## Requisitos y aceptación

| Requisito | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| R01 · Población | Filas originales | Se valida la base | Cada clave ampliada es única y completa. Se conserva toda etiqueta binaria y se detiene la ejecución ante datos inválidos. |
| R02 · Cruces | Historial con posibles repeticiones | Se incorpora cada mes | Se conservan las filas objetivo y se contabilizan las claves históricas ambiguas. |
| R03 · Variables | Cuotas y pagos previos | Se calculan ventanas de uno, tres y seis meses | Se obtienen montos, cambios, frecuencia y antigüedad del pago observado. |
| R04 · Corte | Faltantes y eventos fuera de corte | Se calcula un mes | Se distingue cero de ausencia, se descartan pagos no verificables y se excluyen datos del mes objetivo y posteriores. |
| R05 · Particiones | Agosto a diciembre de 2023 | Se separa el desarrollo | Los periodos son sucesivos, sin solapamientos ni pérdidas. |
| R06 · Enero | Base sin etiqueta y plantilla | Se aplica el mismo cálculo | Hay una fila por ID en orden de plantilla, con idénticos predictores y sin etiqueta. |
| R07 · Versionamiento | Mismas fuentes, código y entorno | Se repite el proceso | Coinciden versión y huellas. Cambiar los datos genera otra versión. Un archivo alterado se detecta sin sobrescribir la versión existente. |

## Evaluación y pendientes

- Comparar claves, etiquetas, filas y periodos contra los CSV originales. Verificar cálculos con casos sintéticos.
- Confirmar unidad de negocio, interés sin aceptación, oferta desconocida, publicación de históricos y maduración de etiquetas antes de evaluar el modelo.
- El F1 y su mínimo quedan para el incremento de modelado.
