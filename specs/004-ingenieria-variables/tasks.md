# Tareas — Feature 004 · Ingeniería y selección de variables históricas

[Requisitos](spec.md) · [Plan aprobado](plan.md)

## Trabajo

- [x] T01 · R01–R03, R07. Verificar fechas, calidad y cobertura. Reconstruir el perfil previo por cliente.
- [x] T02 · R04, R08–R09. Configurar WoE por rama, validar aislamiento y conservar evidencia de cada mapa.
- [x] T03 · R05, R10. Repetir EXP-011, ejecutar contrastes y revisar métricas e incertidumbre por población.
- [x] T04 · R06. Evaluar simplificación, verificar resultados y documentar la decisión.

## Evidencia

### Cobertura

- **T01 · R01–R03 y R07** · [Cruce](../../services/propensity/src/preparation/profiles.py) · [Auditoría local](../../reports/004-perfiles/7a535838f43b24c4d665cce6cb76770bb0ce0beea8e67496d4f56f64c87a2a5f/audit.json) · [Pruebas](../../services/propensity/tests/preparation/test_profiles.py).
- El diccionario define montos mensuales estimados. No confirma moneda común ni fecha de publicación. Se asumió comparabilidad de montos y disponibilidad de cada cierre al inicio del mes siguiente.
- Se revisaron 286.510 registros de julio a octubre. Dos compartían cliente y corte con datos incompatibles. Se excluyó ese corte para ese cliente. En septiembre se recuperaron 50.819 filas de obligaciones frente a las 50.820 del cruce preliminar.
- La cobertura se mide por fila de obligación. El máximo de seis meses se limita a la historia disponible desde julio. Un mismo cliente puede tener varias obligaciones.

| Mes | Filas de desarrollo | Perfil del mes anterior | Perfil histórico | Antigüedad válida | Ratio válido |
| --- | ---: | ---: | ---: | ---: | ---: |
| 202308 | 113531 | 26867 | 26867 | 26867 | 25303 |
| 202309 | 121185 | 28967 | 50819 | 50819 | 48147 |
| 202310 | 115923 | 28175 | 64836 | 64836 | 61638 |
| 202311 | 117146 | 27945 | 77508 | 77508 | 73779 |

- En noviembre hubo 39.638 filas sin perfil y otras 3.729 con perfil sin ratio válido. El crecimiento de cobertura entre agosto y noviembre hace que la ausencia de perfil sea una señal temporal potencial.
- El ingreso cero impide calcular el ratio. El egreso cero con ingreso positivo genera cero. Se conservaron valores extremos sin recorte, incluido un máximo de 43.000.000 en la fuente histórica. Verificar escalas y códigos antes de darles una interpretación económica.

### Verificaciones

- **T02 · R04, R08 y R09** · [Pruebas de WoE](../../services/propensity/tests/transformations/test_profile_woe.py). Las categorías con datos conservaron los mismos valores en EXP-014, EXP-015 y EXP-016 para los seis mapas de cada variable. EXP-015 aplicó cero a todos los faltantes. En su mapa completo, los WoE calculados de las ausencias fueron 0,011924 y 0,001393 para antigüedad y ratio.
- **T03 · R05 y R10** · [Pruebas de la ronda](../../services/propensity/tests/evaluation/test_profile_round.py) · [Conciliación real](../../services/propensity/tests/evaluation/check_profile_round.py). Se verificaron huellas y parámetros de EXP-011, matriz de confusión, umbral y F1. Se recargaron las seis ejecuciones y se reprodujeron los resultados por disponibilidad y los intervalos.
- Pasaron 157 pruebas con advertencias como errores. Repetir desde la raíz con el [entorno de LightGBM](../../README.md#repetir-la-ronda-exploratoria), las fuentes originales y los artefactos locales. La conciliación necesita el código y el entorno de esta ronda.

```bash
uv run --locked --project services/propensity pytest services/propensity/tests -q -W error
OPENBLAS_NUM_THREADS=1 uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_profile_round.py perfiles-v1-cd63c3160a4c47af9d39107adf9a349e
```

### Comparación de noviembre

[MLflow y reproducción](../../README.md#perfil-histórico-y-woe) · [Tabla completa](../../reports/003-experimentos/artifacts/b8a3c0a8b97b4a5aaec2952a58e6b4fb/artifacts/comparison.csv) · [Curvas](../../reports/003-experimentos/artifacts/b8a3c0a8b97b4a5aaec2952a58e6b4fb/artifacts/curves.html). Se usaron las mismas 70.696 filas de entrenamiento y 117.146 de validación. Cada receta emplea un solo umbral para ambos grupos.

| Ensayo | Perfil añadido | F1 | F1 con perfil | F1 sin perfil | Diferencia frente a EXP-011 | Intervalo del 95 % |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| EXP-011 | Ninguno | 0.670444 | 0.670587 | 0.670165 | 0.000000 | Referencia |
| EXP-013 | Faltantes nativos | 0.668037 | 0.667500 | 0.669056 | -0.002408 | [-0.004054, -0.000743] |
| EXP-014 | WoE observado | 0.668147 | 0.667657 | 0.669075 | -0.002298 | [-0.003895, -0.000734] |
| EXP-015 | WoE neutro | 0.668652 | 0.667842 | 0.670189 | -0.001793 | [-0.003234, -0.000319] |
| EXP-016 | WoE regularizado | 0.668191 | 0.667495 | 0.669516 | -0.002253 | [-0.003840, -0.000797] |
| EXP-017 | Solo disponibilidad | 0.669954 | 0.670307 | 0.669269 | -0.000490 | [-0.001363, 0.000328] |

- Los intervalos usan 1.000 remuestreos pareados de clientes de noviembre, semilla 42, con modelos y umbrales fijos. No corrigen la selección realizada sobre el mismo mes ni reflejan variabilidad del entrenamiento.
- EXP-015 obtuvo el mayor F1 entre las cuatro recetas con señales financieras. Frente a EXP-011 cambió 1.413 clasificaciones sin perfil y la probabilidad varió en promedio absoluto 0,02009 en ese grupo. El cero aplicado al WoE no garantiza igualdad de scores en dos modelos entrenados por separado.

## Cierre del incremento

- **T04 · R06** · Conservar EXP-011 con nueve variables. Ningún ensayo de perfil mejoró su F1. EXP-017 muestra una ligera mejora de ROC-AUC y precisión promedio, pero la diferencia de F1 incluye cero en el intervalo y la disponibilidad depende del mes.
- No se activaron EXP-018 y EXP-019 porque EXP-015 no superó la referencia. La comparación mide el aporte conjunto. Queda sin determinar qué ocurriría con cada señal por separado.
- No se congelaron candidatos ni se evaluó diciembre. El F1 OOT de enero requiere calificación externa. La [especificación](spec.md#segundo-incremento-completado--comportamiento-de-pago) recoge el contraste posterior.
- La copia verificada del código de la selección 003 se guardó en `reports/003-experimentos/seleccion-v1-d3d65bf3c91640d786346eb6f9a95127-source.zip`. La reproducción de EXP-011 usó su receta y parámetros guardados y entrenó una nueva instancia.

## Incremento 4.2 · Comportamiento histórico de pago

- [x] T05 · R01–R04, R12. Conciliar la fuente, la granularidad de pagos y los denominadores.
- [x] T06 · R13–R14. Probar dinámica, exclusión de la obligación objetivo y cortes temporales.
- [x] T07 · R05–R06, R11, R15. Reproducir EXP-011 y comparar los contrastes elegibles en MLflow.
- [x] T08 · R15. Conciliar resultados, documentar incertidumbre y decidir qué conservar.

### Auditoría y validación

- **T05 · R01–R04 y R12** · [Auditoría](../../services/propensity/src/evaluation/payment_audit.py) sobre los clientes de la muestra y de noviembre. La fuente coincide con la huella de `cuotas-pagos:v1`. Se inspeccionaron 1.549.308 registros de febrero a octubre, con 47 pagos excluidos por fechas posteriores al corte y dos filas de clave mensual ambigua.
- De 296.269 combinaciones de cliente y mes con varios pagos observados, 252.263 presentan importes diferentes. En esos casos 768.733 de 769.173 porcentajes comparables concuerdan con el importe dividido por la cuota, admitiendo redondeo a unidades porcentuales. Se acepta la atribución por obligación como supuesto exploratorio.
- Las marcas no equivalen a una clasificación exacta por montos. Solo 39.033 de 247.627 registros comparables con marca `IGUAL` tienen montos idénticos. Hubo 35.768 registros comparables con indicador de ajuste distinto de `NO`. No se usaron ajustes, marcas ni porcentajes como predictores. Las tasas describen cobertura aritmética de la cuota.
- **T06 · R13–R14** · [Pruebas de comportamiento](../../services/propensity/tests/preparation/test_payment_behavior.py). Se verificaron meses incompletos, sobrepagos, cuotas inválidas, interrupciones de racha, exclusión de la obligación objetivo y aislamiento de meses actuales y futuros.
- En noviembre hubo 98.596 filas con seis meses comparables, 18.106 con historia parcial y 444 sin soporte. Para otras obligaciones se obtuvo señal en 64.284 filas. En 52.617 no se observaron otras obligaciones y en 245 hubo otras sin montos comparables.
- **T07 · R05 y R11** · [Pruebas de ronda](../../services/propensity/tests/evaluation/test_payment_round.py). Pasaron 161 pruebas con el entorno de LightGBM y `uv run --locked --project services/propensity pytest services/propensity/tests -q -W error`.
- Se preservó la versión de código anterior comprobando sus huellas frente a las de la ronda de perfiles en `reports/003-experimentos/perfiles-v1-cd63c3160a4c47af9d39107adf9a349e-source.zip`.

### Comparación de pagos

- **T07–T08 · R05, R06, R11 y R15** · [Ronda y comandos](../../README.md#comportamiento-histórico-de-pago) · [Auditoría local](../../reports/004-pagos/94f14b9ffb1a00ba42da7057bb6a4fa37904572750cc71e06bf12bd1bfdabf22/audit.json) · [Tabla completa](../../reports/003-experimentos/artifacts/3fc037aae1104309af5684f18ee7121c/artifacts/comparison.csv).
- Mismas 70.696 filas de entrenamiento y 117.146 de noviembre. La referencia coincide en huellas de selección, parámetros del estimador, matriz de confusión, corte y F1. Las diez recargas reprodujeron los scores de validación.
- Diferencias en escala F1 frente a EXP-011. Intervalos percentiles del 95 % con 1.000 remuestreos pareados por cliente, semilla 42. Mantienen los cortes elegidos en noviembre y no corrigen la selección entre recetas.

| Ensayo | Cambio | F1 validación | Brecha F1 | Diferencia | Intervalo |
| --- | --- | ---: | ---: | ---: | ---: |
| EXP-011 | Referencia | 0.670444 | 0.006165 | 0.000000 | Referencia |
| EXP-020 | Sin cuota reciente | 0.669202 | 0.005707 | -0.001243 | [-0.002113, -0.000388] |
| EXP-021 | Sin pago relativo reciente | 0.669619 | 0.007375 | -0.000825 | [-0.001710, +0.000054] |
| EXP-022 | Sustituir frecuencia positiva por cobertura | 0.669033 | 0.007870 | -0.001411 | [-0.002382, -0.000452] |
| EXP-023 | Añadir cobertura | 0.669947 | 0.006171 | -0.000497 | [-0.001254, +0.000261] |
| EXP-024 | Pagos parciales | 0.670757 | 0.005716 | 0.000313 | [-0.000398, +0.001016] |
| EXP-025 | Racha | 0.670440 | 0.008393 | -0.000005 | [-0.000841, +0.000835] |
| EXP-026 | Dispersión | 0.670790 | 0.008215 | 0.000346 | [-0.000692, +0.001337] |
| EXP-027 | Cambio reciente | 0.669717 | 0.006615 | -0.000727 | [-0.001660, +0.000206] |
| EXP-028 | Otras obligaciones | 0.673505 | 0.012058 | 0.003060 | [+0.001209, +0.004781] |

[Conciliación de MLflow](../../services/propensity/tests/evaluation/check_payment_round.py) desde la raíz. Verifica las diez recetas resueltas, las huellas de los candidatos, la auditoría, los totales por grupo y el F1 desde la matriz de confusión.

```bash
uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_payment_round.py pagos-v1-1746540111c3425eb6d53a49caf3ef32
```

### Decisión del incremento 4.2

- Mantener EXP-011 como control y priorizar EXP-028 con diez predictores para confirmación. La mejora de 0,306 puntos porcentuales es la única positiva cuyo intervalo excluye cero. El ROC-AUC sube de 0,66541 a 0,67251. La brecha de F1 aumenta de 0,62 a 1,21 puntos porcentuales.
- El corte pasa de 0,31164 a 0,32415. La precisión pasa de 52,43 % a 53,51 % y la sensibilidad de 92,97 % a 90,86 %. El porcentaje clasificado positivo baja de 86,69 % a 83,02 %.
- Al retirar cuota reciente disminuye el F1. La retirada del pago relativo tiene un efecto incierto. Sustituir la frecuencia de pago positivo por cobertura reduce el F1. Conservar ambas frecuencias en EXP-023 mejora 0,000914 frente a EXP-022, sin superar EXP-011.
- La cobertura de otras obligaciones existe en el 54,88 % de las filas. Falta aislar el efecto de disponibilidad, cantidad de obligaciones y comportamiento. El análisis por historia completa, parcial y ausente corresponde a la obligación objetivo.
- Sin combinaciones adicionales ni congelación. Diciembre y enero se mantienen reservados. No hay una medición OOT local.

## Incremento 4.3 · Aceptación previa y organización de MLflow

- [x] T09 · R16–R17. Inventariar, respaldar, ensayar y verificar copias en MLflow.
- [x] T10 · R18–R19. Construir cortes anteriores y auditar recurrencia y exposición.
- [x] T11 · R20. Reproducir controles y medir el aporte de aceptación y otras obligaciones.
- [x] T12 · R16–R20. Conciliar resultados, documentar decisiones y limitaciones.

### Evidencia de la 4.3

- T09 · Preservamos el código de pagos en `reports/003-experimentos/pagos-v1-1746540111c3425eb6d53a49caf3ef32-source.zip`. El [manifiesto](../../reports/004-mlflow/004c4819adef9a15277452683eebf7bab8753605f96cf00647a2718d3782d67a/manifest.json) relaciona 30 originales con sus copias. Conciliamos 1.722 registros de métricas y los artefactos. El segundo intento reutilizó las copias. Sin versiones registradas. La API mostró 8, 6, 6 y 10 copias en los destinos 01 a 04.
- T10 · [Auditoría](../../reports/004-historia/bdb22a965d0996c39302b01cbbc43278b68a734c38d94b3a3e1e9eced5ce7c4b/audit.json) y [transiciones](../../reports/004-historia/bdb22a965d0996c39302b01cbbc43278b68a734c38d94b3a3e1e9eced5ce7c4b/transitions.csv). De 332.228 cliente-mes entre agosto y noviembre, 11.413 presentaron varios códigos. Se preservó la coexistencia. Ningún código desconocido ni discrepancia con la etiqueta binaria.
- En noviembre hubo 56.447 filas sin antecedentes, 28.224 solo con oferta desconocida y 32.475 con exposición conocida. Las transiciones por cliente cuentan una vez cada mes. En los diagnósticos por obligación se conserva cada fila objetivo.
- Con un mes previo de exposición y oferta conocida en noviembre, aceptaron 6.933 de 7.779 clientes con aceptación anterior (89,12 %) y 888 de 1.486 sin ella (59,76 %). Con dos meses fueron 1.390 de 1.668 y 106 de 229. Son asociaciones condicionadas a la exposición. La etiqueta del concurso incluye interés y mantiene la oferta desconocida como cero.
- T11 · 70.696 filas de agosto a octubre y 117.146 de noviembre. LightGBM con semilla 42. Los cuatro controles reprodujeron los umbrales, matrices y F1 históricos. 17 entrenamientos, sin omisiones. El intervalo corresponde a la diferencia contra el control indicado, con 1.000 remuestreos pareados de clientes a umbrales fijos. La brecha es F1 de entrenamiento menos F1 de noviembre al mismo corte.

| EXP | Cambio | Control | F1 noviembre | Brecha | Diferencia | IC 95 % |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 011 | Referencia | 011 | 0.670444 | 0.006165 | +0.000000 | [+0.000000, +0.000000] |
| 028 | Cobertura de otras | 011 | 0.673505 | 0.012058 | +0.003060 | [+0.001209, +0.004781] |
| 029 | Aceptación | 028 | 0.675147 | 0.014867 | +0.001642 | [+0.000098, +0.003344] |
| 030 | Meses expuestos | 028 | 0.676628 | 0.015268 | +0.003123 | [+0.001038, +0.005133] |
| 031 | Aceptación dada exposición | 030 | 0.676261 | 0.014455 | -0.000367 | [-0.001386, +0.000702] |
| 032 | Tasa mensual | 028 | 0.675168 | 0.014959 | +0.001663 | [+0.000128, +0.003279] |
| 033 | Recencia | 028 | 0.675970 | 0.010561 | +0.002465 | [+0.000762, +0.004217] |
| 034 | Aceptación en otras | 028 | 0.674902 | 0.011592 | +0.001397 | [-0.000092, +0.003062] |
| 035 | Interés | 028 | 0.675976 | 0.012413 | +0.002471 | [+0.000975, +0.004196] |
| 036 | Rechazo | 028 | 0.675668 | 0.016329 | +0.002164 | [+0.000545, +0.003938] |
| 037 | Aplicación | 028 | 0.676945 | 0.010061 | +0.003440 | [+0.001917, +0.005139] |
| 038 | Aceptación hasta M−2 | 028 | 0.672091 | 0.012357 | -0.001414 | [-0.003010, +0.000181] |
| 039 | Disponibilidad | 011 | 0.672776 | 0.010262 | +0.002331 | [+0.000919, +0.003625] |
| 040 | Cantidad | 011 | 0.672153 | 0.014971 | +0.001708 | [-0.000642, +0.003722] |
| 041 | Cobertura dada cantidad | 040 | 0.672397 | 0.015177 | +0.000245 | [-0.001719, +0.002107] |
