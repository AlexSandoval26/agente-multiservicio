# Tareas — Feature 004 · Perfil histórico y WoE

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
- No se congelaron candidatos ni se evaluó diciembre. El F1 OOT de enero requiere calificación externa. La [especificación](spec.md#siguientes-incrementos-por-planear) conserva las propuestas posteriores.
- La copia verificada del código de la selección 003 se guardó en `reports/003-experimentos/seleccion-v1-d3d65bf3c91640d786346eb6f9a95127-source.zip`. La reproducción de EXP-011 usó su receta y parámetros guardados y entrenó una nueva instancia.
