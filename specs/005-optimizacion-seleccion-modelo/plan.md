# Plan — Feature 005 · Optimización y selección final del modelo

- **Estado** · Segundo incremento y entrega local aprobados. [Especificación y requisitos](spec.md).
- **Decisión** · Autorizar primero la comparación, el ajuste y la confirmación en noviembre. Revisar la candidata y la evidencia de negocio antes de congelar y consumir la prueba de diciembre.

## Diseño

### Primer incremento · Selección con un máximo de 26 entrenamientos

| Etapa | Datos de ajuste | Contraste | Máximo |
| --- | --- | --- | ---: |
| Referencias | Muestra agrupada del 20 % | Tres algoritmos por tres conjuntos de variables | 9 |
| Ajuste | Misma muestra | Dos parejas de algoritmo y conjunto de variables, seis configuraciones adicionales por pareja | 12 |
| Confirmación | Agosto–octubre completos | Tres controles LightGBM y hasta dos finalistas | 5 |

Todos los modelos se evalúan sobre noviembre completo. Las configuraciones duplicadas cuentan una sola vez dentro de cada etapa. La referencia de 13 variables permite medir el aporte de la columna adicional dentro de cada algoritmo.

1. **Reproducir los controles.** Usar `cuotas-pagos:v1`, el [perfil de la 004](../../services/propensity/population.toml), semilla 42 y la ronda `iv-v1-c6e80b66e43349d5a0339cde5cb0bad3`. Verificar por identificador las tres recetas antes de cambiar de estimador.

   | Control | Ejecución histórica | F1 de noviembre |
   | --- | --- | ---: |
   | EXP-111 | `6de00c15652f450e88cd601746af5279` | 0,689420 |
   | EXP-124 | `3fefc1abe9c34c73aaa41166d8f64337` | 0,690728 |
   | EXP-125 | `9c1822180a4940b580ad00f286613364` | 0,691743 |

2. **Comparar algoritmos.** Reutilizar las configuraciones base de LightGBM, CatBoost y XGBoost. Mantener las mismas ramas numéricas y WoE, con faltantes neutros, suavizado de 0,5 y cinco grupos por cliente para codificar entrenamiento. Registrar parámetros efectivos y duración. Calcular directamente EXP-125 frente a EXP-124 para cada algoritmo y ambas frente a EXP-111.
3. **Elegir qué ajustar.** Entre las recetas que superen la revisión temporal y de negocio, tomar la de mayor F1 y la de menor brecha absoluta entre las demás cuyo intervalo pareado frente a la líder incluya cero. Si solo hay una competitiva, ajustar esa pareja. Desempatar por menos variables, menor coste de predicción y código de receta, en ese orden.
4. **Ajustar.** Evaluar las seis combinaciones de la tabla siguiente para cada pareja elegida. Comparar cada variante con su propia configuración base y con el control LightGBM de las mismas columnas. Registrar las descartadas y sus motivos. Mantener como opción cada referencia original.
5. **Confirmar.** Aplicar la regla del paso 3 al conjunto de referencias y variantes. Reentrenar hasta dos finalistas y los tres controles LightGBM con todo agosto–octubre. Reajustar los intervalos, mapas y estimadores con estas filas. Calcular de nuevo los umbrales en noviembre. Contrastar exclusivamente resultados de la misma escala de entrenamiento.

### Espacio de búsqueda aprobado

Cruzar cada fila de complejidad con las tres parejas de número de árboles y tasa de aprendizaje. El resto de los parámetros conserva los valores de la receta de referencia.

| Algoritmo | Dos niveles de complejidad | Tres parejas de árboles y tasa |
| --- | --- | --- |
| LightGBM | `num_leaves` 15 o 31 | (100, 0,05), (200, 0,05), (300, 0,03) |
| XGBoost | `max_depth` 3 o 5 | (100, 0,05), (200, 0,05), (300, 0,03) |
| CatBoost | `depth` 4 o 6 | (200, 0,05), (400, 0,05), (600, 0,03) |

Usar `n_estimators` en LightGBM y XGBoost e `iterations` en CatBoost. Registrar `learning_rate` en los tres. El presupuesto limita la búsqueda y permite comprobar modelos menos complejos. El tiempo de reconstrucción de históricos se medirá aparte.

### Criterios para elegir la candidata

- **Métricas.** F1 positivo a 0,5 y al corte que maximiza F1 en noviembre, eligiendo el mayor corte en empate. Calcular entrenamiento y validación al mismo corte. Informar brecha con signo, precisión, sensibilidad, ROC-AUC, precisión promedio, Brier y matriz de confusión.
- **Incertidumbre.** Usar 1.000 remuestreos pareados por cliente, semilla 42, intervalos percentiles del 95 % y cortes fijos. Informar que la selección repetida sobre noviembre puede producir optimismo. Un intervalo que cruce cero indica incertidumbre sobre el aporte.
- **Negocio.** Comparar por mes y grupo la exposición conocida, la aceptación explícita entre expuestos y la etiqueta suministrada. En noviembre añadir las probabilidades medias. Revisar recurrencia, frecuencia de pago, mora, cobertura, cambio de cuota, segmento y primera alternativa. Informar tamaños y grupos ausentes. Documentar los cambios de dirección y la posible influencia de la política de ofertas. Excluir de la recomendación las recetas con fuga o contradicciones relevantes sin explicación. Si ninguna supera esta revisión, registrar el bloqueo.
- **Parsimonia.** En confirmación, comparar la líder por F1 con cada alternativa elegible. Entre la líder y aquellas cuya diferencia pareada con ella incluya cero, priorizar menos fuentes, menos variables, menor brecha absoluta y menor coste de predicción, en ese orden. Si una mejora viene acompañada de una brecha mayor, presentar ambos cambios para la decisión de cierre. El objetivo externo de 0,715 solo se comprueba con la calificación de enero.

### Segundo incremento · Congelación y prueba independiente

Tras revisar la selección, fijar el identificador de ejecución, el modelo ya ajustado, las transformaciones, los cruces, los datos, el código y el umbral. Confirmar la disponibilidad al corte y la maduración de las etiquetas antes de defender un uso operativo.

El [comando final actual](../../services/propensity/src/experiment.py) lee las columnas de la versión preparada. Para las recetas enriquecidas, reconstruir también los predictores históricos desde las fuentes originales. Ensayar primero el recorrido completo en noviembre y exigir probabilidades idénticas a las de la ejecución seleccionada. Mantener compatibilidad con las recetas que solo usan datos preparados.

Con la versión aprobada y congelada, evaluar diciembre una vez al umbral fijado. Guardar un registro único de la prueba por proyecto y partición, con bloqueo de concurrencia y recuperación de resultados ante reintentos. Reservar enero para la entrega externa.

### Entrega local aprobada

- Reproducir la ejecución `feac5d7256f14bbe9852ce899d50b68a` sin reajustar. Contrastar la huella de probabilidades y el orden de noviembre entre el recorrido original y la inferencia.
- Congelar EXP-125 ajustada, su umbral, los mapas y las huellas de fuentes y código. Verificar la recarga. Registrar diciembre una vez en el experimento `12-final-evaluation`.
- Reconstruir enero con los históricos disponibles hasta diciembre. Generar `resultado_prueba.csv` con encabezado `ID,var_rpta_alt,Prob_uno` y conservarlo localmente fuera de Git.
- Verificar los ID de texto con la concatenación original separada por `#`, el orden de plantilla, unicidad, umbral, probabilidad y formato al releer el archivo.

## Tecnologías y dependencias

- Reutilizar Linux, uv, el entorno bloqueado de [propensity](../../services/propensity/pyproject.toml), los tres estimadores, las [opciones admitidas](../../services/propensity/src/contracts/recipe.py) y MLflow local.
- Usar `optimization.toml` en la raíz del servicio para controles, presupuesto, semilla y combinaciones. Validar el contrato en `src/contracts/`. Reutilizar cruces en `src/preparation/`, selección en `src/sampling/`, evaluación en `src/evaluation/` y registro en `src/tracking/`. Reflejar pruebas en `tests/`.
- Resolver la población y las columnas históricas una vez por escala de entrenamiento. Reutilizar transformaciones solo con las mismas huellas de filas, esquema, configuración y código. Ejecutar en serie para controlar el uso de memoria.

## Ejecución local

Interfaz en `src/experiment.py`. Ejecutar desde la raíz con el [entorno de LightGBM](../../docs/experimentacion.md#repetir-la-ronda-exploratoria), las fuentes locales y la base de MLflow de la 004. Cada comando finaliza al publicar su resumen. La interfaz de MLflow en el puerto 5000 es opcional.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked --project services/propensity python services/propensity/src/experiment.py optimize --stage references
uv run --locked --project services/propensity python services/propensity/src/experiment.py optimize --stage tuning --from-round ID_REFERENCIAS
uv run --locked --project services/propensity python services/propensity/src/experiment.py optimize --stage confirmation --from-round ID_AJUSTE
```

Cada salida incluirá identificador de ronda, huellas, ejecuciones, comparación, descarte y decisión. La receta enriquecida usa el comando de cierre `src/finalize`. Los comandos originales siguen disponibles para recetas preparadas.

## Validación

| Requisito | Verificación reproducible |
| --- | --- |
| R01 | Conciliar las tres referencias con 70.696 filas de entrenamiento y 117.146 de noviembre, sus huellas, columnas, parámetros, matrices, umbrales y F1 sin redondear. |
| R02 | Alterar entradas actuales y futuras para cada mes. Verificar predictores y probabilidades invariantes, incluidas varias obligaciones del mismo cliente. |
| R03 | Alterar etiquetas de validación y probar categorías nuevas, ausencias y clientes repetidos. Comprobar mapas, grupos y probabilidades previas al umbral. |
| R04 | Rechazar comparaciones incompatibles y verificar los contrastes directos con los mismos remuestreos. |
| R05 | Probar límites, duplicados, reintentos y agotamiento del presupuesto. Conciliar parámetros y resultados con MLflow. |
| R06 | Recalcular tasas y denominadores por obligación y mes, incluida la ausencia de ofertas conocidas. Verificar los motivos de exclusión. |
| R07 | Probar empates, mejora incierta, inversión entre muestra y población completa y ausencia de candidatas elegibles. Reproducir la decisión desde los registros. |
| R08 | En el segundo incremento, recargar y reconstruir noviembre desde las fuentes. Detectar cambios de esquema, código o modelo antes de abrir diciembre. |
| R09 | Simular fallos y llamadas concurrentes con datos sintéticos. Verificar una única evaluación real y el umbral congelado tras la autorización de cierre. |
| R10 | Releer el CSV y contrastarlo fila a fila con la plantilla y las predicciones. |

## Operación

- Configurar en MLflow los experimentos `09-algorithm-comparison`, `10-hyperparameter-tuning` y `11-full-training`. Conservar referencia, ronda de origen y razón de avance. Publicar tablas, curvas, brechas e indicadores de negocio agregados.
- Registrar cada intento y su estado. Reanudar desde las ejecuciones conciliadas de la misma ronda. Ante una discrepancia de controles, interrumpir la búsqueda y conservar la evidencia. Preservar la versión previa hasta verificar la nueva.

## Decisiones pendientes

- Confirmar disponibilidad, interpretación de la etiqueta y tolerancia de negocio antes de un uso operativo.

## Ampliación aprobada · Reajuste para enero

- Preservar v1 y su evaluación. Usar la misma receta, los 14 predictores y la semilla 42. Leer las respuestas entregadas como definitivas para el concurso y comprobar su coherencia con el tipo de evento.
- Reconstruir los predictores con corte por mes. Revisar el umbral de v1 en noviembre con ajuste hasta octubre y en diciembre con un ajuste auxiliar hasta noviembre. Contrastar con el mejor corte retrospectivo de cada mes. Conservar el umbral original para aislar el efecto del reajuste.
- Recalcular intervalos y WoE con cinco grupos por cliente y ajustar LightGBM sobre agosto–diciembre. Registrar el modelo en MLflow con etapa `refit`. Diciembre deja de ser una prueba independiente para v2.
- Puntuar enero con la versión recargada. Conciliar ambas entregas por ID, medir cambios de clase y probabilidades, y validar el formato de R10. Mantener ambos CSV locales sin envío externo.
