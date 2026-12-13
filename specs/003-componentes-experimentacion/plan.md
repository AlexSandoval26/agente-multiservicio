# Plan — Feature 003

**Borrador para aprobación** · [Especificación revisada](spec.md) · [Diseño vigente](../../docs/tech.md)

## Diseño propuesto

Trabajar por lotes en `services/propensity/`. Empezar con una receta completa sobre datos sintéticos. Después, sustituir un componente y comprobar qué pasos se reutilizan antes de experimentar con datos reales.

### 1. Catálogo de datos · R01–R02

- Versionar `datasets.toml` en la raíz del servicio. Cada entrada contiene nombre, versión, descripción y SHA-256 del manifiesto según el cálculo de `preparation.datasets.version_id`.
- Vincular `cuotas-pagos:v1` con la [versión validada de la Spec 002](../002-preparacion-datos/tasks.md#evidencia-de-preparación). Mantener las carpetas y comandos anteriores. Excluir `preliminar/`.
- Resolver la ruta bajo `data/prepared/` y llamar a `preparation.datasets.verify`. Leer periodos, variables y conteos del manifiesto verificado. Mostrar estos datos al consultar el catálogo.
- Publicar nuevas referencias sin reasignar las anteriores. Comprobar en pruebas que las entradas publicadas conservan su destino. Dos ejecuciones con CSV iguales pueden tener distinta procedencia.

### 2. Contratos y recetas · R03–R05

Definir interfaces Python con `Protocol` y estructuras tipadas con `dataclass`. Mantener el estado ajustado separado de la configuración. Cada componente declara nombre, versión, parámetros admitidos y tipos de entrada y salida.

| Contrato | Recibe | Entrega |
| --- | --- | --- |
| Cargador | Referencia verificada y partición autorizada | Predictores, claves y etiqueta si corresponde, por separado |
| Selector y transformador | Columnas y parámetros, con etiqueta solo para ajuste supervisado | Matriz alineada, nombres de salida y estado ajustado |
| Estimador y predictor | Matriz y etiqueta para entrenar, solo matriz para predecir | Modelo ajustado y scores de la clase 1 |
| Selector de umbral y evaluador | Scores y etiquetas de la partición permitida | Umbral de validación o métricas con umbral fijo |
| Registro | Receta, estado de los pasos y resultados agregados | Identificador de ejecución y referencias a artefactos |

- Guardar las recetas en `recipes/` como TOML para leerlas con la biblioteca estándar de Python. Declarar nombre, versión, hipótesis, referencia, datos, ramas, columnas, pasos, modelo y parámetros. Conservar la receta resuelta y su huella en cada ejecución.
- Resolver componentes mediante un registro explícito de nombres y versiones. Antes del ajuste, validar conexiones, ciclos, parámetros, columnas permitidas y nombres de salida duplicados.
- Componer secuencias con `Pipeline` y ramas por columnas con `ColumnTransformer`. Verificar el índice y el orden antes de unir. Mantener ID, periodo y respuesta fuera de los predictores.
- Agrupar funciones en `src/catalog/`, `contracts/`, `pipelines/`, `transformations/`, `modeling/`, `evaluation/` y `tracking/`, con pruebas equivalentes en `tests/`. Crear cada carpeta cuando tenga contenido. Mantener el comando `experiment.py` en `src/`.

### 3. Seguimiento desde la primera ejecución · R09–R10

- Usar MLflow local con SQLite y artefactos bajo `reports/003-experimentos/`, fuera de Git. Resolver rutas absolutas desde la raíz del proyecto. El proceso por lotes y la interfaz deben consultar la misma base.
- Abrir una ejecución antes de validar la receta. Registrar estado, duración, versión de datos, commit, huellas del código y de `uv.lock`, parámetros, semillas, componentes y origen de pasos reutilizados.
- Registrar explícitamente métricas, gráficos agregados y modelo con preprocesamiento. Omitir muestras individuales, IDs, scores por fila, secretos y mensajes de error sin depurar. Desactivar el registro automático de ejemplos.
- Vincular cada reseña con la ejecución de referencia. Guardar hipótesis, cambio, resultados o fallo y limitaciones. Permitir completar la decisión tras revisar la comparación. Mantener los descartes y las repeticiones.

### 4. Transformaciones y reutilización · R05–R08

- Primera prueba con dos recetas de regresión logística. Compartir selección y categorización. Usar One-Hot en una rama experimental y WoE en la otra.
- Reutilizar las reglas de intervalos de la [Spec 002](../002-preparacion-datos/plan.md) ajustadas sobre entrenamiento. Conservar grupos para cero, ausencia y niveles nuevos. Guardar cortes, esquema y orden de salida.
- Para WoE, agrupar por cliente dentro del entrenamiento. Codificar cada grupo con estadísticas calculadas sin sus clientes. Guardar un mapa ajustado sobre todo el entrenamiento para transformar noviembre y meses posteriores sin sus etiquetas.
- Proponer suavizado aditivo configurable en ambas clases, con denominadores normalizados y WoE neutro para grupos sin observaciones. Registrar la configuración. Fallar si el ajuste carece de una clase.
- Guardar solo resultados intermedios deterministas en `data/transformed/`. Calcular una clave por paso con huellas de entradas y estado previo, partición, población, grupos, etiquetas usadas, código del componente, entorno, parámetros y semilla.
- Distinguir la matriz de entrenamiento codificada por grupos de la generada con el mapa completo. Verificar huellas y esquema antes de reutilizar. Cambiar el estimador conserva las transformaciones compatibles. Cambiar cortes invalida la categorización y sus dependientes.

### 5. Comparación y registro del candidato · R11–R12

- Usar las ocho variantes de la [matriz propuesta](spec.md#comparaciones-propuestas) sobre las mismas filas. Ajustar con agosto–octubre de 2023. Aplicar mediana y escalamiento a la logística numérica, y `log1p` solo a montos no negativos en su variante. Para XGBoost conservar faltantes nativos y representar los intervalos con indicadores.
- En noviembre, registrar F1 de la clase 1 al umbral de referencia de 0,5 y al que maximice F1 entre los scores observados. Usar la regla de clasificación `score >= umbral`. Proponer el mayor umbral en empate. Comparar también precisión, exhaustividad, curva precisión-exhaustividad, matriz de confusión y cobertura según meses con pago observado en seis meses.
- Comparar los 14 predictores con los 11 recomendados y retirar por separado cada cuota media en los candidatos. Registrar cada cambio por separado. Proponer mayor precisión y después menor número de predictores para desempatar modelos. Documentar empates restantes antes de abrir diciembre.
- Congelar receta, modelo, transformaciones y umbral sin reajustarlos con noviembre. Recargar y comparar scores y clases en noviembre antes de habilitar la evaluación final. Registrar la versión en Model Registry y vincular la ejecución separada de diciembre. Mantener enero fuera del flujo.

## Tecnologías y dependencias

- Conservar Python 3.12, Pandas, Plotly y pytest. Usar `tomllib` para catálogo y recetas.
- Incorporar scikit-learn para composición y logística, XGBoost para árboles y MLflow para seguimiento y registro. Verificar compatibilidad con el servicio antes de fijar versiones mediante uv en `pyproject.toml` y `uv.lock`.

## Ejecución local

Comandos previstos desde la raíz, una vez implementados. El catálogo funciona de forma independiente. El entrenamiento requiere almacenamiento local disponible. La interfaz es opcional y se detiene con Ctrl+C.

```bash
uv run --locked --project services/propensity python services/propensity/src/experiment.py catalog cuotas-pagos:v1
uv run --locked --project services/propensity python services/propensity/src/experiment.py validate services/propensity/recipes/logistic-woe.toml
uv run --locked --project services/propensity python services/propensity/src/experiment.py run services/propensity/recipes/logistic-woe.toml
uv run --locked --project services/propensity mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///reports/003-experimentos/mlflow.db --no-serve-artifacts
uv run --locked --project services/propensity pytest services/propensity/tests -q -W error
```

La consulta muestra la versión y su esquema. La validación muestra los pasos compatibles. La ejecución devuelve el identificador de MLflow. Reservar un comando separado de evaluación final que solo admita una versión congelada.

## Validación

| Requisitos | Comprobación reproducible | Evidencia esperada |
| --- | --- | --- |
| R01–R02 | Resolver la versión validada y probar referencias duplicadas, ausentes, reasignadas y archivos alterados en copias sintéticas | Huella esperada y fallos previos al ajuste |
| R03–R04 | Sustituir componentes, mezclar ramas y probar ciclos, parámetros inválidos y filas reordenadas | Matriz alineada o error localizado |
| R05–R07 | Probar ceros, faltantes y grupos nuevos. Alterar etiquetas de un grupo excluido y de validación | Codificación del grupo y scores de validación invariantes en sus respectivas pruebas |
| R08 | Ejecutar ambas recetas con y sin reutilización. Cambiar cortes, población y semilla. Alterar un artefacto sintético | Coincidencia de resultados y registro de pasos recalculados |
| R09–R10 | Repetir una receta, provocar un fallo y reiniciar la interfaz | Ejecuciones distintas, reseñas recuperables y ausencia de datos individuales en el registro |
| R11–R12 | Probar etiquetas y empates conocidos, impedir acceso a filas reservadas y recargar el modelo | F1 verificable, mismas clases y scores reproducibles en el entorno fijado |

Vincular pruebas y ejecuciones con requisitos en las tareas tras aprobar el plan. Actualizar la guía de ejecución y el diseño vigente al implementar. Resumir hallazgos y limitaciones en el proceso al cierre.

## Operación

- Ejecución local sin despliegue. Registrar tiempos, fallos y reutilización por paso. Si MLflow no está disponible, detener el entrenamiento antes de producir resultados sin seguimiento.
- Publicar resultados completos mediante escritura temporal y cambio de nombre. Ante corrupción de un intermedio, recalcular desde entradas verificadas. Ante datos fuente alterados, detener la ejecución.
- Conservar las versiones previas. Para reproducir una ejecución, recuperar su receta, datos, código y entorno. Para revertir la selección, recuperar la versión anterior del modelo con su umbral.

## Decisiones pendientes

- Confirmar unidad, interpretación de la respuesta, disponibilidad histórica y maduración de etiquetas antes de evaluar rendimiento real. Las pruebas sintéticas pueden avanzar independientemente.
- Acordar el F1 mínimo de negocio. Mantener separado ese criterio del umbral de clasificación aprendido en noviembre.
- Fijar en las recetas los grupos de ajuste, suavizado y parámetros de cada ensayo antes de ejecutarlo. Documentar las tolerancias numéricas de reproducción según el entorno verificado.
