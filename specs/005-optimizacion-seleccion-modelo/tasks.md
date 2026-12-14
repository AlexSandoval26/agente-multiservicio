# Tareas — Feature 005

## Trabajo

- [x] T01 · R01–R03. Reconstruir históricos, reproducir los controles y comprobar el aislamiento temporal y de WoE.
- [x] T02 · R04–R05. Comparar nueve referencias, ajustar hasta doce variantes y conciliar el presupuesto en MLflow.
- [x] T03 · R06. Revisar las tasas por obligación y la dirección de las predicciones.
- [x] T04 · R07. Reentrenar los controles y finalistas con toda la población y reproducir la decisión.
- [ ] T05 · R08–R09. Tras revisión separada, reconstruir noviembre, congelar y evaluar diciembre una sola vez.

## Evidencia

### T01 · R01–R03

- Comando desde la raíz con el [entorno de LightGBM](../../README.md#repetir-la-ronda-exploratoria) y un hilo por biblioteca.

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
