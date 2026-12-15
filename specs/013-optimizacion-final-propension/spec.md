# Feature 013 — Optimización final de propensión

- Estado · Alcance aprobado. [Plan experimental aprobado](plan.md). En curso.
- Componente · Modelo en `services/propensity/`.

## Objetivo

Determinar si una última ronda mejora la identificación de obligaciones con respuesta positiva el mes siguiente. El equipo de modelado debe poder explicar qué información añade cada cambio, cuánto cuesta y si se sostiene entre meses. Conservar la referencia es un cierre válido.

## Alcance

- Usar la [combinada de la 006](../006-mejora-predictiva/tasks.md) como referencia de 31 variables y su versión compacta como alternativa de simplificación.
- Evaluar presión financiera frente al ingreso estimado, crecimiento relativo de cuotas, esfuerzo histórico, otras obligaciones, mora y cambios del último mes, errores persistentes, hiperparámetros, ponderación temporal, ensambles y estabilidad del umbral.
- Contrastar cada mejora con una alternativa más sencilla. Justificar las variables, fuentes y modelos adicionales con evidencia incremental.
- Preparar una entrega local v3 solo si supera los criterios de selección y se verifica la disponibilidad de sus entradas al corte.
- Excluir cambios de etiqueta, fuentes externas, ajustes sobre la clasificación pública, envíos, despliegue y sustitución de v1, v2 o del lote del agente.

## Entradas y salidas

- Usar las fuentes verificadas de la [006](../006-mejora-predictiva/spec.md) y conservar las claves de cliente, obligación original, obligación actual y mes objetivo M.
- Predecir `var_rpta_alt` con información anterior a M. La etiqueta incluye interés. Medir por separado la aceptación explícita entre ofertas conocidas. Conservar la exposición desconocida como categoría propia en el diagnóstico.
- Entregar comparaciones reproducibles, decisión por hipótesis y contrato de la receta recomendada. Mantener datos individuales y entregas fuera de Git.

## Requisitos y aceptación

| ID | Dado | Cuando | Evidencia verificable |
| --- | --- | --- | --- |
| R01 | Receta y fuentes de la 006 | Se reproduce la referencia | Coinciden población, esquema, corte, matrices de confusión y métricas de ambos meses con los registros originales. |
| R02 | Errores y antecedentes disponibles | Se construyen señales del último mes | Se documentan mecanismo, cobertura y diferencia frente a las 31 variables. Perturbar M y meses posteriores deja intactos los predictores históricos. Se distinguen cero, ausencia y falta de historia comparable. |
| R03 | Señales candidatas | Se revisan antes del ajuste | Se informa soporte, variación, estabilidad, asociación y redundancia con las definiciones de la 002 y la 004. Se explican descartes, casos no evaluables y cambios de dirección. |
| R04 | Recetas sobre las mismas filas | Se contrastan modelos, pesos y cortes | Se registra por separado el efecto de cada cambio, la incertidumbre por cliente, la brecha de entrenamiento, los errores y la coherencia con aceptación, pagos y mora. |
| R05 | Candidatas y versiones simplificadas | Se decide el cierre | Se cuantifica el coste de retirar señales y de combinar modelos. Se justifica la recomendación por estabilidad, aporte incremental, interpretabilidad y coste. |
| R06 | Decisión y disponibilidad de datos | Se evalúa la entrega | Se documenta la decisión de generar u omitir v3. Si procede, se verifica la recarga, la correspondencia con la plantilla de enero, el orden, las clases y la integridad de las entregas anteriores. |

## Evaluación

- F1 de la clase positiva como métrica principal. Referencia de la [comparación completa](../../reports/006-mejora-predictiva/a56e0e6d9758414e8a929f62524e4bda/comparison.csv) con F1 de 0,697573 en noviembre y 0,675597 en diciembre de 2023.
- Mantener el [protocolo de la 006](../006-mejora-predictiva/plan.md). Ajustar con agosto–octubre, seleccionar en noviembre y trasladar el corte a diciembre. Ambos meses ya fueron observados. Los resultados son retrospectivos.
- Exigir mejora frente a la combinada con intervalo pareado positivo en ambos meses y revisión de negocio favorable. Ante evidencia insuficiente conservar la referencia. La incertidumbre por sí sola no demuestra equivalencia.
- Enero de 2024 se reserva para inferencia. La meta de F1 ≥ 0,715 requiere evaluación externa.

## Preguntas pendientes

- ¿Qué fechas de disponibilidad efectiva se pueden acreditar para las entradas de una posible v3?
- ¿Qué archivo obtuvo el F1 público de 0,69307? La comparación local puede avanzar sin esa atribución.
