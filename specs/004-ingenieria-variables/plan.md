# Plan — Feature 004 · Ingeniería de variables históricas

## Incremento 4.1 · Perfil histórico y WoE

**Completado** · [Especificación](spec.md) · Primer incremento de la 004. Los demás contrastes históricos conservan su lugar en la especificación.

## Diseño propuesto

**Pregunta.** ¿Mejora el perfil previo del cliente la predicción frente a EXP-011 y qué ocurre con quienes carecen de perfil? El caso principal aplica WoE neutro únicamente al bloque nuevo.

### 1. Comprobar fuentes y reproducir la referencia · R01–R05 y R07

- Usar `cuotas-pagos:v1` y el [perfil de población de la 003](../../services/propensity/population.toml). Compartir una selección en memoria. Mantener 20 % de clientes de agosto a octubre, semilla 42 y noviembre completo.
- Repetir [EXP-011](../003-componentes-experimentacion/tasks.md#selección-de-variables-históricas) con LightGBM y sus nueve columnas en el mismo orden. Conciliar versión, huellas de filas, parámetros, matriz de confusión, umbral y F1 sin redondear con la ejecución `4f129141c40341eeafa4c78fcfd4e186`. Investigar cualquier discrepancia antes de atribuir efectos.
- Revisar el diccionario y `*master_customer*.csv`. Documentar unidad, moneda, periodo, códigos especiales, faltantes, ceros, extremos, cambios mensuales y semántica de las fechas. Confirmar si los ingresos y egresos son comparables.
- Reproducir el diagnóstico de cobertura en desarrollo completo y en la muestra, por mes, sobre clientes únicos y sobre filas de obligaciones. Comparar mes anterior, últimos tres meses y hasta seis meses previos. Informar meses realmente disponibles, antigüedad, cobertura por campo y causa de ausencia.
- La fuente comienza en julio de 2023. Agosto solo tiene un mes previo y noviembre tiene cuatro. No atribuir a comportamiento del cliente los cambios de cobertura debidos a la longitud del archivo.

### 2. Reconstruir el perfil en memoria · R01–R04 y R07

- Implementar `customer-profile-history:v1` en `services/propensity/src/preparation/`. Recibir claves, periodo objetivo, fuente y ventana. Devolver columnas alineadas con la población y diagnósticos separados. El componente no recibe etiquetas.
- Para el mes M, buscar por cliente el registro más reciente de M−6 a M−1 que estuviera disponible antes del inicio de M. Verificar `year`, `month`, `ingestion_day` y fechas auxiliares. La fecha del registro por sí sola no demuestra disponibilidad.
- Documentar la hipótesis de publicación del mes anterior para exploración si falta confirmación. Excluir fechas futuras o incompatibles. Si no existe una ordenación temporal defendible, detener el uso de la fuente y reportar la limitación.
- Eliminar repeticiones idénticas solo en memoria. Ante registros incompatibles de igual prioridad, excluir ese corte, contar el conflicto y buscar el anterior elegible. Nunca desempatar por orden del CSV.
- Escoger una sola foto por cliente y mes. Un campo vacío en esa foto permanece ausente. Esto evita mezclar montos de distintos cortes. Conservar filas sin perfil y diferenciar cero válido de dato desconocido.
- Compartir el resultado entre recetas, sin alterar el catálogo ni duplicar particiones. Incluir versión y huella de la fuente, ventana, reglas de corte, columnas, selección y código en la procedencia. No reutilizar transformaciones de otro perfil o política.

### 3. Seleccionar un bloque pequeño · R05–R07

- Proponer inicialmente dos señales numéricas, antigüedad de vinculación en meses completos al corte y egresos mensuales sobre ingresos mensuales positivos del mismo registro. Conservar ratios superiores a uno cuando sean válidos. Un denominador inválido produce ausencia.
- Examinar `f_vinc`, `egresos_mes` y `total_ing` antes de habilitarlas. Excluir una señal si su unidad, fecha o calidad impide interpretarla. Registrar la razón. Si ninguna resulta utilizable, cerrar el diagnóstico sin entrenar variantes vacías.
- Evaluar disponibilidad, recencia del perfil, `tipo_cli` y `segm` como diagnósticos. No incorporarlos a los cuatro contrastes principales. Las categorías comerciales requieren un contrato categórico propio antes de modelarlas.
- Mantener el mismo bloque elegible en EXP-013 a EXP-016. Los indicadores de ausencia se reservan para diagnóstico y un control separado, evitando que anulen la comparación entre políticas.

### 4. Transformación por rama · R02, R04, R08 y R09

- Ampliar `src/contracts/recipe.py`, `src/pipelines/` y `src/transformations/`. Conservar las recetas existentes y la semántica de `woe:v1`. Validar opciones de `woe:v2` dentro de cada rama y rechazar combinaciones ambiguas.
- Mantener `identity:v1` en las nueve variables base. En la rama de perfil usar los mismos intervalos numéricos aprendidos únicamente con entrenamiento para los tres ensayos WoE. Reservar categorías distintas para cero y faltante.
- Aplicar cinco grupos por cliente y suavizado de celdas de 0,5 como en la receta cruzada de la 003. Dentro de cada ajuste calcular sus tasas y mapas sin las filas de los clientes excluidos. Transformar noviembre con un único mapa aprendido con todo el entrenamiento seleccionado.
- Sea `p` la proporción de positivos de todas las filas del ajuste, incluidas las que carecen del campo. Para cada categoría usar la convención vigente de WoE positivo cuando aumenta la evidencia de clase 1. Mantener fijos los valores de las categorías observadas entre las tres políticas.

| Política para ausentes | Valor aplicado |
| --- | --- |
| `observed` | WoE del grupo ausente calculado con el mismo suavizado de celdas que los demás intervalos. |
| `neutral` | Cero exacto. La referencia es la tasa global `p` del ajuste. No sustituir el valor financiero por esa tasa. |
| `smoothed` | Contraer el WoE observado hacia cero multiplicándolo por `n / (n + k)`. Se propone usar para `k` la mediana del soporte de los intervalos no faltantes con observaciones del ajuste. |

- `n` es el número de ausentes en el ajuste. La contracción es una propuesta exploratoria sin ajuste en noviembre. Si no hay datos observados, aplicar cero y alertar. Si no hay soporte para el faltante o aparece una categoría desconocida, aplicar cero y registrar el motivo. Exigir ambas clases en cada ajuste.
- El cero neutraliza la evidencia en la codificación. LightGBM puede separar ese valor. Medir su efecto en filas sin perfil, sin prometer que mantendrán la misma predicción.
- Ampliar `woe.csv` por rama, variable, mapa e intervalo con soporte, clases, tasa observada, tasa de referencia, WoE calculado y aplicado, política y motivo. Registrar `k` cuando proceda. Diferenciar la asociación observada de la transformación utilizada.

### 5. Comparación controlada · R05, R06 y R10

Cada fila representa una ejecución nueva de MLflow. Mantener las mismas filas y parámetros de LightGBM. Cada receta registra los componentes y columnas resueltos. La repetición de EXP-011 es la referencia común.

| Código | Cambio frente a la referencia | Pregunta |
| --- | --- | --- |
| EXP-011 | Ninguno | ¿Se reproduce el resultado anterior? |
| EXP-013 | Perfil numérico con faltantes nativos | ¿Aporta la información en su escala original? |
| EXP-014 | Perfil categorizado con WoE observado | ¿Qué sucede si el faltante aprende su propia asociación? |
| EXP-015 | Perfil categorizado con WoE neutro | ¿Qué aporta el perfil con evidencia neutral en ausentes? |
| EXP-016 | Perfil categorizado con WoE regularizado | ¿Qué cambia al reducir la influencia del faltante? |
| EXP-017 | Solo indicador de perfil disponible añadido a la base | ¿Cuánto aporta conocer la disponibilidad por sí sola? |

- EXP-014 a EXP-016 aíslan el tratamiento de ausentes. Comparar EXP-013 con EXP-015 cambia también la representación de los valores observados. EXP-017 es un control de diagnóstico.
- Si EXP-015 supera el F1 de la referencia y usa ambas señales, retirar una por vez en dos ejecuciones adicionales con la misma política. Si solo queda una señal, la comparación con EXP-011 ya mide su aporte. Registrar omisiones y sus motivos.
- Comparar F1 a 0,5 y al corte de máximo F1 de noviembre, con el mayor corte en empate. Aplicar el corte de cada receta al entrenamiento y a ambos grupos de cobertura. No optimizar por subgrupo.
- Registrar precisión, sensibilidad, proporción clasificada positiva, ROC-AUC, precisión promedio, Brier, brechas y tiempos. Por grupo, incluir filas, clientes, prevalencia, F1, cambios de clase y cambio medio absoluto de probabilidad frente a EXP-011. Marcar métricas indefinidas si falta soporte.
- Estimar incertidumbre del cambio de F1 mediante remuestreo pareado de clientes de noviembre con reemplazo. Mantener juntas sus obligaciones, usar las mismas extracciones en cada comparación y conservar cortes fijos. Propuesta de 1.000 repeticiones, semilla 42 e intervalo percentil del 95 %. El intervalo es condicional a modelos y cortes elegidos, sin corregir la selección sobre noviembre.
- Revisar cobertura y divergencia mensual por campo. Si la ganancia se concentra en la disponibilidad o se deteriora el grupo sin perfil, explicitarlo antes de recomendar. Sin margen de equivalencia acordado, informar diferencias y conservar EXP-011 ante evidencia inconclusa. No declarar ganadora una variante por redondeo o por el intervalo por sí solo.

## Tecnologías y dependencias

- Reutilizar el entorno fijado con uv, Pandas, NumPy, scikit-learn, LightGBM y MLflow local. Sin servicios o dependencias adicionales.
- Mantener la entrada en `src/experiment.py`, los cálculos comparativos en `src/evaluation/` y las pruebas en carpetas equivalentes de `tests/`. Implementar las opciones en la raíz del servicio y las recetas en `recipes/`.
- Conservar la procedencia de la 003 antes de modificar código. La recarga de sus candidatos requiere las huellas originales.

## Ejecución local

Comandos desde la raíz. Usar el [entorno local de LightGBM](../../README.md#repetir-la-ronda-exploratoria).

```bash
uv run --locked --project services/propensity python services/propensity/src/experiment.py profile-audit
uv run --locked --project services/propensity pytest services/propensity/tests -q -W error
uv run --locked --project services/propensity python services/propensity/src/experiment.py profile-round
```

- La auditoría funciona por separado. La ronda revisa su vigencia, reproduce EXP-011 y ejecuta los contrastes elegibles en serie. Ningún comando necesita el servidor de visualización.
- Revisar el identificador de ronda en [MLflow local](../../README.md#consultar-experimentos-reales), puerto 5000. Detener la interfaz con Ctrl+C.

## Validación

| Requisitos | Comprobación reproducible | Evidencia prevista |
| --- | --- | --- |
| R01, R02, R07 | Cambiar registros actuales y futuros, alterar orden, simular conflicto, fechas inválidas y ventana agotada. Conciliar el cruce preliminar y explicar diferencias tras depurar. | Pruebas y cobertura mensual por cliente, fila y campo. |
| R03, R04 | Varias obligaciones por cliente, claves con ceros iniciales, ausencia total y parcial. Cambiar fuente o política y verificar invalidación. | Huellas de filas, configuración y prueba de reutilización. |
| R08, R09 | Cero real, nulos, clase única por intervalo, categoría sin soporte y grupos de clientes. Cambiar etiquetas excluidas y de validación. | Mapas de los grupos excluidos invariantes, WoE neutro exacto y prueba de compatibilidad con v1. |
| R05, R06, R10 | Comparar con la referencia, conciliar subgrupos y matrices de confusión, verificar remuestreo pareado y recargar cada candidato. | Tabla, brechas, curvas, reseñas y decisión documentada en MLflow. |

## Operación

- Registrar agregados locales y procedencia sin identificadores, filas individuales ni predicciones por cliente. Mantener las salidas fuera de Git. Separar esta ronda de las anteriores.
- Detener la comparación ante claves alteradas, fuga temporal, referencia irreproducible o fallo de recarga. Conservar diagnóstico y ejecuciones fallidas. Repetir con otro identificador sin sobrescribir la evidencia.
- No modificar `cuotas-pagos:v1`, congelar candidatos, evaluar diciembre ni generar el archivo de enero. El objetivo F1 ≥ 0,715 se verifica solo con calificación externa.

## Decisiones pendientes

- Alcance aprobado para el primer incremento, incluidas las verificaciones y la ronda real.
- Confirmar publicación y maduración de datos para uso definitivo. Registrar los supuestos exploratorios y cualquier limitación detectada.
- Acordar un margen de equivalencia para decisiones posteriores de simplificación. No se necesita para presentar los contrastes exploratorios.

## Incremento 4.2 · Comportamiento histórico de pago

**Propuesta pendiente de aprobación** · [R11–R15 y requisitos comunes](spec.md#requisitos-y-aceptación). La [ronda de perfiles](tasks.md#comparación-de-noviembre) mantiene EXP-011 como referencia. El objetivo inmediato es distinguir si cubrir la cuota aporta información adicional frente a registrar cualquier pago positivo.

### Diseño propuesto

- Reproducir primero EXP-011 y retirar por separado las dos señales recientes que se quitaron juntas en EXP-012. Mantener EXP-011 como control común durante toda la ronda.
- Consultar `*maestra_cuotas_pagos_mes_hist*.csv` y su diccionario. Reutilizar el tratamiento de fechas y claves ambiguas de [preparación](../../services/propensity/src/preparation/features.py). Verificar que la fuente coincida con la preparación de `cuotas-pagos:v1`.
- Para el mes M admitir únicamente M−6 a M−1. Usar cliente y obligación actual como clave histórica. Preservar cliente, obligación original, obligación actual, mes y orden en la población objetivo.
- El diccionario describe `valor_cuota_mes` como cuota de la obligación y `pago_total` como pago mensual del cliente. Revisar si el pago se replica entre obligaciones y contrastarlo con `marca_pago`, `porc_pago` y `ajustes_banco` cuando sean interpretables. No inferir puntualidad ni mora contractual de estos importes.
- Medir antes de entrenar cobertura por mes y por cliente, variación, asociación con la etiqueta de entrenamiento, redundancia y estabilidad. Si la granularidad del pago no permite atribuirlo a una obligación, omitir las señales afectadas y documentar la razón.

### Componentes y definiciones propuestas

- **Cobertura de cuota.** Un mes comparable exige cuota positiva y pago observado no negativo, ambos finitos, del mismo par y corte. Clasificar cada mes en pago cero, parcial si está entre cero y la cuota, o completo si alcanza o supera la cuota. Dividir cada conteo por los meses comparables. Sin meses comparables, dejar las frecuencias ausentes. Conservar los tres conteos para auditoría y evitar usar simultáneamente las tres proporciones.
- **Persistencia.** Contar hacia atrás desde M−1 los meses consecutivos con pago inferior a la cuota. Un pago completo finaliza la racha. Un hueco interrumpe la observación y deja una longitud mínima conocida. Si falta M−1, devolver ausencia. Registrar rachas truncadas.
- **Regularidad.** Calcular la desviación absoluta mediana de los cocientes pago/cuota de los meses comparables. Requerir dos meses como mínimo para medir variación. Separar constancia de nivel y reportar el soporte.
- **Cambio reciente.** Restar al cociente de M−1 la mediana de los cocientes comparables de M−6 a M−2. Dejar el cambio ausente si falta el último mes o la referencia. Conservar el signo y los sobrepagos.
- **Otras obligaciones.** Calcular la proporción de pares obligación-mes comparables con pago completo en las demás obligaciones del cliente. Agregar primero por cliente y mes y descontar la obligación objetivo. Usar el universo histórico disponible, sin limitarse a las filas muestreadas. Si no queda soporte, devolver ausencia y distinguir en la auditoría un único producto observado de otras obligaciones sin datos válidos.
- Mantener los denominadores y causas de ausencia como diagnósticos. Usar faltantes nativos de LightGBM para aislar el aporte de cada señal. Conservar las variables originales de la referencia salvo el cambio declarado.

### Matriz de experimentos

Los códigos EXP-018 y EXP-019 permanecen reservados a los contrastes condicionales de la ronda anterior. Cada fila se compara directamente con EXP-011.

| Código | Único cambio frente a EXP-011 | Predictores |
| --- | --- | ---: |
| EXP-011 | Repetición de la referencia | 9 |
| EXP-020 | Retirar `cuota_1m` | 8 |
| EXP-021 | Retirar `pago_relativo_1m` | 8 |
| EXP-022 | Sustituir frecuencia de pago positivo por frecuencia de cuota cubierta en seis meses | 9 |
| EXP-023 | Añadir frecuencia de cuota cubierta | 10 |
| EXP-024 | Añadir frecuencia de pago parcial | 10 |
| EXP-025 | Añadir racha reciente de cuotas sin cubrir totalmente | 10 |
| EXP-026 | Añadir dispersión del pago relativo | 10 |
| EXP-027 | Añadir cambio reciente del pago relativo | 10 |
| EXP-028 | Añadir cobertura de cuota de otras obligaciones | 10 |

EXP-022 cambia la definición y el denominador. Comparar también con EXP-023 para estimar el aporte de conservar la frecuencia original. No combinar automáticamente las variables ganadoras. Una combinación requerirá comprobar que sus aportes no se solapen.

### Tecnologías y ejecución local

- Dentro de `services/propensity/`, reutilizar `src/preparation/`, contratos de recetas, selección en memoria, evaluación y MLflow. Reflejar pruebas en `tests/`. Usar el entorno uv bloqueado y el [entorno de LightGBM](../../README.md#repetir-la-ronda-exploratoria), sin dependencias nuevas.
- Proponer `payment-audit` y `payment-round` en `src/experiment.py`. La auditoría podrá ejecutarse sola. La ronda comprobará su vigencia, reproducirá la referencia y procesará las variantes elegibles en serie. Estos comandos aún no están implementados.
- Mantener la misma muestra por cliente del 20 % con semilla 42, agosto–octubre de 2023 y noviembre completo. Fijar versión, parámetros y regla de umbral. Calcular las señales en memoria una vez y reutilizarlas. Evitar una copia del dataset por receta.
- Registrar en `propensity-003` una ronda diferenciada por etiqueta. La interfaz local es opcional y se controla como en la [guía de MLflow](../../README.md#consultar-experimentos-reales).

### Validación y operación

| Requisitos | Verificación | Evidencia prevista |
| --- | --- | --- |
| R01–R04, R12 | Casos de pago cero, parcial, exacto, excedente, negativo, fechas tardías, cuota inválida y ausencia. Conciliar conteos contra meses elegibles. | Pruebas y auditoría de cruces, cobertura y montos. |
| R02, R13 | Cambiar meses actuales y futuros, intercalar huecos y comprobar rachas, dispersión y exclusión de M−1 de su referencia. | Valores sintéticos conocidos y huellas invariantes. |
| R03, R14 | Probar una sola obligación, varias, pares ambiguos y obligaciones con distintas claves originales. Comparar la agregación con un cálculo directo por exclusión. | Pruebas de exclusión, soporte, orden y número de filas. |
| R05–R06, R11, R15 | Conciliar EXP-011 con su ejecución de la 003, comparar las mismas filas y recargar candidatos. | Configuraciones, resultados, intervalos y decisiones en MLflow. |

- Medir F1 de la clase 1 a 0,5 y al corte de máximo F1 de noviembre, manteniendo el mayor corte en empate. Registrar brechas, ROC-AUC, precisión promedio, Brier, cobertura por historial y número de predictores. Usar el mismo corte de cada receta para sus subgrupos.
- Reutilizar 1.000 remuestreos pareados por cliente, semilla 42, con intervalos percentiles del 95 % para las diferencias de F1 y cortes fijos. Distinguir historial completo, parcial y ausente. Los intervalos son exploratorios y no corrigen la selección entre múltiples recetas.
- Preferir señales históricas estables y sencillas cuando la evidencia lo respalde. Sin margen de equivalencia acordado, informar el coste de retirar cada variable y conservar la referencia si la evidencia es inconclusa.
- Conservar la procedencia de la 004.1 antes de cambiar el código. Detener la comparación si cambia la población, aparece fuga temporal o falla la referencia. Guardar fallos sin sobrescribir ejecuciones. Excluir datos individuales de MLflow.
- No ajustar hiperparámetros, congelar modelos, evaluar diciembre ni producir el archivo de enero en esta ronda. La meta externa sigue siendo F1 ≥ 0,715.

### Decisión pendiente

Aprobar la implementación del incremento 4.2, la auditoría y hasta diez ejecuciones reales, incluida la referencia. Quedan condicionadas a los controles de calidad y disponibilidad descritos.
