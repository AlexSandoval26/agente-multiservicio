# Feature 006 — Mejora predictiva con comportamiento histórico

- **Estado** · Cerrada en su alcance experimental. [Resultados](tasks.md). [Plan técnico](plan.md).
- **Componente** · Modelo de propensión en `services/propensity/`.

## Objetivo

Identificar dónde se equivoca EXP-125 y qué señales disponibles antes de la gestión podrían corregir esos errores. El equipo de modelado debe poder defender una receta por su coherencia de negocio, estabilidad, coste y F1. Conservar la receta actual es un resultado válido.

## Punto de partida

| Referencia | Ajuste | Evaluación | F1 |
| --- | --- | --- | ---: |
| EXP-125 ajustada v1 | Agosto–octubre | Noviembre de 2023 | 0,693456 |
| Misma v1 y mismo corte | Agosto–octubre | Diciembre de 2023 | 0,673257 |
| Envío informado por el usuario | Versión por confirmar | Enero de 2024, clasificación pública | 0,69307 |

- La [005](../005-optimizacion-seleccion-modelo/tasks.md) registró v1 y v2. V2 aprendió con agosto–diciembre y carece de prueba independiente local. No usar sus predicciones de entrenamiento como referencia de generalización.
- La captura de Kaggle muestra aproximadamente un 30 % público y un 70 % privado. Faltan 0,02193 para la meta de 0,715 en la escala pública. El resultado privado sigue pendiente. Vincular el envío con su archivo cuando se confirme la versión.
- Noviembre intervino en selección y diciembre ya fue observado. Todo diagnóstico y contraste posterior en esos meses es retrospectivo.

## Alcance

- **Primer incremento** · Diagnosticar errores de v1, medir su concentración, revisar hipótesis y priorizar experimentos. Sin entrenar ni cambiar el corte.
- **Incrementos posteriores al diagnóstico** · Construir señales históricas reutilizables, contrastar familias y simplificar la receta. Evaluar un modelo de exposición y respuesta solo si el diagnóstico lo justifica.
- **Fuera de alcance** · Redefinir la etiqueta, consumir etiquetas de enero, automatizar envíos, reemplazar modelos registrados, desplegar servicios o implementar agentes. El cierre deja una recomendación para la futura inferencia.

## Entradas y salidas

- Una fila por cliente, obligación original, obligación actual y mes objetivo M. Predecir `var_rpta_alt` con antecedentes disponibles antes de M. La etiqueta incluye interés.
- Usar `cuotas-pagos:v1`, fuentes originales verificadas, la receta congelada y sus resultados. Tratar exposición conocida, aceptación explícita, interés, rechazo y exposición desconocida como conceptos distintos.
- Publicar agregados reproducibles en MLflow y una lista priorizada de hipótesis con mecanismo de negocio, población afectada, riesgo temporal, evidencia previa y prueba que permitiría descartarlas.

## Requisitos y aceptación

| ID | Dado | Cuando | Evidencia exigida |
| --- | --- | --- | --- |
| R01 | Modelo v1 y fuentes congeladas | Se reconstruyen noviembre y diciembre | Coinciden huellas disponibles, claves, matrices y F1 al umbral registrado. Se preservan v1, v2 y la prueba original. |
| R02 | Predicciones y eventos del mes | Se segmentan los errores | Cada desglose concilia con su mes. Reportar tamaños, tasas, cobertura y denominadores, incluyendo ausencias. |
| R03 | Grupos y probabilidades | Se comparan meses y perfiles | Distinguir cambios en la composición de cambios en el desempeño dentro del grupo. Documentar ganancia potencial, riesgo y descarte por hipótesis. |
| R04 | Señal propuesta | Se altera M o un mes posterior | Predictores y probabilidades previas al corte permanecen idénticos. Verificar clientes repetidos, otras obligaciones y huecos históricos. |
| R05 | Control y candidata | Se mide aporte incremental | Mismas filas, protocolo, origen temporal y criterios de corte. Registrar F1, brecha, incertidumbre, estabilidad, coste y explicación. |
| R06 | Evidencia de las familias | Se decide el cierre | Justificar cada variable retenida, retirada o sustituida. Conservar el control ante evidencia insuficiente y documentar el contrato para inferencia. |

R01–R03 delimitan el primer incremento. R04–R06 se ejecutan tras revisar el diagnóstico con la ampliación autorizada.

## Evaluación

- Métrica principal de modelado · F1 positivo. Acompañar con precisión, sensibilidad, matriz, área ROC, precisión promedio, Brier y brecha F1 de entrenamiento menos validación al mismo corte.
- Vigilar aceptación explícita entre exposiciones conocidas y cobertura por mes. Una predicción de interés puede ser correcta para el concurso y poco útil como señal de aceptación.
- Meta externa · F1 ≥ 0,715. Evitar elegir recetas o cortes por iteraciones sobre la clasificación pública. El cierre técnico puede conservar la mejor versión defendible aunque la meta siga pendiente.

## Preguntas pendientes

- ¿Qué versión produjo el 0,69307 público? El diagnóstico local puede avanzar sin esa atribución.
- ¿Cuándo estuvieron disponibles gestión, aplicación y etiquetas? ¿Qué retraso requiere cada señal?
- ¿Qué mejora mínima justificaría más variables, coste o brecha y qué presupuesto se asignará a cada familia?
