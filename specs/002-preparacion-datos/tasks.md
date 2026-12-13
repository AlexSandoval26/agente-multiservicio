# Tareas — Feature 002

[Requisitos](spec.md) · [Plan de ejecución](plan.md)

## Trabajo

- [x] T01 · R01. Validar claves, población y etiqueta.
- [x] T02 · R02, R04. Preparar los históricos y registrar exclusiones.
- [x] T03 · R03, R04. Calcular variables por mes calendario.
- [x] T04 · R05, R06. Separar periodos y conciliar enero por ID.
- [x] T05 · R07. Publicar versiones sin sobrescritura, verificar integridad y repetir la preparación.
- [x] T06 · R01–R07. Ejecutar pruebas y validar las fuentes locales.

## Evidencia de preparación

Versión validada para experimentos con Python 3.12.16 y Pandas 3.1.2

```text
d8f20f55fbd577e7ee95ba3b94a597c8c1a1ba4fda5bfe8c779e6b693a193fa9
```

[Manifiesto local](../../data/prepared/d8f20f55fbd577e7ee95ba3b94a597c8c1a1ba4fda5bfe8c779e6b693a193fa9/manifest.json) · [Código](../../services/propensity/src/) · [Pruebas](../../services/propensity/tests/)

| Archivo | Periodo | Filas | Etiqueta 1 | Sin pago observado en seis meses |
| --- | --- | ---: | ---: | ---: |
| train.csv | Agosto–octubre de 2023 | 350.639 | 168.456 | 676 |
| validation.csv | Noviembre de 2023 | 117.146 | 57.271 | 187 |
| test.csv | Diciembre de 2023 | 100.466 | 47.041 | 115 |
| oot.csv | Enero de 2024 | 112.549 | Sin etiqueta | 195 |

- T01 y T04. `check_prepared.py` concilió las claves y etiquetas de las 568.251 filas de desarrollo. Verificó las 112.549 de enero y su orden en la plantilla.
- T02. De 4.855.035 filas históricas se descartó el importe de pago en 661 por fechas posteriores al corte. Se omitieron 16 claves mensuales ambiguas con 32 filas en total. Los controles pueden solaparse.
- T03. `test_features.py` verificó las 14 variables, las ventanas, los meses ausentes, las fechas y la distinción entre cero y desconocido.
- T05. `prepare.py` con bloques de 100.000 y `--chunk-size 175000` produjo la misma versión. `--verify` comprobó sus cuatro archivos. `test_prepare.py` cubrió cambios de fuente, corrupción y fallos de escritura.
- T06. Pasaron las 45 pruebas del servicio con `pytest services/propensity/tests -q -W error` mediante uv.

Usar la carpeta de la versión validada. Los archivos sin versión de `data/prepared/preliminar/` quedan fuera de los experimentos. La disponibilidad real al corte y la interpretación de la respuesta siguen pendientes de confirmación. El rendimiento predictivo todavía no se ha medido.

## Validación estadística

- [x] T07 · R08. Verificar la versión y conciliar las frecuencias y estadísticas mensuales.
- [x] T08 · R09. Medir estabilidad con intervalos de entrenamiento y explicar los cambios por intervalo.
- [x] T09 · R10. Comparar asociación y tasas de respuesta entre agosto y noviembre.
- [x] T10 · R11. Medir redundancia y cobertura de las filas completas en entrenamiento.
- [x] T11 · R12. Generar recomendaciones y publicar el informe local desde los resultados agregados.
- [x] T12 · R08–R12. Probar casos sintéticos, aislamiento temporal, reproducción y navegación en el HTML.

[Informe interactivo local](../../reports/002-validacion/d8f20f55fbd577e7ee95ba3b94a597c8c1a1ba4fda5bfe8c779e6b693a193fa9/report.html) · [Métricas](../../reports/002-validacion/d8f20f55fbd577e7ee95ba3b94a597c8c1a1ba4fda5bfe8c779e6b693a193fa9/metrics.json) · [Reproducción](plan.md#ejecución-y-comprobaciones)

### Resultados de la versión validada

- **T07.** Los conteos por intervalo y clase concilian para los 14 predictores. Se analizaron 350.639 filas de entrenamiento y 117.146 de noviembre. Las 112.549 de enero se resumen aparte.
- **T08.** El mayor cambio entre entrenamiento y noviembre por ambas medidas se observó en `pago_relativo_1m`, con PSI de 0,01569 y divergencia de Jensen-Shannon de 0,00282 bits. Se comparan magnitudes sin umbral de alerta.
- **T09.** `frecuencia_pago_positivo_6m` obtuvo el mayor IV en cada mes. La tabla compara las tasas de etiqueta 1 en los dos extremos de la frecuencia, según los meses con pago observado.

| Periodo | IV | Punto-biserial | Spearman | Ningún pago positivo | Pago positivo en todos los meses observados |
| --- | ---: | ---: | ---: | ---: | ---: |
| Agosto | 0,1875 | 0,2092 | 0,2055 | 26,48 % | 60,63 % |
| Septiembre | 0,1606 | 0,1949 | 0,1919 | 29,37 % | 60,61 % |
| Octubre | 0,1821 | 0,2027 | 0,2055 | 27,36 % | 60,36 % |
| Noviembre | 0,1826 | 0,2036 | 0,2066 | 30,30 % | 62,17 % |

- **T10.** `cuota_media_3m` y `cuota_media_6m` presentan la mayor correlación de Pearson (0,9699) y de Spearman (0,9792). Comparar su aporte por separado en modelado. El VIF usa 322.218 filas completas de entrenamiento (91,89 %).
- **T11.** Se proponen 11 variables para experimentar y tres para revisar. La correlación punto-biserial de `pago_relativo_1m` y `cambio_pago_3m` cambia de signo cerca de cero. `meses_pago_observado_3m` pierde toda variación en la muestra del VIF. Ninguna variable se eliminó.
- **T12.** Pasaron 54 pruebas del servicio, incluidos los casos de aislamiento temporal y recuperación ante fallos de publicación. Chromium 160.0.8195.19 verificó cinco secciones y seis gráficos en escritorio y móvil sin errores ni solicitudes externas.
- **Reproducción.** Dos ejecuciones produjeron archivos idénticos al comparar con `cmp`. SHA-256 de `metrics.json` · `a9d32b4ed0ff0b25bb9f8a42d3c72d342f1c47417bf02bfb03c0dbf2a49bcc78`. SHA-256 de `report.html` · `bed7c6f8c7e96d8f482cb4bb140a7d57689b963f87bd2f4ff5f2e94b2a102d47`.

La comparación es descriptiva. Un mismo cliente puede contribuir varias filas. Solo noviembre permite contrastar los patrones fuera del entrenamiento con etiqueta. El IV individual no mide el aporte adicional al F1.
