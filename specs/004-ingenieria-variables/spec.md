# Feature 004 — Ingeniería y selección de variables históricas

- **Estado** · Borrador para revisión. Plan e implementación pendientes.
- **Componente** · Modelo de propensión en `services/propensity/`.

## Objetivo

Identificar qué señales históricas complementan el comportamiento reciente del cliente y cuáles pueden sustituir predictores actuales. Buscar un modelo parsimonioso, estable e interpretable. Cada componente debe responder una pregunta distinta y demostrar su aporte en las mismas filas.

## Punto de partida

La [selección de la 003](../003-componentes-experimentacion/tasks.md#selección-de-variables-históricas) deja como referencia LightGBM EXP-011. Su F1 de noviembre fue 0,670444 con nueve predictores.

| Dimensión | Variables de referencia |
| --- | --- |
| Nivel y cobertura en seis meses | Cuota media, pago medio y meses con pago observado |
| Regularidad y recencia | Frecuencia de pago positivo y meses desde el último pago positivo en seis meses |
| Comportamiento reciente | Cuota, pago, pago relativo y cambio de cuota del último mes |

La historia actual se calcula por cliente y obligación actual. Falta medir la información adicional que ofrecen las demás obligaciones del mismo cliente.

## Alcance propuesto

1. **Simplificar primero.** Retirar por separado la cuota reciente y el pago relativo. La 003 solo midió su retirada conjunta. Conservar la referencia si no hay evidencia suficiente para sustituirla.
2. **Revisar las fuentes.** Verificar claves, cobertura, fechas de corte, demoras de publicación y cobertura por longitud de historial. Separar disponibilidad comprobada de supuestos.
3. **Probar cumplimiento histórico.** Contrastar la frecuencia de pago positivo con la proporción de meses en que el pago cubre una cuota positiva observable. Distinguir falta de información, pago cero y pago parcial. Verificar que los montos correspondan al mismo periodo.
4. **Probar cambio de comportamiento.** Comparar el pago reciente con su propia historia anterior excluyendo ese mes de la referencia. Evaluar si puede sustituir variables de nivel. Definir el tratamiento de historia insuficiente antes de medir resultados.
5. **Evaluar el contexto del cliente.** Medir si el comportamiento previo de otras obligaciones agrega información. Evitar duplicar la obligación objetivo, multiplicar filas o confundir una obligación única con ausencia de historial.

### Qué dejar fuera por ahora

- Evitar nuevas ventanas y variantes de tendencia o volatilidad que repitan una señal ya cubierta. Revisarlas si aparece una hipótesis distinta.
- Aplazar perfiles personales y variables sociodemográficas. La [cobertura histórica del perfil](../../docs/recomendaciones.md) fue del 23,89 % en desarrollo.
- Condicionar el uso de probabilidades históricas a conocer su fecha de cálculo, entrenamiento y disponibilidad. Estudiarlas por separado si se puede descartar información futura.
- Dejar producto y segmento como alternativas posteriores. No asumir que una categoría disponible aportará señal adicional.
- Excluir identificadores como predictores, información posterior al corte, ajuste de hiperparámetros, ensambles, congelación definitiva, evaluación de diciembre y entrega de enero.

## Entradas y salidas

- **Entradas** · `cuotas-pagos:v1`, fuentes históricas suministradas y perfil de población de la 003. Mantener inmutable la versión publicada.
- **Unidad y horizonte** · Cliente, obligación original, obligación actual y mes de gestión. Predecir `var_rpta_alt` del mes siguiente al corte. La etiqueta histórica no acredita por sí sola una aceptación.
- **Salidas** · Componentes versionados, recetas comparables y decisiones justificadas en MLflow. Registrar qué se conserva, qué se retira y qué queda sin evidencia concluyente.

## Requisitos y aceptación

| Requisito | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| R01 · Disponibilidad | Una fuente histórica | Se propone un predictor | Se documentan granularidad, clave, ventana y disponibilidad al corte. Se identifican supuestos y bloqueos. |
| R02 · Aislamiento | Una fila objetivo | Se alteran eventos del mes objetivo o posteriores | Los predictores previos permanecen idénticos. Las transformaciones aprendidas solo usan entrenamiento. |
| R03 · Integridad | Una población con varias obligaciones e historiales incompletos | Se incorpora una familia | Se conservan claves, orden y número de filas. Se distinguen ceros y ausencia. Se prueba el caso de una sola obligación. |
| R04 · Reutilización | Una receta con componentes versionados | Se activa, sustituye o retira un componente | Se registran columnas, parámetros y procedencia. Cambiar un subconjunto o muestra no duplica el dataset completo. |
| R05 · Aporte | Una referencia reproducida | Se cambia una señal o familia | Se comparan las mismas filas y la misma regla de umbral. Se documenta si el efecto es individual o conjunto. |
| R06 · Parsimonia | Dos alternativas comparables | Se recomienda una receta | Se justifican rendimiento, complejidad, cobertura, estabilidad mensual y coste de nuevas fuentes. Se admite conservar EXP-011. |

## Evaluación

- Repetir EXP-011 con el perfil de la 003 antes de atribuir cambios a variables. Usar el mismo muestreo de clientes y noviembre completo. Mantener fijos el algoritmo, la semilla y los hiperparámetros en cada contraste.
- Medir F1 de la clase 1 a 0,5 y al corte seleccionado en noviembre, brechas de generalización, ROC-AUC, precisión promedio, Brier y número de predictores. Revisar el resultado con historial completo e incompleto.
- Comparar estabilidad de distribuciones por mes y cobertura. Una ventana más larga puede mejorar la representación histórica y tener menos observaciones completas.
- Ante rendimiento equivalente, favorecer menos variables y fuentes. Preferir la representación histórica cuando estabilidad y cobertura lo respalden. Definir cómo evaluar equivalencia antes de seleccionar.
- **Objetivo global confirmado** · F1 ≥ 0,715 en OOT de enero. Solo la calificación externa puede verificarlo. Noviembre ya se utilizó para elegir recetas y cortes.

## Preguntas pendientes

- ¿Qué históricos estaban efectivamente disponibles y qué etiquetas habían madurado al cierre de cada mes?
- ¿Qué diferencia de F1 es material y cómo se medirá su incertidumbre antes de preferir una alternativa más simple?
- ¿Cómo interpretar interés sin aceptación y oferta desconocida para el uso de negocio?
