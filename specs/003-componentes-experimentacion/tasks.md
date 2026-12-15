# Tareas — Feature 003

[Requisitos](spec.md) · [Plan aprobado](plan.md)

## Trabajo

- [x] T01 · R01–R02. Resolver el catálogo y comprobar las cuatro huellas.
- [x] T02 · R03–R04. Validar contratos, recetas, columnas y alineación.
- [x] T03 · R05–R07. Ajustar intervalos y codificaciones sin fuga de etiquetas.
- [x] T04 · R08. Comparar ejecución completa y reutilización de pasos.
- [x] T05 · R09–R10. Conservar ejecuciones, fallos y reseñas en MLflow.
- [x] T06 · R11–R12. Probar comparación, recarga y evaluación aislada con datos sintéticos.
- [x] T07 · R11 y R25. Comparar subconjuntos en noviembre bajo los supuestos exploratorios aprobados.
- T08 · R12. Ejecución real trasladada al cierre del modelo. Flujo técnico probado en T06.
- [x] T09 · R13. Comparar tres estrategias WoE con intervalos comunes y entrenamiento aislado.
- [x] T10 · R14. Verificar las tablas agregadas y reseñas en MLflow.
- [x] T11 · R19–R20. Resolver periodos y seleccionar filas o clientes en memoria.
- [x] T12 · R21. Separar validación interna, externa y prueba.
- [x] T13 · R22. Comprobar reproducción, aislamiento de caché y trazabilidad en MLflow.
- [x] T14 · R15–R16. Probar los tres modelos adicionales, las métricas y el lote sintético.
- [x] T15 · R17–R18. Ejecutar ocho recetas en la misma muestra, revisar resultados en MLflow y proponer el siguiente contraste.
- [x] T16 · R23–R24. Calcular brechas en validación externa y enriquecer la ronda inicial con métricas y cuatro vistas.
- [x] T17 · R26. Conciliar la referencia y documentar estabilidad, cobertura y selección.

## Evidencia

Desde la raíz, con el entorno bloqueado y los [comandos de la guía](plan.md#ejecución-local).

- **T01** · `catalog cuotas-pagos:v1` verificó los cuatro CSV y los 14 predictores. Las ocho recetas iniciales pasaron la validación de esquema sobre el catálogo local.
- **T02–T04** · Las [pruebas de composición](../../services/propensity/tests/pipelines/test_build.py) cubren unión, orden, aislamiento de particiones, corrupción de caché y cambios de población, semilla y suavizado. Los [casos de WoE](../../services/propensity/tests/transformations/test_encoders.py) verifican la exclusión del cliente completo.
- **T05** · La [prueba de seguimiento](../../services/propensity/tests/tracking/test_runs.py) registró inicialmente tres validaciones, un fallo intencional y una evaluación final sintética. La interfaz respondió por HTTP y la API recuperó los mismos cinco identificadores iniciales tras reiniciar. El servidor emitió una advertencia de obsolescencia de Starlette.
- **T06** · Las [doce recetas](../../services/propensity/tests/modeling/test_models.py) generaron scores finitos sobre el ejemplo sintético. El flujo de MLflow comprobó igualdad exacta de scores al recargar y conservó el umbral al evaluar el candidato congelado.
- **Conjunto del servicio** · 137 pruebas aprobadas con `pytest` y advertencias tratadas como errores. El servidor se comprueba por separado, con dos puertos locales temporales.

Para repetir la prueba de interfaz tras ejecutar pytest, localizar la carpeta temporal `test_lifecycle0/tracking` de esa ejecución y sustituir la ruta en el comando. La base de prueba queda separada de los experimentos reales.

```bash
uv run --locked --project services/propensity python services/propensity/tests/tracking/check_ui.py '<ruta>/test_lifecycle0/tracking'
```

### Ampliación WoE

- **T09 · R13** · [Conciliación con la Spec 002](../../services/propensity/tests/transformations/check_woe.py) sobre 350.639 filas de entrenamiento. Coincidieron cortes, conteos, 146 pesos finitos y el IV de las 14 variables. Ocho categorías sin soporte recibieron peso neutro. La lectura de filas se limitó a entrenamiento.
- **T10 · R14** · La [demostración actualizada](../../docs/experimentacion.md#revisar-resultados-en-mlflow) contiene ocho validaciones completadas, un fallo intencional y una evaluación final sintética. La API de MLflow confirmó siete artefactos `woe.csv`. Las pruebas comprobaron las reseñas, la separación de clases, los mapas de cada grupo y la reutilización de intervalos.
- Para repetir la conciliación desde la raíz con la versión validada y su informe local, ejecutar el siguiente comando.

```bash
uv run --locked --project services/propensity python services/propensity/tests/transformations/check_woe.py
```

### Selección en memoria

- **T11 · R19–R20** · [Contratos](../../services/propensity/tests/contracts/test_population_profile.py) y [selección](../../services/propensity/tests/sampling/test_selection.py). La [vista previa](../../docs/experimentacion.md#seleccionar-la-población-en-memoria) sobre `cuotas-pagos:v1` con el perfil de ejemplo y semilla 42 seleccionó 38.467 de 192.336 clientes. Conservó 70.696 de 350.639 filas, con 34.048 positivos. Noviembre conservó sus 117.146 filas. Solo se consultaron agregados, sin entrenar modelos reales.
- **T12 · R21** · [Pliegues sintéticos](../../services/propensity/tests/sampling/test_folds.py). Los cinco modos internos se ejecutaron sin cargar la partición externa. Se verificó la separación por cliente en los modos agrupados y el orden cronológico en el temporal.
- **T13 · R22** · [Ejecución y MLflow](../../services/propensity/tests/sampling/test_execution.py). Dos recetas compartieron selección y transformaciones en memoria. Al cambiar la semilla de muestreo cambió la clave de ajuste. Al cambiar las filas de evaluación se omitió la diferencia de F1. La semilla del estimador no cambió la selección.
- Las doce recetas se probaron con una selección sintética con ambas clases por intervalo. En el ejemplo sintético del 20 % quedaron cinco clientes y se detectó separación en WoE clásico. La prueba conserva este caso como fallo esperado.

### Ronda exploratoria

- **T14 · R15–R16** · 145 pruebas aprobadas con `uv run --locked --project services/propensity pytest services/propensity/tests -q -W error` y el [entorno de LightGBM](../../docs/experimentacion.md#repetir-la-ronda-exploratoria). Incluye [métricas](../../services/propensity/tests/evaluation/test_metrics.py) y [lote sintético](../../services/propensity/tests/evaluation/test_rounds.py).
- **T15 · R17–R18** · [Ronda en MLflow](../../docs/experimentacion.md#consultar-experimentos-reales) `exploracion-v1-33bbefa6cdaf431aa96e9643f0c612b8`. Ocho ejecuciones completas con recarga exacta. Los ocho archivos `population.json` coinciden. Entrenamiento con 70.696 filas de 38.467 clientes y validación con las 117.146 filas de noviembre.
- [Tabla completa](../../reports/003-experimentos/artifacts/2805d261fac04836abae14bb2214f532/artifacts/comparison.csv) · [ROC y calibración](../../reports/003-experimentos/artifacts/2805d261fac04836abae14bb2214f532/artifacts/curves.html) · [Población y huellas](../../reports/003-experimentos/artifacts/2805d261fac04836abae14bb2214f532/artifacts/population.json). Los artefactos locales quedan fuera de Git.

| Código | Receta | F1 a 0,5 | F1 noviembre | Corte | F1 entrenamiento | ROC-AUC | Brier |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| EXP-000 | constant:v1 | 0.65671 | 0.65671 | 1.00000 | 0.65012 | 0.50000 | 0.51111 |
| EXP-001 | logistic:v1 | 0.58685 | 0.66116 | 0.33806 | 0.65610 | 0.62760 | 0.23817 |
| EXP-002 | logistic-woe-classic:v1 | 0.57172 | 0.66536 | 0.32048 | 0.65765 | 0.64294 | 0.23411 |
| EXP-003 | logistic-woe:v1 | 0.57155 | 0.66532 | 0.30606 | 0.65641 | 0.64246 | 0.23419 |
| EXP-004 | xgboost:v1 | 0.58383 | 0.66786 | 0.27325 | 0.69306 | 0.65715 | 0.23239 |
| EXP-005 | lightgbm:v1 | 0.58461 | 0.66998 | 0.31548 | 0.67684 | 0.66601 | 0.22874 |
| EXP-006 | catboost:v1 | 0.58620 | 0.66971 | 0.30081 | 0.68587 | 0.66582 | 0.22913 |
| EXP-007 | random-forest:v1 | 0.58212 | 0.66236 | 0.22123 | 0.90217 | 0.63490 | 0.24100 |

- LightGBM obtuvo el mayor F1 y el menor Brier. La diferencia de F1 con CatBoost fue 0,00027. Un único mes usado para ajustar los umbrales y comparar modelos no permite concluir que esa ventaja sea estable.
- A 0,5 ningún modelo superó la constante en F1. Con el corte seleccionado, LightGBM clasificó como positivas el 86,14 % de las filas, con 52,51 % de precisión y 92,52 % de sensibilidad.
- Las dos logísticas WoE quedaron a menos de 0,00005 de F1 entre sí. Preferir la cruzada como referencia por excluir las etiquetas del propio cliente al codificar el entrenamiento. Random Forest tuvo la mayor brecha de F1, 0,23981.
- **Propuesta** · Repetir LightGBM, CatBoost y logística WoE cruzada con otras semillas de muestreo y la misma validación. Revisar estabilidad y proporción de positivos antes de ajustar hiperparámetros. Mantener diciembre reservado.

### Brechas de generalización

- **T16 · R23–R24** · [Pruebas de cálculo](../../services/propensity/tests/evaluation/test_gaps.py) y [ronda sintética](../../services/propensity/tests/evaluation/test_rounds.py). Pasaron 147 pruebas con `uv run --locked --project services/propensity pytest services/propensity/tests -q -W error`.
- [Comando y artefactos](../../docs/experimentacion.md#comparar-brechas-de-generalización). La API de MLflow devolvió las seis brechas para las ocho ejecuciones. Se verificaron 48 valores contra las métricas base, sin duplicados. Las tablas y paneles coincidieron entre ejecuciones.
- En LightGBM, la brecha de F1 fue de 0,686 pp al corte elegido y 3,625 pp a 0,5. La brecha de ROC-AUC fue de 0,04744. La elección de umbral no afecta esta última.
- La recarga de candidatos exige la huella de código original. Antes de ampliar las métricas se conservó en `reports/003-experimentos/exploracion-v1-33bbefa6cdaf431aa96e9643f0c612b8-source.zip` una copia local de los archivos verificados contra `code.json`. Para recargar esos candidatos se requiere la versión original del código.

## Selección de variables históricas

- **T07 y T17 · R11, R25 y R26** · [Ejecución y filtro MLflow](../../docs/experimentacion.md#comparar-ventanas-históricas) · [Código](../../services/propensity/src/evaluation/selection.py) · [Pruebas](../../services/propensity/tests/evaluation/test_selection_round.py).
- Seis ejecuciones terminadas. Misma muestra de 70.696 filas de agosto a octubre y mismas 117.146 filas de noviembre. La repetición de EXP-005 coincide en perfil, filas, receta, parámetros y métricas comunes con la ronda inicial salvo tiempos.
- [Tabla completa](../../reports/003-experimentos/artifacts/4d7539fb303e4b4d93f4dd641cb77425/artifacts/comparison.csv) · [Distribuciones mensuales](../../reports/003-experimentos/artifacts/4d7539fb303e4b4d93f4dd641cb77425/artifacts/monthly.csv) · [Brechas](../../reports/003-experimentos/artifacts/4d7539fb303e4b4d93f4dd641cb77425/artifacts/gaps/dashboard.html). JS es la divergencia media de las variables de cada receta en noviembre frente al entrenamiento, en bits. Describe cambios de distribución y depende de las variables incluidas.

| Código | Configuración | Variables | F1 noviembre | Brecha F1 | ROC-AUC | AP | JS |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| EXP-005 | Referencia | 14 | 0.669979 | 0.006863 | 0.666011 | 0.645287 | 0.000825 |
| EXP-008 | Selección estadística | 11 | 0.669215 | 0.006474 | 0.661907 | 0.641961 | 0.000702 |
| EXP-009 | Seis meses | 4 | 0.660084 | 0.000047 | 0.629777 | 0.607363 | 0.000487 |
| EXP-010 | Tres meses | 4 | 0.659042 | -0.002959 | 0.624430 | 0.602595 | 0.000383 |
| EXP-011 | Seis meses, recencia y señales recientes | 9 | 0.670444 | 0.006165 | 0.665406 | 0.643567 | 0.001026 |
| EXP-012 | Reducida | 7 | 0.663186 | 0.008112 | 0.651978 | 0.636928 | 0.000724 |

### Decisión

- Usar EXP-011 como referencia provisional de la 004. Reduce cinco predictores y obtiene el mayor F1 observado. La diferencia frente a EXP-005 es de 0,0465 puntos porcentuales. EXP-005 conserva una ligera ventaja en ROC-AUC y precisión promedio. Un solo mes no demuestra superioridad estable.
- Con cuatro medidas, seis meses supera a tres en F1. En noviembre, el 86,93 % de filas tiene seis pagos mensuales observados, frente al 97,65 % con tres meses completos. Un pago observado puede ser cero. Contar meses permite distinguir ventanas incompletas.
- La distribución del pago medio de seis meses cambia menos frente al entrenamiento que la del pago del último mes en noviembre. La frecuencia positiva de seis meses cambia algo más que la de tres. La estabilidad depende de la medida.
- Pasar de EXP-011 a EXP-012 retira conjuntamente cuota reciente y pago relativo. El F1 cae 0,00726. No se identificó cuánto aporta cada una por separado.
- EXP-012 dependió de los resultados de noviembre. Todas las selecciones y umbrales son exploratorios.

## Cierre técnico

- 149 pruebas aprobadas con `uv run --locked --project services/propensity pytest services/propensity/tests -q -W error` y el [entorno local](../../docs/experimentacion.md#repetir-la-ronda-exploratoria).
- **T08** se mantiene como compromiso del cierre del modelo. No se congeló ningún candidato real ni se evaluó diciembre. Confirmar unidad, etiqueta, disponibilidad histórica y maduración antes de esa evaluación.
- [Siguiente especificación](../004-ingenieria-variables/spec.md). El objetivo F1 ≥ 0,715 requiere calificación externa de enero.
