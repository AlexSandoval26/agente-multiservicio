# Tareas — Feature 005

## Trabajo

- [x] T01 · R01–R03. Reconstruir históricos, reproducir los controles y comprobar el aislamiento temporal y de WoE.
- [x] T02 · R04–R05. Comparar nueve referencias, ajustar hasta doce variantes y conciliar el presupuesto en MLflow.
- [x] T03 · R06. Revisar las tasas por obligación y la dirección de las predicciones.
- [x] T04 · R07. Reentrenar los controles y finalistas con toda la población y reproducir la decisión.
- [x] T05 · R08–R09. Reconstruir noviembre, congelar y evaluar diciembre una sola vez.
- [x] T06 · R10. Generar y conciliar el archivo de predicción de enero.
- [x] T07 · R11. Revisar el umbral, reajustar y conciliar la segunda entrega de enero.

## Evidencia

### T01 · R01–R03

- Comando desde la raíz con el [entorno de LightGBM](../../docs/experimentacion.md#repetir-la-ronda-exploratoria) y un hilo por biblioteca.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked --project services/propensity python services/propensity/src/experiment.py optimize --stage all
```

- El selector agrupado recuperó 70.696 obligaciones de agosto a octubre y 117.146 de noviembre. La reconstrucción de históricos de la ronda inicial tardó 175,73 s.
- Los tres controles reprodujeron las huellas de filas, las recetas y los parámetros efectivos de la 004. Coincidieron los cortes, las matrices y el F1 sin redondear. [Ronda de referencias](../../reports/005-optimizacion/references-v1-984cec0a1d9d47f2a3b73da4a74ff257/round.json).
- [Pruebas de corte](../../services/propensity/tests/preparation/test_optimization_history.py) con dos obligaciones y perturbaciones de M en adelante. [Cobertura de otras obligaciones](../../services/propensity/tests/preparation/test_payment_behavior.py) y [WoE por cliente](../../services/propensity/tests/transformations/test_profile_woe.py).
- Los cruces de gestión, mora, segmento, producto y alternativa toman M−1. Los pagos usan hasta seis meses anteriores. La disponibilidad real al inicio de M y la maduración de las etiquetas siguen pendientes de confirmación operativa.
- La primera preparación terminó sin entrenar al estar incompleto el módulo de evaluación. Después de los nueve ajustes de referencia falló la publicación de las curvas por una etiqueta ausente. Se conservó el [código inicial](../../reports/005-optimizacion/references-source.zip). La recuperación se limita a esa ronda, verifica el código de entrenamiento y los artefactos y vuelve a calcular la matriz antes de publicar. La corrección conserva el control de huellas para congelar.

### T02 · R04–R05

- Se reanudó con `--stage all --from-round references-v1-984cec0a1d9d47f2a3b73da4a74ff257`. Las nueve referencias pasaron la conciliación sin repetir ajustes.
- [Comparación de algoritmos](../../reports/005-optimizacion/references-v1-984cec0a1d9d47f2a3b73da4a74ff257/comparison.csv) y [contrastes pareados](../../reports/005-optimizacion/references-v1-984cec0a1d9d47f2a3b73da4a74ff257/paired.csv). F1 de noviembre por conjunto de variables.

| Algoritmo | EXP-111 | EXP-124 | EXP-125 |
| --- | ---: | ---: | ---: |
| LightGBM | 0,689420 | 0,690728 | 0,691743 |
| CatBoost | 0,689171 | 0,690451 | 0,690732 |
| XGBoost | 0,685386 | 0,685343 | 0,687812 |

- Avanzaron LightGBM con EXP-125 por F1 y LightGBM con EXP-124 por brecha competitiva. La diferencia de F1 fue +0,001015, con IC del 95 % de −0,001031 a +0,002932 y aumento de brecha de 0,005411.
- [Ajuste de hiperparámetros](../../reports/005-optimizacion/tuning-v1-0255506b2bb54548a8550d30d516da06/comparison.csv). La tabla incorpora las referencias de la muestra para aplicar la misma regla de avance.
- Avanzaron EXP-125 con 31 hojas, 300 árboles y tasa 0,03 por F1 de 0,691750, y EXP-124 con 15 hojas, 100 árboles y tasa 0,05 por brecha de −0,000460. Frente al control EXP-125, el ajuste líder apenas agregó 0,000008 de F1 y redujo la brecha en 0,005788. [Intervalos del ajuste](../../reports/005-optimizacion/tuning-v1-0255506b2bb54548a8550d30d516da06/paired.csv).
- Las 184 pruebas pasaron con `uv run --locked --project services/propensity pytest services/propensity/tests -q -W error`. Incluyen [presupuesto y configuraciones](../../services/propensity/tests/contracts/test_optimization_grid.py), [reintentos, selección, negocio y publicación](../../services/propensity/tests/evaluation/test_optimization.py).

### T03 · R06

- [Tasas mensuales y probabilidades de noviembre](../../reports/005-optimizacion/confirmation-v1-5c6f2a0d38ac4a139a847025aa6363c1/business.csv). Cada fila de origen corresponde a una obligación. Se informan los grupos ausentes con tamaño cero y tasas vacías.
- La aceptación previa de una alternativa en la misma obligación se asocia con mayor aceptación posterior en los tres meses comparables. En noviembre aceptaron 4.225 de 4.451 exposiciones conocidas frente a 208 de 446 tras un rechazo previo. Las probabilidades medias de la etiqueta fueron 81,25 % y 37,77 %. En 85.957 obligaciones faltaba la gestión previa. Agosto carece de ese antecedente.
- La frecuencia de pago positiva en todos los meses observables frente a ninguno mostró mayor aceptación en los cuatro meses. La mora de 1–14 días frente a más de 79 mostró mayor aceptación en los tres meses comparables. Las diferencias de probabilidad media en noviembre fueron +31,67 y +12,31 puntos porcentuales respectivamente.
- Al subir la cuota frente a bajar, la exposición y la etiqueta aumentaron y la aceptación entre expuestos disminuyó en los cuatro meses. En noviembre los cambios fueron +2,92, +2,76 y −1,63 puntos porcentuales. La candidata sigue la etiqueta, con +2,03 puntos. La política de oferta puede explicar parte de esta divergencia.
- La candidata estima 51,59 % en Personal Plus y 50,70 % en Personal. Los positivos observados fueron 51,01 % y 51,52 %. En Micropyme estima 45,32 % frente a 40,11 % observado. La cobertura y la oferta varían por grupo. Entre consolidación de pasivos y reestructuración por novación la exposición fue de 66,20 % y 42,18 %. Son diferencias de composición que requieren vigilancia. Evitar interpretar el puntaje como propensión pura a aceptar.
- Las cinco recetas conservaron las direcciones esperadas para recurrencia, frecuencia y mora. La recomendación se limita a la etiqueta del concurso, que incluye interés. Sigue pendiente validar la interpretación con negocio antes de un uso operativo.

### T04 · R07

[Confirmación](../../reports/005-optimizacion/confirmation-v1-5c6f2a0d38ac4a139a847025aa6363c1/comparison.csv) con 350.639 obligaciones de agosto a octubre y 117.146 de noviembre. Se recalcularon las transformaciones y el umbral para cada receta.

| LightGBM | F1 entrenamiento | F1 noviembre | Brecha | Predicción de noviembre |
| --- | ---: | ---: | ---: | ---: |
| EXP-111 | 0,689196 | 0,690966 | −0,001770 | 0,46 s |
| EXP-124 | 0,690007 | 0,692508 | −0,002501 | 0,48 s |
| EXP-125 | 0,694906 | 0,693590 | +0,001316 | 0,49 s |
| EXP-125 ajustada | 0,694049 | 0,693456 | +0,000592 | 1,92 s |
| EXP-124 ajustada | 0,681536 | 0,689762 | −0,008226 | 0,43 s |

- [Contrastes](../../reports/005-optimizacion/confirmation-v1-5c6f2a0d38ac4a139a847025aa6363c1/paired.csv). EXP-125 base superó al control de 13 variables en 0,002624, IC del 95 % de +0,000784 a +0,004340. La diferencia frente a EXP-124 fue +0,001082, con intervalo de −0,000804 a +0,002878.
- EXP-125 base recuperó el primer lugar. Su ventaja frente a la ajustada fue 0,000134, con intervalo de −0,000675 a +0,000881. Ambas usan las mismas dos fuentes y 14 variables. El desempate por brecha absoluta favorece a la ajustada, aunque la base usa 100 árboles frente a 300 y fue más rápida en esta ejecución.
- [Candidata en MLflow](http://127.0.0.1:5000/#/experiments/12/runs/feac5d7256f14bbe9852ce899d50b68a) con 31 hojas, 300 árboles, tasa 0,03 y umbral 0,3466357493298842. El umbral se eligió en noviembre. La brecha pequeña describe esta comparación y la selección repetida puede inflar el F1.
- [Verificador](../../services/propensity/tests/evaluation/check_optimization.py) ejecutado desde la raíz con el entorno de LightGBM. Se conciliaron los 26 intentos, parámetros, artefactos, métricas, contrastes y decisiones de las tres etapas.

```bash
uv run --locked --project services/propensity python -W error services/propensity/tests/evaluation/check_optimization.py confirmation-v1-5c6f2a0d38ac4a139a847025aa6363c1
```

## Cierre del primer incremento

- Revisar la candidata, la disponibilidad de las fuentes, la maduración de la etiqueta y la tolerancia de negocio antes de T05.
- Diciembre permanece reservado. La meta F1 ≥ 0,715 corresponde al OOT de enero y requiere calificación externa.

## Segundo incremento · Cierre y entrega

### T05 · R08–R09

- La ejecución seleccionada conserva el ajuste de agosto a octubre y el umbral 0,3466357493298842 de noviembre. Se mantuvieron los mapas WoE originales y los 14 predictores.
- MLflow almacenaba la curva de precisión y sensibilidad y las métricas agregadas de noviembre. El [verificador de referencia](../../services/propensity/tests/evaluation/check_final_reference.py) las reprodujo con el modelo original. La [inferencia](../../services/propensity/src/finalize) reprodujo exactamente la huella de las 117.146 probabilidades en el mismo orden.
- El registro local conserva la versión 1 de `propensity-003`. [Manifiesto](../../reports/005-optimizacion/final/freeze.json) y [código archivado](../../reports/005-optimizacion/final/source.zip).
- Comandos de cierre desde la raíz con el entorno de LightGBM. El segundo conserva el registro de diciembre y recupera la entrega existente en reintentos.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_final_reference.py
uv run --locked --project services/propensity python services/propensity/src/finalize
```

- [Evaluación única de diciembre en MLflow](http://127.0.0.1:5000/#/experiments/13/runs/a7e9dd3e662e4895bc1e7e17cad4410f) sobre 100.466 obligaciones. F1 0,673257, precisión 0,555854, sensibilidad 0,853532 y ROC-AUC 0,719236. El F1 bajó 0,020200 frente a noviembre al mismo corte.
- La matriz registró 40.151 verdaderos positivos, 32.082 falsos positivos, 21.343 verdaderos negativos y 6.890 falsos negativos. El grupo sin pagos observables tuvo 115 filas y F1 0,275862. Conviene revisar ese grupo antes de aplicar el modelo operativamente.

### T06 · R10

- [Archivo de enero](../../reports/005-optimizacion/final/resultado_prueba.csv) y [resumen con huella](../../reports/005-optimizacion/final/delivery.json). Las 112.549 combinaciones son únicas, con 81.130 predicciones positivas y 31.419 negativas.
- El [verificador independiente](../../services/propensity/tests/evaluation/check_delivery.py) cotejó todas las claves originales, el orden de la plantilla, la codificación UTF-8, las tres columnas, la clase y los cinco decimales. Verificó también la única prueba registrada, las métricas y el modelo congelado.
- Pasaron 187 pruebas, incluidas [concurrencia, recuperación y formato](../../services/propensity/tests/evaluation/test_delivery.py).

```bash
uv run --locked --project services/propensity pytest services/propensity/tests -q -W error
uv run --locked --project services/propensity python -W error services/propensity/tests/evaluation/check_delivery.py
```

## Cierre de la 005

Entrega local terminada sin envío externo. La meta F1 ≥ 0,715 queda pendiente de la calificación de enero. Se mantiene la limitación de uso operativo por disponibilidad y maduración de las fuentes y por la inclusión de interés en la etiqueta.

## T07 · R11 · Reajuste para enero

- El [comando](../../services/propensity/src/refit) verificó las fuentes originales, las 568.251 etiquetas binarias y su correspondencia con los eventos. Se asume que las respuestas suministradas son definitivas para el concurso. No hay confirmación del momento de maduración operativa.
- [Diagnóstico del umbral](http://127.0.0.1:5000/#/experiments/14/runs/26013a0fa9954cb2a99bb6e1e9059ff6). Cada mes se puntuó con el historial anterior. Se mantuvo el corte de v1, 0,3466357493298842, para aislar el reajuste.

| Mes puntuado | Entrenamiento | F1 al corte original | Mejor corte retrospectivo | F1 retrospectivo |
| --- | --- | ---: | ---: | ---: |
| Noviembre | Agosto–octubre | 0,693456 | 0,346636 | 0,693456 |
| Diciembre | Agosto–noviembre | 0,672992 | 0,339167 | 0,673541 |

- La reconstrucción de noviembre coincide con la huella de v1. En diciembre el ajuste auxiliar quedó ligeramente por debajo del F1 de v1 de 0,673257. El mejor corte retrospectivo aportaría 0,000549 al ajuste auxiliar. Diciembre ya se había observado.
- [Registro v2](http://127.0.0.1:5000/#/experiments/14/runs/4e0a6907ba9845378034abfdefe72726). Se recalcularon los intervalos y mapas WoE de agosto a diciembre con exclusión por cliente y se ajustó LightGBM con los mismos parámetros. La versión 2 carece de prueba independiente local.
- [CSV v2](../../reports/005-optimizacion/refit-v2/resultado_prueba.csv) y [comparación](../../reports/005-optimizacion/refit-v2/delivery.json). Sobre 112.549 filas, 2.187 pasan a positivo y 2.714 a negativo. La diferencia absoluta media de probabilidad fue 0,020357. Se conservaron v1 y su evaluación.
- Pasaron 191 pruebas con avisos tratados como errores. Se ejecutaron ambos verificadores de entrega. El [verificador v2](../../services/propensity/tests/evaluation/check_refit.py) revisa las huellas, los dos modelos, mapas y parámetros, la alineación de ID y el formato de cada fila.

Comandos desde la raíz con el entorno LightGBM de la 005. Las dos primeras líneas de Python corresponden a la generación. Para verificar las entregas existentes bastan las dos últimas.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked --project services/propensity python services/propensity/src/refit --prepare
uv run --locked --project services/propensity python services/propensity/src/refit
uv run --locked --project services/propensity python -W error services/propensity/tests/evaluation/check_delivery.py
uv run --locked --project services/propensity python -W error services/propensity/tests/evaluation/check_refit.py
```

### R10 · Copias de Kaggle

- Se ejecutó `uv run --locked --project services/propensity python services/propensity/src/kaggle`. Se verificaron los 112.549 ID de cada versión en orden de plantilla y las clases originales, con 81.130 positivos en v1 y 80.603 en v2.
- Cada subcarpeta `kaggle/` contiene `resultado_prueba.csv` con las dos columnas de la plantilla. Las entregas completas conservan `Prob_uno`. Falta confirmar la aceptación en la plataforma.
