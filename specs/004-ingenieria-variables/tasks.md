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
- Pasaron 157 pruebas con advertencias como errores. Repetir desde la raíz con el [entorno de LightGBM](../../docs/experimentacion.md#repetir-la-ronda-exploratoria), las fuentes originales y los artefactos locales. La conciliación necesita el código y el entorno de esta ronda.

```bash
uv run --locked --project services/propensity pytest services/propensity/tests -q -W error
OPENBLAS_NUM_THREADS=1 uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_profile_round.py perfiles-v1-cd63c3160a4c47af9d39107adf9a349e
```

### Comparación de noviembre

[MLflow y reproducción](../../docs/experimentacion.md#perfil-histórico-y-woe) · [Tabla completa](../../reports/003-experimentos/artifacts/b8a3c0a8b97b4a5aaec2952a58e6b4fb/artifacts/comparison.csv) · [Curvas](../../reports/003-experimentos/artifacts/b8a3c0a8b97b4a5aaec2952a58e6b4fb/artifacts/curves.html). Se usaron las mismas 70.696 filas de entrenamiento y 117.146 de validación. Cada receta emplea un solo umbral para ambos grupos.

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

- **T07–T08 · R05, R06, R11 y R15** · [Ronda y comandos](../../docs/experimentacion.md#comportamiento-histórico-de-pago) · [Auditoría local](../../reports/004-pagos/94f14b9ffb1a00ba42da7057bb6a4fa37904572750cc71e06bf12bd1bfdabf22/audit.json) · [Tabla completa](../../reports/003-experimentos/artifacts/3fc037aae1104309af5684f18ee7121c/artifacts/comparison.csv).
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

### Decisión del incremento 4.3

- EXP-037 tiene el mayor F1 observado y menor brecha que EXP-028. Mantenerla como candidata de 11 variables. Solo el mes de respuesta consta en el diccionario. Falta saber si la aplicación ya era conocida al cierre. Mantener EXP-028 como referencia sin usar respuestas anteriores.
- EXP-030 mejora sobre EXP-028, pero exposición puede reflejar la política de oferta. EXP-031 añade aceptación y su intervalo incluye cero. Preferir el conteo solo en este contraste. EXP-029 supera a EXP-038 en 0,003056 [0,000994, 0,005141]. Al retrasar la historia hay apenas 2.276 filas con dato en entrenamiento. El contraste de retraso se hizo sobre aceptación, no sobre aplicación.
- La recencia tiene el mayor ROC-AUC observado (0,690474). No acumular recencia, tasa, interés, rechazo ni indicadores de aceptación sin demostrar aporte adicional. La aceptación en otras obligaciones tiene un intervalo compatible con cero.
- La disponibilidad sola aporta frente a EXP-011. EXP-041 frente a EXP-028 cambia el F1 en −0,001107 [−0,003343, 0,000905]. No añadir la cantidad. El aporte adicional de la cobertura controlando por cantidad es incierto.
- Los intervalos no corrigen las comparaciones múltiples ni la selección de umbrales en noviembre. No se establece superioridad definitiva entre las candidatas. Diciembre y enero siguen reservados. No se ha medido el objetivo OOT de 0,715.

T12 · [Conciliación](../../services/propensity/tests/evaluation/check_history_round.py) de recetas, candidatos, grupos, métricas y gráficos. Desde la raíz, con el [entorno de LightGBM](../../docs/experimentacion.md#repetir-la-ronda-exploratoria) y la versión de código de la ronda.

```bash
uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_history_round.py acceptance-v1-96b16fc3b57248d1b735db209d92dfed customer-v1-ad55df803a0749bb80e9a8db0bce0c02
```

Verificación local con `uv run --locked --project services/propensity pytest services/propensity/tests -q -W error --tb=short` · 165 pruebas superadas. La API de MLflow confirmó 12 ejecuciones completas de aceptación y 5 de otras obligaciones. La copia local del código de ambas rondas se conserva en `reports/003-experimentos/acceptance-v1-96b16fc3b57248d1b735db209d92dfed-source.zip`.

## Incremento 4.4 · Evaluación de variables restantes

- [x] T13 · R01–R03, R21. Inventariar campos, verificar cortes y generar auditoría por variable.
- [x] T14 · R05–R06, R20–R22. Reproducir controles y contrastar las variables elegibles en MLflow.
- [x] T15 · R06, R22. Medir combinaciones y retiradas. Conciliar métricas, resultados y decisión.

### Resultados de la 4.4

- T13 · [Inventario y auditoría](../../reports/004-restantes/d87c4c834084edcadd0c09cd2811f627949320983d44e40b84a420a6c28d7bc3/audit.json) de 106 campos de cuatro fuentes. Se contrastaron 61 variables, con variantes WoE para importes de perfil. Agosto carece de registros previos de mora y gestión en la fuente de desarrollo.
- La cobertura de los días de mora del cierre anterior fue 31.189 de 117.146 filas de noviembre. La media de hasta tres meses cubrió 46.972 filas e hizo un F1 menor que EXP-028. La reconstrucción conserva la ausencia de datos en cada corte.
- Los tres scores y el lote quedaron fuera por falta de fechas verificables de cálculo, disponibilidad y entrenamiento. La propensión de pago cruzó en 116.645 filas de noviembre. Seis campos de aplicación y respuesta de la gestión se auditaron y quedaron fuera por maduración sin documentar.
- T14 · 75 entrenamientos en [MLflow](http://127.0.0.1:5000/#/experiments/8). Coinciden las 70.696 filas de entrenamiento y 117.146 de validación con los controles. Se reprodujeron EXP-028 y EXP-037. [Recetas y resultados](../../reports/004-restantes/d87c4c834084edcadd0c09cd2811f627949320983d44e40b84a420a6c28d7bc3/restantes-v1-7e4c0e63ecfe4bbaaafabc6b42cc5267.json) · [Tabla](../../reports/003-experimentos/artifacts/620e78009e8945adb16d6b0c9576835b/artifacts/comparison.csv) · [Brechas](../../reports/003-experimentos/artifacts/620e78009e8945adb16d6b0c9576835b/artifacts/gaps/dashboard.html).
- EXP-109 retrasó la aplicación a M−2. Frente a EXP-037, la diferencia fue −0,006629 con intervalo [−0,008695, −0,004665]. La cobertura de entrenamiento con M−2 fue de 2.276 filas. La fecha de publicación de la aplicación sigue pendiente.

| EXP | Cambio | Control | Predictores | F1 train | F1 validación | Brecha | IC 95 % del cambio |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 028 | Referencia de cobertura | 028 | 10 | 0.685563 | 0.673505 | 0.012058 | [+0.000000, +0.000000] |
| 037 | Aplicación M−1 | 028 | 11 | 0.687006 | 0.676945 | 0.010061 | [+0.001917, +0.005139] |
| 045 | Días de mora al cierre anterior | 028 | 11 | 0.690030 | 0.677346 | 0.012684 | [+0.002668, +0.005091] |
| 067 | Mejor gestión anterior | 028 | 11 | 0.693895 | 0.679856 | 0.014039 | [+0.004569, +0.008227] |
| 094 | Segmento del perfil | 028 | 11 | 0.689859 | 0.675653 | 0.014206 | [+0.000382, +0.003761] |
| 104 | Producto histórico | 028 | 11 | 0.692834 | 0.679964 | 0.012870 | [+0.005315, +0.007624] |
| 109 | Aplicación M−2 | 028 | 11 | 0.684485 | 0.670316 | 0.014169 | [-0.004858, -0.001474] |
| 110 | Producto y mejor gestión | 104 | 12 | 0.702450 | 0.686710 | 0.015741 | [+0.004757, +0.008628] |
| 111 | Añadir días de mora | 110 | 13 | 0.704844 | 0.689420 | 0.015423 | [+0.001499, +0.003823] |
| 112 | Añadir segmento al EXP-111 | 111 | 14 | 0.707559 | 0.690904 | 0.016655 | [-0.000276, +0.003139] |
| 113 | Retirar producto | 111 | 12 | 0.696478 | 0.681651 | 0.014827 | [-0.009320, -0.006294] |
| 114 | Retirar mejor gestión | 111 | 12 | 0.698163 | 0.683640 | 0.014523 | [-0.007584, -0.003865] |
| 115 | Retirar días de mora | 111 | 12 | 0.702450 | 0.686710 | 0.015741 | [-0.003823, -0.001499] |

### Decisión del incremento 4.4

- T15 · Priorizar EXP-111 con 13 variables. Producto histórico y mejor gestión usan WoE neutro. Los días de mora usan faltantes nativos. Su F1 de noviembre sube 0,015916 frente al control EXP-028. El F1 a 0,5 sube de 0,599828 a 0,637644. La brecha aumenta de 0,012058 a 0,015423.
- El máximo observado fue EXP-112. El intervalo del aporte de segmento incluye cero. Retener la receta de 13 variables, en la que quitar cualquiera de las tres incorporaciones redujo el F1 en el contraste pareado.
- Confirmar la fecha efectiva de disponibilidad de la mejor gestión y la mora. EXP-114 obtuvo 0,683640 con producto y mora, y permite prescindir de la señal de gestión si su disponibilidad no se verifica. Los intervalos no ajustan por contrastes múltiples y usan el umbral seleccionado en el mismo noviembre.
- Diciembre y enero continúan reservados. El objetivo F1 OOT de 0,715 sigue pendiente de la calificación externa.

[Verificación reproducible](../../services/propensity/tests/evaluation/check_remaining_round.py) desde la raíz con el entorno de LightGBM.

```bash
uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_remaining_round.py restantes-v1-7e4c0e63ecfe4bbaaafabc6b42cc5267
```

La verificación recargó los 75 candidatos y concilió las métricas, los controles y los artefactos. Pasaron 168 pruebas con `pytest -q -W error --tb=short`. Se preservó el código ejecutado en `reports/003-experimentos/restantes-v1-7e4c0e63ecfe4bbaaafabc6b42cc5267-source.zip`.

## Incremento 4.5 · Mapa de IV y combinaciones

- [x] T16 · R23. Conciliar cobertura, categorías, IV y estabilidad mensual.
- [x] T17 · R24. Reproducir EXP-111 y verificar los contrastes en MLflow.

### Resultados del incremento 4.5

- T16 · [Mapa interactivo](../../reports/004-iv/c1e70f5047a3ddfd13bc0d63ab8cdbbc4a30dda597900f1242f8bb8b6553ed32/mapa-iv.html) de 71 variables. Las 31 tablas WoE previas concilian con el IV aplicado. Frecuencia de pago positivo a seis meses lidera con 0,173986. La mejor gestión anterior aporta IV 0,103098 y la posterior 0,123258. Al sustituir la primera por la segunda el F1 baja.
- En producto, las categorías observadas con una sola clase representan 4 filas de entrenamiento y el 0,31 % del IV aplicado. En CIIU son 303 filas y el 32,77 %. El valor agregado de CIIU requiere especial cautela. Revisar [soporte por grupo](../../reports/004-iv/c1e70f5047a3ddfd13bc0d63ab8cdbbc4a30dda597900f1242f8bb8b6553ed32/categorias.csv) y [dependencia](../../reports/004-iv/c1e70f5047a3ddfd13bc0d63ab8cdbbc4a30dda597900f1242f8bb8b6553ed32/dependencia.csv).
- T17 · [MLflow](http://127.0.0.1:5000/#/experiments/9) y [tabla completa](../../reports/003-experimentos/artifacts/9c1822180a4940b580ad00f286613364/artifacts/comparison.csv). Diferencias frente a EXP-111 sobre 117.146 filas de noviembre. Umbrales elegidos en el mismo mes, con 1.000 remuestreos pareados por cliente.

| EXP | Cambio | F1 train | F1 noviembre | Brecha | IC 95 % del cambio |
| --- | --- | ---: | ---: | ---: | --- |
| 111 | Control | 0.704844 | 0.689420 | 0.015423 | [+0.000000, +0.000000] |
| 116 | Aplicativo por producto | 0.701707 | 0.687945 | 0.013762 | [-0.002679, -0.000347] |
| 117 | Segmento por producto | 0.702491 | 0.685334 | 0.017157 | [-0.006041, -0.002179] |
| 118 | Gestión posterior por mejor gestión | 0.704364 | 0.685811 | 0.018552 | [-0.005361, -0.001831] |
| 119 | Banca por gestión | 0.702264 | 0.684503 | 0.017761 | [-0.006680, -0.003255] |
| 120 | Mora máxima por mora al cierre | 0.704427 | 0.686224 | 0.018203 | [-0.004521, -0.001834] |
| 121 | Aplicativo y gestión posterior | 0.701237 | 0.682997 | 0.018240 | [-0.008155, -0.004620] |
| 122 | Segmento y gestión posterior | 0.698629 | 0.681519 | 0.017111 | [-0.010271, -0.005558] |
| 123 | Añadir vencido sobre saldo | 0.707967 | 0.690331 | 0.017636 | [-0.000134, +0.002045] |
| 124 | Añadir primera alternativa | 0.705477 | 0.690728 | 0.014749 | [+0.000131, +0.002499] |
| 125 | Añadir segmento de obligación | 0.711903 | 0.691743 | 0.020160 | [+0.000432, +0.004168] |

### Decisión del incremento 4.5

EXP-125 queda como candidata exploratoria por F1. El segmento procede de la maestra de pagos del mes anterior. EXP-124 presenta una brecha menor con 14 predictores. Los intervalos comparan cada receta con EXP-111 y carecen de ajuste por selección múltiple. La fecha de disponibilidad de gestión y mora sigue pendiente. El objetivo 0,715 requiere calificación externa.

Pasaron 170 pruebas. El verificador recargó los 11 candidatos y concilió las métricas y las tablas de IV.

```bash
uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_iv_round.py iv-v1-c6e80b66e43349d5a0339cde5cb0bad3
```

## Cierre de la Feature 004

- [x] T18 · R01–R06, R19, R25. Reconstruir EXP-125, revisar las 14 señales y registrar la decisión de negocio.
- [Verificador](../../services/propensity/tests/evaluation/check_business.py) · [Tasas por grupo](../../reports/004-iv/c1e70f5047a3ddfd13bc0d63ab8cdbbc4a30dda597900f1242f8bb8b6553ed32/9c1822180a4940b580ad00f286613364/business.csv) · [Contrastes mensuales](../../reports/004-iv/c1e70f5047a3ddfd13bc0d63ab8cdbbc4a30dda597900f1242f8bb8b6553ed32/9c1822180a4940b580ad00f286613364/contrasts.csv) · [Permutaciones](../../reports/004-iv/c1e70f5047a3ddfd13bc0d63ab8cdbbc4a30dda597900f1242f8bb8b6553ed32/9c1822180a4940b580ad00f286613364/permutation.csv).

### Auditoría de negocio

Los datos de pago y de otras obligaciones usan los seis meses anteriores para históricos, el mes anterior para importes recientes y los dos anteriores para el cambio de cuota. Producto y segmento proceden de la maestra de pagos del mes anterior. Mora y primera mejor gestión usan la misma combinación de cliente y obligación del mes anterior. Ambas tienen dato en 31.189 de 117.146 filas de noviembre. La fecha de publicación efectiva sigue pendiente.

La tabla compara grupos por obligación. La aceptación de noviembre divide aceptaciones explícitas por exposiciones conocidas. La columna de estabilidad cuenta los meses con el mismo sentido de diferencia que noviembre entre los meses comparables. Agosto carece de antecedentes de mora y gestión. Para variables numéricas se comparan los intervalos extremos de entrenamiento, incluyendo el cero como origen en pagos, frecuencia, meses observables y cobertura. Las categorías se indican en la última columna. Estos extremos permiten revisar dirección y estabilidad, sin suponer una relación monótona en todos los intervalos.

La caída de F1 es el promedio de cinco permutaciones individuales en noviembre, con semilla 42 y corte 0,335681 de EXP-125. Mide sensibilidad del modelo ajustado. Una variable relacionada con otras puede tener un aporte compartido. Las retiradas con reentrenamiento se documentan en la 4.4.

| Señal | IV train | Aceptación de ambos grupos | Meses | Caída F1 | Hipótesis y lectura |
| --- | ---: | ---: | ---: | ---: | --- |
| Meses con pagos observables | 0.0184 | 86.8% → 86.7% | 4/4 | 0.00074 | Cobertura del historial. Solo 76 ofertas conocidas con cero meses en noviembre. |
| Pago medio | 0.1370 | 74.9% → 87.4% | 4/4 | 0.00617 | La actividad de pago puede acompañar una mayor disposición. |
| Frecuencia de pago positivo | 0.1740 | 74.9% → 90.0% | 4/4 | 0.01543 | La regularidad anticipa una mayor aceptación. |
| Cuota media | 0.0355 | 79.9% → 83.2% | 4/4 | 0.00184 | La carga habitual contextualiza la necesidad de una alternativa. |
| Meses desde el último pago positivo | 0.0492 | 89.5% → 72.9% | 4/4 | 0.00133 | Más tiempo sin pagar puede indicar menor capacidad de acuerdo. |
| Cuota anterior | 0.0639 | 80.6% → 83.5% | 4/4 | 0.00958 | La carga reciente contextualiza el incentivo para negociar. |
| Pago anterior | 0.0966 | 81.5% → 88.7% | 4/4 | 0.00053 | Actividad reciente. Sensibilidad baja junto al pago relativo. |
| Pago sobre cuota | 0.0994 | 81.4% → 89.1% | 4/4 | 0.00617 | El abono relativo refleja intensidad de pago. El extremo alto incluye sobrepagos. |
| Cambio de cuota | 0.0193 | 86.0% → 83.1% | 4/4 | 0.00533 | Un aumento puede provocar más gestión. La aceptación y la etiqueta divergen. |
| Cobertura de otras obligaciones | 0.0405 | 80.1% → 89.4% | 4/4 | 0.01810 | El cumplimiento en otras obligaciones puede trasladarse a la actual. |
| Días de mora | 0.0232 | 87.8% → 76.1% | 3/3 | 0.01459 | Una mora avanzada puede dificultar el acuerdo. |
| Producto | 0.0566 | 91.6% → 82.9% | 4/4 | 0.01927 | El tipo de crédito condiciona las opciones. Tarjeta frente a libre inversión. |
| Primera mejor gestión | 0.1031 | 46.6% → 94.9% | 3/3 | 0.01090 | Una aceptación previa puede repetirse. Rechazo frente a aceptación. |
| Segmento histórico | 0.0571 | 87.1% → 83.3% | 4/4 | 0.01510 | La mezcla de ofertas puede variar. Personal frente a Personal Plus. |

### Decisión de cierre

- EXP-125 queda como candidata exploratoria para la etiqueta suministrada. Añadir segmento a EXP-111 mejora el F1 en 0,002323 y eleva la brecha de 0,015423 a 0,020160. EXP-111 es la referencia de 13 variables y EXP-124 la alternativa con menor brecha entre las dos de 14. El pago anterior y la cobertura temporal muestran las menores sensibilidades por permutación. Su retirada conjunta sigue sin medirse.
- La primera mejor gestión previa distingue aceptación (4.225 de 4.451), interés (693 de 1.460) y rechazo (208 de 446) entre ofertas conocidas en noviembre. Los dos últimos tienen aceptación similar, aunque la etiqueta suministrada alcanza 60,9 % y 33,3 %. EXP-125 utiliza la primera mejor gestión del mes anterior. La gestión posterior quedó descartada.
- El cambio de cuota muestra direcciones opuestas entre etiqueta y aceptación en los cuatro meses. En noviembre, el grupo de mayores aumentos tiene 8,7 puntos porcentuales más de positivos y 2,8 puntos menos de aceptación frente al de mayores caídas. En segmento cambia el orden de la etiqueta entre meses. Los meses observados reflejan cobertura. Evitar interpretar estas señales como disposición intrínseca del cliente.
- El cierre cubre la ingeniería y selección exploratoria. Para un uso operativo se requiere verificar disponibilidad y maduración de las fuentes y definir si el objetivo de negocio incluye interés. Noviembre ya intervino en la selección de umbrales y variables. Diciembre queda reservado y la meta externa de enero de 0,715 sigue pendiente.

Se reprodujo F1 0,691743. Pasaron 170 pruebas y se conciliaron las 11 ejecuciones de la ronda de IV. Ejecutar desde la raíz con el entorno de LightGBM y los artefactos locales de la ronda.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_business.py
```
