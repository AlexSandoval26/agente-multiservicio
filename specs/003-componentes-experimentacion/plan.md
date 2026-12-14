# Plan — Feature 003

**R01–R14 aprobados** · [R19–R22 aprobados](#selección-en-memoria) · [R15–R18 aplazados](#comparación-de-18-recetas) · [Especificación](spec.md)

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

Comandos desde la raíz. Usar `run` con datos reales tras confirmar las condiciones del protocolo. El catálogo funciona de forma independiente. El entrenamiento requiere almacenamiento local disponible. La interfaz es opcional y se detiene con Ctrl+C.

```bash
uv run --locked --project services/propensity python services/propensity/src/experiment.py catalog cuotas-pagos:v1
uv run --locked --project services/propensity python services/propensity/src/experiment.py validate services/propensity/recipes/logistic-woe.toml
uv run --locked --project services/propensity python services/propensity/src/experiment.py run services/propensity/recipes/logistic-woe.toml
uv run --locked --project services/propensity mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri sqlite:///reports/003-experimentos/mlflow.db --no-serve-artifacts
uv run --locked --project services/propensity pytest services/propensity/tests -q -W error
```

La consulta muestra la versión y su esquema. La validación muestra los pasos compatibles. La ejecución devuelve el identificador de MLflow. Añadir `--no-cache` para repetir el cálculo completo.

Con el mismo comando `experiment.py`, usar las siguientes operaciones.

- `compare <run_id> <referencia_id>` enlaza dos validaciones. Solo calcula la diferencia de F1 si coinciden las versiones de datos. Completar las notas de la ejecución en MLflow con la interpretación y decisión.
- `freeze <run_id>` registra el candidato validado y devuelve su versión.
- `final <version>` abre diciembre con el modelo y umbral congelados. Reservarlo para la evaluación final.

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

## Ampliación WoE aprobada

- **R13** · Mantener `bins:v1` y la receta actual por grupos. Añadir a logística y XGBoost dos variantes de tabla completa, clásica sin suavizado y suavizada con 0,5. Configurar la estrategia en los contratos y distinguirla en la caché y en MLflow.
- Las tablas completas usan las etiquetas de las propias filas de entrenamiento. Identificar ese riesgo en sus reseñas. Mantener la variante por grupos como referencia protegida frente a esa dependencia.
- Ajustar mapas con agosto–octubre. Aplicarlos a noviembre sin recalcularlos. Reservar diciembre para el comando final con versión congelada. No sumar noviembre al ajuste.
- **R14** · Publicar `woe.csv` con variable, mapa, intervalo, conteo, frecuencia, clases, tasa, WoE aplicado, contribución al IV y estado. Incluir los cortes exactos y documentar cero, faltantes y valores nuevos. Separar el IV descriptivo sin suavizar de cualquier estimación suavizada.
- Para el clásico, registrar como inviable un intervalo observado con una sola clase. Para niveles sin observaciones, aplicar WoE neutro y marcar ausencia de soporte. Conservar la causa en la reseña.
- **Verificación** · Contrastar el mapa clásico finito contra la tabla de entrenamiento de la Spec 002. Probar separación, categorías nuevas y ausencia de etiquetas de destino. Comprobar que cambiar de estrategia reutiliza los cortes e invalida la codificación. Verificar la tabla y la reseña en MLflow con datos sintéticos.

## Selección en memoria

**Plan aprobado · [R19–R22](spec.md#selección-en-memoria).** Implementar primero la selección compartida en `services/propensity/` y verificarla con casos sintéticos. Quedan fuera de este incremento los modelos adicionales, la comparación real y la optimización.

### Configuración compartida

Proponer un perfil TOML independiente de la receta. Ejemplo ilustrativo para seleccionar el 20 % de los clientes de entrenamiento con validación interna desactivada.

```toml
dataset = "cuotas-pagos:v1"

[split]
train = ["202308", "202309", "202310"]
validation = ["202311"]
test = ["202312"]
oot = ["202401"]

[sampling.train]
strategy = "grouped"
group_by = "cliente"
fraction = 0.20
seed = 42

[sampling.validation]
strategy = "full"

[sampling.test]
strategy = "full"

[cross_validation]
strategy = "none"
```

- Añadir `--population <perfil.toml>` a `experiment.py validate` y `run`. Rechazar discrepancias entre el dataset del perfil y el de la receta. Sin perfil, conservar las particiones completas y el comportamiento actual de las doce recetas.
- Añadir `experiment.py preview <perfil.toml>` para mostrar conteos, cobertura y distribución de clases por mes antes y después de seleccionar, sin entrenar ni escribir muestras. Mostrar solo los periodos declarados para prueba e inferencia.
- Usar las dependencias actuales. Definir contratos en `src/contracts/`, componentes en `src/sampling/` y pruebas equivalentes. Mantener la configuración en la raíz del servicio y las recetas independientes del perfil.

### Componentes y límites

1. **DataSplitter · R19.** Resolver el catálogo y verificar las huellas. Seleccionar meses disponibles de desarrollo por su periodo, conservando la separación cronológica. Consultar solo las particiones necesarias. Diciembre y enero mantienen sus roles reservados aunque se edite el perfil. El comando final conserva diciembre completo.
2. **Sampler · R20.** Ofrecer población completa, aleatoria por fila, estratificada por clase, agrupada por cliente y estratificada por grupos. Aplicar la fracción a la unidad declarada. Ordenar las claves antes del sorteo y devolver posiciones en el orden original. En grupos estratificados aproximar la proporción de clases seleccionando clientes enteros y reportar las desviaciones. Rechazar fracciones inválidas y selecciones vacías.
3. **CrossValidator · R21.** Admitir desactivado, K-Fold, estratificado, agrupado, estratificado por grupos y temporal expansivo. Exigir configuración explícita para activarlo. Distinguir separación por clientes de separación por tiempo. Validar número de grupos, clases y meses. Para cada pliegue, ajustar los pasos solo en su parte de entrenamiento, incluido el ajuste interno de WoE por cliente.
4. **Ejecución · R21.** Separar la validación interna de la externa. En modo interno, evaluar únicamente los pliegues de entrenamiento y registrar sus resultados por separado. El contraste externo vuelve a ajustar la receta en la población de entrenamiento elegida y aplica el mapa aprendido al periodo externo. No usar las etiquetas externas para construir pliegues internos.

### Trazabilidad y caché · R22

- Reproducir la selección desde la versión del dataset, el perfil resuelto, la versión del selector y las semillas de muestreo y partición, independientes de la semilla del estimador. Compartir índices entre recetas de una misma ejecución.
- Registrar en MLflow el perfil, conteos, fracciones efectivas y SHA-256 de claves ordenadas por rol y pliegue. Omitir identificadores, índices y filas individuales. No crear `data/samples/` ni cambiar `data/prepared/`.
- Incluir la huella de la población de ajuste y el pliegue en la clave de cada transformación. Impedir que la caché persistente guarde matrices de muestras o pliegues. Reutilizar esos resultados solo en memoria. Mantener la caché existente para las particiones completas.
- Comparar métricas como equivalentes solo si coinciden la versión de datos, las filas de evaluación y el protocolo. Señalar diferencias de entrenamiento y distinguir validación interna, externa y prueba.

### Comprobaciones previstas

- **R19–R20.** Probar periodos no contiguos, solapamientos, reservas, clientes con varias obligaciones y clases mixtas. Conciliar filas y clientes con la población de origen. Verificar que la vista previa no modifica archivos.
- **R21.** Verificar aislamiento de clientes y orden temporal según el modo. Alterar etiquetas externas y comprobar que no cambian pliegues ni ajustes internos. Comprobar que el modo desactivado conserva el flujo actual.
- **R22.** Repetir con dos recetas y distintas semillas de modelo. Confirmar la misma selección. Cambiar la población con igual cantidad de filas y verificar que una transformación anterior no se reutiliza. Revisar metadatos, ausencia de copias y compatibilidad de las doce recetas con la suite del servicio.

## Comparación de 18 recetas

**Aplazado** · [Requisitos R15–R18](spec.md#comparación-de-18-recetas). El protocolo temporal de esta sección queda como alternativa para una ronda posterior. No determina la estrategia de validación del perfil.

### R15 · Seis recetas adicionales

| Receta propuesta | Tratamiento | Referencia |
| --- | --- | --- |
| `random-forest:v1` | Originales | XGBoost |
| `lightgbm:v1` | Originales | XGBoost |
| `catboost:v1` | Originales numéricas | XGBoost |
| `logistic-splines:v1` | Mediana, splines y escalamiento | Logística original y One-Hot |
| `hist-gradient-boosting:v1` | Originales | XGBoost |
| `extra-trees:v1` | Originales | Random Forest |

- Incorporar LightGBM y CatBoost para CPU con uv. Verificar compatibilidad en Linux y fijar versiones en el manifiesto y bloqueo. Usar scikit-learn para las otras cuatro recetas.
- Ampliar los contratos y el registro de estimadores. Rechazar nombres desconocidos en lugar de asignar XGBoost por defecto. Conservar la distinción entre cero y faltante. Evitar particiones internas aleatorias para validación.
- Ajustar splines a montos, cambios y razones. Mantener conteos, frecuencias y antigüedad en una rama numérica. Contemplar columnas constantes y nudos repetidos. Registrar configuración efectiva, semilla y recursos de CPU.

### R16 · Ejecución y comparación

- Añadir `experiment.py batch` con una lista versionada de las 18 recetas. Validar antes del ajuste. Ejecutar en serie con un identificador de ronda en MLflow y conservar la vía individual `run`.
- Verificar versión, periodos, claves y orden de evaluación. Detener el lote ante fallos de integridad o seguimiento. Aislar fallos de una receta, registrar la causa y marcar la ronda incompleta. Conservar los reintentos con nuevos identificadores.
- Publicar tabla agregada y gráficos de F1 mensual, precisión frente a exhaustividad y calibración. Incluir F1 a 0,5, F1 al umbral elegido, precisión, exhaustividad, ROC-AUC, Average Precision, Brier, cobertura y tiempos de ajuste e inferencia. Incluir el preprocesamiento en la medición de inferencia.
- Medir la brecha entre entrenamiento y validación al mismo umbral. Para WoE por grupos usar la matriz realmente entregada al estimador durante el ajuste. Identificar las métricas de entrenamiento como descriptivas.

### R17 · Protocolo temporal propuesto para el lote

| Ajuste | Evaluación | Uso |
| --- | --- | --- |
| Agosto | Septiembre | Primera comparación |
| Agosto y septiembre | Octubre | Segunda comparación y estabilidad |
| Agosto a octubre | Noviembre | Contraste de finalistas y elección del umbral definitivo |
| Versión congelada | Diciembre | Prueba independiente fuera del lote |

- Separar por mes calendario. Reajustar imputación, escalamiento, nudos, intervalos y WoE en cada bloque. Incluir en la caché la huella de la población de ajuste y sus meses. Mantener la exclusión por cliente en WoE por grupos.
- Reunir por receta los scores de septiembre y octubre obtenidos fuera del ajuste. Elegir un único umbral exploratorio por F1 conjunto. Mostrar el rendimiento mensual a ese umbral y a 0,5. Señalar que ambos meses participaron en la selección.
- Comparar los finalistas en noviembre con su umbral exploratorio fijo. Elegir por F1 de la clase 1 con los desempates de la sección 5. Después ajustar el umbral definitivo del candidato en noviembre y congelarlo. Separar ambos resultados en MLflow.

### R18 · Selección progresiva

1. Ejecutar las configuraciones iniciales sin búsqueda de hiperparámetros. Conservar la referencia constante en cada mes.
2. Antes de descartar familias, comparar una alternativa por familia en septiembre y octubre. Variar regularización en logística y complejidad de los árboles. Fijar las alternativas en TOML antes de ejecutar.
3. Proponer hasta cuatro finalistas por F1 conjunto. Documentar diferencias mensuales, precisión, coste e interpretabilidad. Justificar excepciones al orden y señalar si ningún candidato supera la constante.
4. Revisar el aporte de variables según la sección 5 antes de consultar noviembre. Decidir con la evidencia si se justifica una búsqueda con Optuna. Su incorporación y presupuesto quedan para una ronda posterior.

### Verificación prevista

- R15–R16. Probar las 18 recetas sintéticas, recargar modelos, conciliar métricas con casos conocidos y comprobar en MLflow fallos, reintentos y comparaciones incompatibles.
- R17. Cambiar etiquetas de meses posteriores y verificar que se conservan transformaciones y scores anteriores. Confirmar que el lote inicial no carga filas de noviembre, diciembre ni enero.
- R18. Probar empates, ausencia de mejora frente a la constante y reproducibilidad de la selección. Documentar la limitación de contar con solo dos meses de comparación exploratoria.

## Decisiones pendientes

- Confirmar unidad, interpretación de la respuesta, disponibilidad histórica y maduración de etiquetas antes de evaluar rendimiento real. Las pruebas sintéticas pueden avanzar independientemente.
- Acordar el F1 mínimo de negocio. Mantener separado ese criterio del umbral de clasificación aprendido en noviembre.
- Fijar en las recetas los grupos de ajuste, suavizado y parámetros de cada ensayo antes de ejecutarlo. Documentar las tolerancias numéricas de reproducción según el entorno verificado.
