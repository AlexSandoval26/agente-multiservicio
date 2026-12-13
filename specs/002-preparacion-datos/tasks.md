# Tareas — Feature 002

[Requisitos](spec.md) · [Plan de ejecución](plan.md)

## Trabajo

- [x] T01 · R01. Validar claves, población y etiqueta.
- [x] T02 · R02, R04. Preparar los históricos y registrar exclusiones.
- [x] T03 · R03, R04. Calcular variables por mes calendario.
- [x] T04 · R05, R06. Separar periodos y conciliar enero por ID.
- [x] T05 · R07. Publicar versiones sin sobrescritura, verificar integridad y repetir la preparación.
- [x] T06 · R01–R07. Ejecutar pruebas y validar las fuentes locales.

## Evidencia y cierre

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

Usar la carpeta de la versión validada. Los archivos preliminares sin versión quedan fuera de los experimentos. La disponibilidad real al corte y la interpretación de la respuesta siguen pendientes de confirmación. El rendimiento predictivo todavía no se ha medido.
