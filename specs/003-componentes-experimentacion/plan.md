# Plan — Feature 003

[Cierre R25–R26](#selección-de-variables-históricas) · **R01–R14 aprobados** · [R19–R22 aprobados](#selección-en-memoria) · [R15–R18 aprobados](#comparación-de-ocho-recetas) · [Especificación](spec.md)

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
- Comparar los 14 predictores con los 11 recomendados y contrastar las ventanas según el [cierre aprobado](#selección-de-variables-históricas). Registrar cada cambio por separado. Proponer mayor precisión y después menor número de predictores para desempatar modelos. Documentar empates restantes antes de abrir diciembre.
- Probar con datos sintéticos el siguiente flujo reservado para el cierre del modelo. Congelar receta, modelo, transformaciones y umbral sin reajustarlos con noviembre. Recargar y comparar scores y clases en noviembre antes de habilitar la evaluación final. Registrar la versión en Model Registry y vincular la ejecución separada de diciembre. Mantener enero fuera del flujo.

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

## Comparación de ocho recetas

**Ronda exploratoria aprobada** · Sustituye la propuesta de 18 recetas.

- R15 · Comparar constante positiva, logística base, logística WoE clásica y con ajuste cruzado por cliente, XGBoost, LightGBM, CatBoost y Random Forest. Los árboles reciben valores originales.
- R16 · Registrar F1 a 0,5 y al umbral de máximo F1 de noviembre. Aplicar el mismo corte en entrenamiento. Comparar brecha, precisión, sensibilidad, ROC-AUC, AP, Brier y tiempos.
- R17 · Compartir los 14 predictores de `cuotas-pagos:v1` y el perfil en memoria. Entrenar con 20 % de clientes de agosto a octubre, semilla 42. Validar en noviembre completo. Reservar diciembre y enero.
- R18 · Reseñar cada ejecución en MLflow, comparar con la constante y recomendar la siguiente ronda. Sin validación cruzada externa, ajuste de hiperparámetros ni congelación.

Se admite provisionalmente la unidad cliente original, obligación actual y mes, la etiqueta original `var_rpta_alt` y la disponibilidad y maduración al corte. Falta confirmar estos supuestos. La etiqueta no acredita aceptación.

### Ejecución y verificación

- Fijar las dependencias con uv, extender el contrato y probar las recetas sintéticas.
- Medir el ajuste con transformación y la inferencia de validación en serie. Calcular las métricas de entrenamiento con la matriz usada al ajustar, incluido WoE cruzado.
- Probar métricas conocidas y el lote sintético con recarga. Ejecutar el lote real y comprobar huellas, tabla comparativa, ROC, calibración y reseñas en MLflow.

## Brechas de generalización

**R23–R24 aprobados** · Extender evaluación y MLflow sin dependencias adicionales.

- Calcular entrenamiento menos validación, invirtiendo Brier. Dividir la brecha de F1 por el F1 de validación para la relativa. Omitir la razón si el denominador es cero.
- Validar integridad de ronda, población, estado y métricas antes de enriquecer. Publicar tabla y gráfico interactivo con cuatro paneles. Evitar duplicados al repetir.
- Probar signos, denominador cero, comparación y repetición. Contrastar las ocho ejecuciones con las métricas originales y verificar los artefactos.

## Selección de variables históricas

**Cierre aprobado · R25–R26**. Sustituye el contraste inicial de cuotas aisladas por ventanas comparables. T07 cubre la comparación exploratoria. El uso real de T08 se reserva para el cierre del modelo.

- Repetir EXP-005 y el perfil de la primera ronda sin cambiar hiperparámetros. EXP-008 retira las tres variables marcadas para revisión en la 002.
- EXP-009 y EXP-010 comparan seis y tres meses con las mismas medidas de pago medio, cuota media, frecuencia positiva y meses observados. EXP-011 añade a los seis meses la recencia y las cuatro señales de un mes.
- EXP-012 parte de la ventana con mayor F1 de noviembre entre EXP-009 y EXP-010, con preferencia por seis meses en empate. Añadir recencia. Si EXP-011 mejora EXP-009, conservar pago reciente y cambio de cuota, evitando duplicar niveles de cuota y pago relativo. Es una hipótesis conjunta, sin atribuir la mejora a cada predictor.
- Comparar distribuciones por mes con Jensen-Shannon en bits respecto al entrenamiento, con intervalos aprendidos solo allí. Informar cobertura de pago observado y ventana completa. Registrar tabla, curvas, brechas y reseñas. Verificar las huellas de selección, la repetición de la referencia y las pruebas automatizadas.

## Decisiones pendientes

- Confirmar unidad, interpretación de la respuesta, disponibilidad histórica y maduración de etiquetas antes de evaluar diciembre. Las pruebas sintéticas pueden avanzar independientemente.
- Verificar externamente el objetivo F1 ≥ 0,715 en OOT. Es independiente del umbral de clasificación aprendido en noviembre.
- Fijar en las recetas los grupos de ajuste, suavizado y parámetros de cada ensayo antes de ejecutarlo. Documentar las tolerancias numéricas de reproducción según el entorno verificado.
