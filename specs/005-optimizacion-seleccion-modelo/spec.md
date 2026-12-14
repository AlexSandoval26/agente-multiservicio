# Feature 005 — Optimización y selección final del modelo

- **Estado** · Especificación revisada. [Plan técnico para aprobación](plan.md).
- **Componente** · Modelo de propensión en `services/propensity/`.

## Objetivo

Elegir una receta reproducible para estimar la respuesta del mes siguiente por obligación. El equipo de modelado debe poder justificar la elección por su F1, su comportamiento fuera del entrenamiento y la coherencia de sus señales con el negocio.

## Punto de partida

La [auditoría de la 004](../004-ingenieria-variables/tasks.md#cierre-de-la-feature-004) dejó tres referencias LightGBM. Las cifras corresponden a la misma muestra de agosto a octubre de 2023 y a noviembre completo. La brecha es F1 de entrenamiento menos F1 de noviembre al mismo umbral.

| Receta | Diferencia respecto de EXP-111 | Variables | F1 train | F1 noviembre | Brecha |
| --- | --- | ---: | ---: | ---: | ---: |
| EXP-111 | Referencia | 13 | 0,704844 | 0,689420 | 0,015423 |
| EXP-124 | Primera alternativa preaprobada del mes anterior | 14 | 0,705477 | 0,690728 | 0,014749 |
| EXP-125 | Segmento de la obligación del mes anterior | 14 | 0,711903 | 0,691743 | 0,020160 |

EXP-125 tiene el mayor F1 y EXP-124 la menor brecha. Los intervalos publicados comparan cada receta con EXP-111. La diferencia entre EXP-125 y EXP-124 requiere un contraste directo. [Tabla de la ronda](../../reports/003-experimentos/artifacts/9c1822180a4940b580ad00f286613364/artifacts/comparison.csv)

## Alcance propuesto

- Comparar LightGBM, CatBoost y XGBoost con las columnas y transformaciones de EXP-124 y EXP-125. Usar EXP-111 para medir el valor de la variable adicional.
- Comparar primero configuraciones de referencia. Acotar el ajuste de hiperparámetros a las alternativas que justifiquen el coste. Acordar el presupuesto y la regla de avance antes de entrenar.
- Confirmar los finalistas con el entrenamiento completo de agosto a octubre. Permitir conservar una receta de la 004 si el ajuste aporta una mejora incierta.
- Seleccionar una receta y un umbral, verificar la reconstrucción de las variables históricas y congelar la versión antes de evaluar diciembre una sola vez. La evaluación final constituye un hito separado de la búsqueda.
- Quedan fuera la ingeniería de nuevas variables, los ensambles, la redefinición de la etiqueta, la entrega de enero y el despliegue.

## Entradas y salidas

- **Unidad** · Cliente, obligación original, obligación actual y mes de gestión. La clase positiva de `var_rpta_alt` incluye interés. Para la revisión de negocio, medir también aceptación explícita entre ofertas conocidas.
- **Entradas** · `cuotas-pagos:v1`, fuentes históricas verificadas, [perfil de población](../../services/propensity/population.toml) y recetas de la ronda `iv-v1-c6e80b66e43349d5a0339cde5cb0bad3`. Identificar los controles por ejecución y huella.
- **Salidas** · Comparaciones y reseñas en MLflow, decisión por candidata, receta y umbral reproducibles, versión congelada y evaluación de diciembre cuando se alcance ese hito.

## Requisitos y aceptación

| Requisito | Dado | Cuando | Evidencia exigida |
| --- | --- | --- | --- |
| R01 · Referencias | Controles de la 004 | Se reconstruyen las tres recetas | Coinciden filas, variables, transformaciones, umbrales, matrices de confusión y F1 históricos. |
| R02 · Corte temporal | Un mes objetivo M | Se alteran registros de M y posteriores | Los predictores de M y las probabilidades del modelo fijo son idénticos. Se documenta la disponibilidad de gestión, mora, alternativas y segmento. |
| R03 · Ajuste aislado | Particiones definidas | Se ajustan categorías, intervalos y WoE | Cada ajuste usa solo su entrenamiento. El WoE cruzado excluye al cliente completo. Se controlan faltantes y niveles nuevos. |
| R04 · Comparación | Dos algoritmos o recetas | Se calcula una diferencia | Coinciden población, versión, etapa y protocolo. Las rondas de muestra y población completa tienen controles propios. |
| R05 · Búsqueda | Presupuesto y espacio aprobados | Se ajustan hiperparámetros | Quedan registrados parámetros, semillas, tiempos, fallos, resultados y criterio de avance o descarte. |
| R06 · Negocio | Una finalista | Se revisan sus predicciones | Se contrastan cobertura, exposición, aceptación explícita, etiqueta y probabilidad por grupo. Se explican o se descartan contradicciones relevantes antes de seleccionar. |
| R07 · Selección | Finalistas sobre las mismas filas | Se elige una receta | Se documentan diferencias pareadas, brecha, estabilidad, complejidad y coste. Se justifica la elección frente al control más simple y la alternativa de menor brecha. |
| R08 · Congelación | Receta y umbral elegidos | Se recarga el modelo desde las fuentes | Se reconstruye cada columna histórica y se reproducen las probabilidades de validación. La versión conserva código, datos, transformación y corte de decisión. |
| R09 · Prueba final | Versión congelada | Se evalúa diciembre | Se registra el resultado con el umbral fijo y se preserva la trazabilidad de la única evaluación. Diciembre queda excluido del ajuste y la selección. |

## Evaluación

- **Exploración** · Reproducir la muestra agrupada del 20 % de clientes con semilla 42 y noviembre completo. La selección repetida sobre noviembre limita la interpretación de sus métricas.
- **Métricas** · F1 positivo a 0,5 y al umbral elegido en noviembre, con el mayor umbral en empate. Informar brecha, precisión, sensibilidad, ROC-AUC, precisión promedio, Brier y matriz de confusión. En diciembre aplicar exclusivamente el umbral congelado.
- **Incertidumbre** · Reutilizar 1.000 remuestreos pareados de clientes con semilla 42, umbrales fijos e intervalos del 95 %. Comparar directamente EXP-124 y EXP-125. Los intervalos describen el contraste y no corrigen la selección múltiple.
- **Coherencia de negocio** · Revisar recurrencia de aceptación, pagos y mora. Examinar especialmente el cambio de cuota, el segmento y la ausencia de historial. Una mayor tasa de positivos puede reflejar una mayor exposición a ofertas. La revisión de negocio forma parte del criterio de selección.
- **Meta externa confirmada** · F1 ≥ 0,715 en el OOT de enero de 2024, verificable mediante calificación externa. La mejora mínima material y la brecha admisible siguen pendientes.

## Preguntas pendientes

- ¿Qué presupuesto de búsqueda y qué regla de avance permiten comparar los tres algoritmos con un coste razonable?
- ¿Qué mejora justificaría aceptar una brecha mayor o una fuente adicional?
- ¿Cuándo están disponibles las variables de gestión y mora y cuándo maduran las etiquetas? ¿Cómo debe interpretarse el interés en el uso operativo?
