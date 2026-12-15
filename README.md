# Propensión y cobranza

Estimar la aceptación de opciones de pago por obligación para el mes siguiente y apoyar al agente conversacional con herramientas MCP.

**[Spec 003 · Experimentación cerrada](specs/003-componentes-experimentacion/tasks.md#selección-de-variables-históricas)** · [Spec 004 · Ingeniería de variables cerrada](specs/004-ingenieria-variables/tasks.md#cierre-de-la-feature-004) · [Perfiles](#perfil-histórico-y-woe) y [comportamiento de pago](#comportamiento-histórico-de-pago) evaluados. [Historial de aceptación](#historial-de-aceptación-y-otras-obligaciones) evaluado. La [ronda de IV](#mapa-de-iv-y-combinaciones) prioriza EXP-125 con 14 variables y F1 de noviembre de 0,691743. Objetivo externo de F1 ≥ 0,715 en enero.

## Por dónde empezar

- [Abrir los microservicios con Docker o Bash](#abrir-los-microservicios-con-docker-o-bash)
- [Consultar el lote histórico en Gradio](specs/008-agente-conversacional/tasks.md#abrir-la-demo-en-gradio) · [Evaluar con OpenRouter](specs/008-agente-conversacional/tasks.md#comparar-modelos-de-openrouter) · [Revisar resultados](specs/008-agente-conversacional/tasks.md#revisar-resultados-de-la-demo) · [Especificación 008](specs/008-agente-conversacional/spec.md)
- [Seleccionar la población en memoria](#seleccionar-la-población-en-memoria)
- [Revisar resultados en MLflow](#revisar-resultados-en-mlflow)
- [Recomendaciones y predicción de enero](docs/recomendaciones.md)
- [Producto y reglas](docs/product.md) · [Diseño técnico](docs/tech.md) · [Proceso y resultados](docs/process.md)
- [Instrucciones del repositorio](AGENTS.md) · [Plantillas para nuevas especificaciones](specs/templates/)

## Abrir los microservicios con Docker o Bash

Desde la raíz del repositorio, prepara una copia escribible de la publicación `reports/008-agente-conversacional/contexto-verificacion.sqlite`. Si falta, sigue los [pasos para publicar el contexto](specs/008-agente-conversacional/tasks.md#verificar-la-consulta-histórica). Crea `services/conversational-agent/.env` a partir de [`.env.example`](services/conversational-agent/.env.example) y configura allí `OPENROUTER_API_KEY`.

### Docker Compose

Con Docker y Compose instalados, ejecuta lo siguiente con la cuenta que posee la publicación SQLite.

```bash
mkdir -p -m 700 reports/010-arranque-servicios
export DEMO_UID="$(id -u)" DEMO_GID="$(id -g)"
docker compose up --build
```

- Abre [Gradio](http://127.0.0.1:8010/demo/). MCP escucha dentro de la red de Compose.
- Para arrancar solo las consultas, usa `docker compose up --build collections-mcp`. Con MCP en ejecución, puedes arrancar solo el agente con `docker compose up --build --no-deps conversational-agent`.
- Detén con Ctrl+C y retira los contenedores con `docker compose down`. La publicación, el registro de MCP y las sesiones quedan en sus directorios locales. Puedes definir `DEMO_COLLECTIONS_DIR` y `DEMO_AGENT_DIR` para usar otros directorios existentes y escribibles. La publicación se llama `contexto-verificacion.sqlite` dentro del primero.

### Bash en Linux y EC2

Con [`uv`](https://docs.astral.sh/uv/getting-started/installation/) y `curl` disponibles, ejecuta `bash iniciar-servicios.sh`. Para iniciar cada servicio en su propia terminal, usa `bash iniciar-servicios.sh mcp` y `bash iniciar-servicios.sh agente`. Detén con Ctrl+C. El script acepta `DEMO_COLLECTIONS_DIR` y `DEMO_AGENT_DIR` y conserva los mismos directorios por defecto que Compose.

En una EC2 existente, deja el repositorio, la copia de la publicación y la configuración de OpenRouter en la instancia. Desde tu equipo, abre una sesión SSH con reenvío del puerto 8010. Sustituye la ruta de la llave, el usuario de la AMI y el host. En el grupo de seguridad, permite SSH desde tu IP. [Conexión SSH a EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-linux-inst-ssh.html).

```bash
ssh -i ~/.ssh/demo-ec2.pem -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:8010:127.0.0.1:8010 usuario@host-ec2
```

En esa sesión, ejecuta `bash iniciar-servicios.sh` desde el repositorio y abre [Gradio](http://127.0.0.1:8010/demo/) en tu equipo. Ambos procesos escuchan en el localhost de EC2.

[Especificación de arranque y verificaciones](specs/010-arranque-servicios/tasks.md).

## Consultar obligaciones y scores en local

El [servicio de consultas](services/collections-mcp/src/app.py) expone FastAPI y MCP en el mismo proceso. Desde la raíz del repositorio, instalar el entorno e importar la entrega v1. Se necesitan los archivos locales de la 005 y las fuentes de enero y diciembre. La importación comprueba las huellas y reutiliza una carga idéntica.

```zsh
uv sync --locked --project services/collections-mcp
uv run --locked --project services/collections-mcp python services/collections-mcp/src/importar.py --periodo 2024-01
```

Desde la terminal de Linux (zsh), iniciar el servidor en localhost. Detenerlo con Ctrl+C.

```zsh
uv run --locked --project services/collections-mcp uvicorn app:app --app-dir services/collections-mcp/src --host 127.0.0.1 --port 8000 --no-access-log
```

- Listar con `GET /clientes/{cliente}/obligaciones`. Cada elemento devuelve `numero`, producto, mes de observación y un `obligacion_id` que distingue incluso dos registros con el mismo número.
- Consultar con `GET /obligaciones/{obligacion_id}/propension` usando el identificador tal como lo devolvió el listado.
- Si se conoce el número actual, usar `GET /obligaciones/por-numero-actual/{numero}/propension`. Para el original, usar `GET /obligaciones/por-numero-original/{numero}/propension`. Enviar el número como texto, incluidos sus ceros iniciales.
- Ambas búsquedas consultan el último lote. Una coincidencia devuelve el score (200), ninguna devuelve `sin_score_para_el_periodo` (404) y varias devuelven `obligacion_ambigua` (409) con las candidatas. Cada candidata incluye cliente, original, actual y la referencia para la consulta exacta.
- Conectar el cliente MCP a `http://127.0.0.1:8000/mcp`. Usar `listar_obligaciones(cliente)` y `consultar_propension(obligacion_id)`. Las herramientas por número son `consultar_propension_por_numero_actual(numero)` y `consultar_propension_por_numero_original(numero)`.
- El servicio confía en el acceso de red. Cualquier consumidor que pueda alcanzarlo puede consultar cualquier cliente. El arranque local escucha en `127.0.0.1`. La restricción de acceso de un futuro despliegue corresponde a la infraestructura.
- Cada respuesta incluye `consulta`, el identificador para reconstruirla. Consultar por identificador o filtrar por fecha UTC, operación y estado. En HTTP el estado corresponde al código numérico y en MCP admite `exito` o `error`.
- SQLite y el registro técnico de contingencia quedan en `reports/007-consultas/`. Se pueden configurar con `COBRANZA_DB` y `COBRANZA_LOG`. El historial es de uso local del operador.

```zsh
uv run --locked --project services/collections-mcp python services/collections-mcp/src/historial.py --id ID_DE_CONSULTA
uv run --locked --project services/collections-mcp python services/collections-mcp/src/historial.py --operacion consultar_propension --estado 404
```

[Requisitos y evidencia de validación](specs/007-consulta-obligaciones-propension/tasks.md).

## Código y pruebas

Los comandos del servicio permanecen en [`src/`](services/propensity/src/). Cada carpeta funcional tiene su equivalente en [`tests/`](services/propensity/tests/). Las [plantillas HTML](services/propensity/src/templates/) se guardan juntas en `src/templates/`.

| Función | Código | Pruebas |
| --- | --- | --- |
| Exploración y población | [exploration](services/propensity/src/exploration/) | [exploration](services/propensity/tests/exploration/) |
| Preparación de datos | [preparation](services/propensity/src/preparation/) | [preparation](services/propensity/tests/preparation/) |
| Validación estadística | [validation](services/propensity/src/validation/) | [validation](services/propensity/tests/validation/) |
| Claves, rutas y huellas | [shared](services/propensity/src/shared/) | [shared](services/propensity/tests/shared/) |

## Consultar datos y recetas

Desde la raíz, consultar la versión validada y comprobar una receta sin ajustar modelos.

```bash
uv run --locked --project services/propensity python services/propensity/src/experiment.py catalog cuotas-pagos:v1
uv run --locked --project services/propensity python services/propensity/src/experiment.py validate services/propensity/recipes/logistic-woe.toml
```

- El [catálogo](services/propensity/datasets.toml) conserva las rutas de la Spec 002. Una nueva preparación puede generar otra huella al cambiar código o dependencias. No reasignar una versión publicada.
- Las [recetas](services/propensity/recipes/) declaran ramas por columnas. Usar `columns = "*"` para todos los predictores o una lista explícita por rama. Los pasos se aplican en orden. Cada rama debe usar columnas distintas.
- [Comandos de ejecución y MLflow](specs/003-componentes-experimentacion/plan.md#ejecución-local) · [Pruebas, resultados y pendientes](specs/003-componentes-experimentacion/tasks.md).

## Seleccionar la población en memoria

El [perfil de ejemplo](services/propensity/population.toml) toma el 20 % de los **clientes** de agosto a octubre y conserva sus obligaciones. Usa noviembre completo y deja la validación cruzada desactivada. Sin `--population`, las recetas siguen usando las particiones completas.

Desde la raíz, revisar la selección y validar una receta sin entrenar. La vista previa muestra filas, clientes, clases, pagos observados y fracciones efectivas por mes.

```bash
uv run --locked --project services/propensity python services/propensity/src/experiment.py preview services/propensity/population.toml
uv run --locked --project services/propensity python services/propensity/src/experiment.py validate services/propensity/recipes/logistic.toml --population services/propensity/population.toml
```

En `[split]`, asignar meses de desarrollo en orden y sin solaparlos. Diciembre completo queda reservado para `final` y enero para inferencia. En `[sampling.train]` y `[sampling.validation]`, elegir una estrategia por partición.

| `strategy` | Unidad | Otros campos |
| --- | --- | --- |
| `full` | Todas las filas | Ninguno |
| `random` o `stratified` | Filas al azar o por clase | `fraction`, `seed` |
| `grouped` o `stratified_grouped` | Clientes completos al azar o por composición de clases | `fraction`, `seed`, `group_by = "cliente"` |

La cantidad se redondea al entero más cercano. Revisar `row_fraction`, `client_fraction` y `rate_change` en la vista previa. Las muestras pequeñas pueden dejar categorías de WoE clásico con una sola clase.

### Validación interna opcional

Para separar clientes entre pliegues, reemplazar el bloque `[cross_validation]` del perfil por este ejemplo.

```toml
[cross_validation]
strategy = "stratified_group_kfold"
group_by = "cliente"
folds = 3
seed = 42
```

- `group_kfold` y `stratified_group_kfold` separan clientes. Pueden mezclar meses. Para `kfold` o `stratified_kfold` quitar `group_by`.
- `temporal` usa solo `folds` y `strategy`. Valida sobre los últimos meses de entrenamiento con los meses anteriores disponibles. Un cliente puede aparecer en meses distintos.
- Con validación interna, `run` evalúa solo pliegues de entrenamiento. Para volver al contraste externo, dejar únicamente `strategy = "none"` en este bloque. Los grupos internos de WoE se configuran aparte en cada receta.

Para una comparación exploratoria se pueden pasar varias recetas en una ejecución para compartir la selección.

```bash
uv run --locked --project services/propensity python services/propensity/src/experiment.py run services/propensity/recipes/logistic.toml services/propensity/recipes/xgboost.toml --population services/propensity/population.toml
```

En MLflow, filtrar por `tags.stage = 'internal'` o `tags.stage = 'validation'`. Abrir `population.json` para ver el perfil y las huellas. En validación interna, consultar `fold_1/metrics.json` y los demás pliegues. Solo la validación externa permite congelar un modelo.

## Modelo final y predicciones de enero

- [Entrega v2 de enero](reports/005-optimizacion/refit-v2/resultado_prueba.csv) con agosto–diciembre y [comparación con v1](reports/005-optimizacion/refit-v2/delivery.json). El experimento [13-final-refit](http://127.0.0.1:5000/#/experiments/14) conserva el diagnóstico y el reajuste. V2 requiere calificación externa.
- La [entrega v1](reports/005-optimizacion/final/resultado_prueba.csv) y su [resumen](reports/005-optimizacion/final/delivery.json) están fuera de Git. Evitar publicar datos individuales.
- En [MLflow local](http://127.0.0.1:5000) consultar **Models → propensity-003 → Version 1** y **Experiments → 12-final-evaluation**. Usar la base de [la ronda exploratoria](#repetir-la-ronda-exploratoria).
- Para verificar una entrega existente sin volver a evaluar, configurar LightGBM y ejecutar desde la raíz.

```bash
uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_delivery.py
uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_refit.py
```

- La [evidencia del cierre](specs/005-optimizacion-seleccion-modelo/tasks.md) documenta la reproducción de noviembre, la prueba reservada y la generación del archivo. La calificación de enero corresponde al evaluador externo.

## Mejora predictiva · 006

- [Diagnóstico y decisión](specs/006-mejora-predictiva/tasks.md) · [Panel de errores](reports/006-mejora-predictiva/25636ae0dad741e09c63ab8669f777f7/dashboard.html) · [Comparación de recetas](reports/006-mejora-predictiva/a56e0e6d9758414e8a929f62524e4bda/comparison.csv).
- En [MLflow local](http://127.0.0.1:5000) consultar los experimentos 14 a 20. Filtrar por `tags.feature = '006'` y por ronda. La ejecución principal de `20-final-challengers` contiene los intervalos pareados y la decisión.
- Desde la raíz, configurar [LightGBM](#repetir-la-ronda-exploratoria). Para verificar la ronda existente sin volver a entrenar, ejecutar lo siguiente.

```bash
uv run --locked --project services/propensity python services/propensity/tests/evaluation/check_006.py 25636ae0dad741e09c63ab8669f777f7 a56e0e6d9758414e8a929f62524e4bda
```

Para reproducir el diagnóstico, ejecutar el primer comando. Revisar su carpeta en `reports/006-mejora-predictiva/` y usar el identificador impreso en lugar de `ID_DIAGNOSTICO`. El segundo comando inicia una ronda nueva de entrenamiento. No genera entregas de enero.

```bash
uv run --locked --project services/propensity python services/propensity/src/error_analysis --model-version 1
uv run --locked --project services/propensity python services/propensity/src/challengers --diagnosis ID_DIAGNOSTICO
```

## Selección del modelo · 005

La [confirmación en MLflow](http://127.0.0.1:5000/#/experiments/12) seleccionó EXP-125 ajustada con F1 de noviembre de 0,693456 y brecha de +0,000592. La versión 1 conserva el umbral 0,3466357493298842.

- Consultar el [plan](specs/005-optimizacion-seleccion-modelo/plan.md) y la [evidencia](specs/005-optimizacion-seleccion-modelo/tasks.md).
- Abrir [MLflow local](http://127.0.0.1:5000) con la base de `reports/003-experimentos` indicada en [la ronda exploratoria](#repetir-la-ronda-exploratoria). Elegir `09-algorithm-comparison`, `10-hyperparameter-tuning` o `11-full-training`.
- Filtrar por `tags.feature = '005'`. Consultar `decision.json` y `comparison.csv` en **Artifacts**. En el ajuste, la tabla incluye las referencias de la muestra. La confirmación solo compara ajustes completos.
- `paired.csv` expresa cada diferencia como receta menos referencia. `business.csv` resume las tasas y probabilidades por grupo. Descargar `curves.html` y `gaps/dashboard.html` para ver ROC, calibración y brechas.
- Para repetir desde cero, configurar [LightGBM](#repetir-la-ronda-exploratoria) y ejecutar el siguiente bloque desde la raíz. Requiere los tres controles históricos de la 004. Inicia una búsqueda nueva de hasta 26 ajustes.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked --project services/propensity python services/propensity/src/experiment.py optimize --stage all
```

Para reanudar, añadir `--from-round ID_RONDA` con el identificador de `reports/005-optimizacion/<ronda>/round.json`. El comando verifica las huellas y reutiliza ejecuciones terminadas. El plan describe cómo ejecutar una etapa a la vez. Diciembre y enero quedan fuera del comando.

## Revisar resultados en MLflow

Desde la raíz del repositorio, abrir la demostración sintética más reciente. La interfaz se ejecuta en [127.0.0.1:5000](http://127.0.0.1:5000). Detenerla con Ctrl+C.

```bash
demo=$(find reports -maxdepth 1 -type d -name '003-demo-*' -printf '%T@ %p\n' | sort -nr | head -1 | cut -d' ' -f2-)
db="$demo/pytest/test_lifecycle0/tracking/mlflow.db"
test -f "$db" && uv run --locked --project services/propensity mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri "sqlite:///$db" --no-serve-artifacts
```

1. En **Experiments**, abrir `propensity-003`. La demostración contiene ocho validaciones completadas, un fallo intencional y una evaluación final sintética.
2. Filtrar con `tags.stage = 'validation' AND attributes.status = 'FINISHED'`. Seleccionar las tres estrategias de un mismo modelo y pulsar **Compare**. Las dos ejecuciones de `logistic-woe:v1` prueban la repetición con y sin caché.
3. Confirmar que coincidan `version` y `predictors`. Revisar `f1` al umbral elegido, `threshold`, `f1_half` al umbral 0,5, `precision` y `recall`. Consultar `observed_rows` y `missing_rows` antes de interpretar los resultados por historial.
4. Abrir **Artifacts** en cada ejecución. Revisar `recipe.json` para los pasos configurados, `steps.json` para su origen y reutilización, y `candidate/metadata.json` para el umbral y las huellas. La etiqueta `reference_run` enlaza la comparación guardada. En **Notes** se puede completar la reseña.
5. Mantener las ejecuciones de `test` fuera de la selección. Las métricas de la demostración solo comprueban el flujo técnico.

### Comparar las tablas WoE

En **Parameters**, revisar `strategy`. Cada receta de logística tiene una equivalente con prefijo `xgboost`.

| Receta | Estrategia | Codificación de entrenamiento |
| --- | --- | --- |
| `logistic-woe-classic:v1` | `classic` | Mapa completo sin suavizar. Una categoría observada con una sola clase detiene la ejecución. |
| `logistic-woe-smoothed:v1` | `smoothed` | Mapa completo con 0,5 añadido por clase en las categorías observadas. |
| `logistic-woe:v1` | `cross_fit` | Cinco grupos por cliente. Cada grupo se codifica con los demás y suavizado de 0,5. |

Las dos tablas completas incluyen la propia etiqueta de entrenamiento. Usarlas como controles experimentales por el riesgo de sobreajuste.

Abrir **Artifacts → woe.csv** y filtrar por `variable` y `map`.

- `train` contiene el mapa completo que se aplica a validación y, tras congelar el modelo, a prueba. Los mapas `fold_1` a `fold_5` corresponden al entrenamiento por grupos. No sumar mapas entre sí.
- `interval` identifica el nivel o los límites exactos. Cero y ausencia tienen categorías propias. Los valores discretos nuevos caen en «Otros». Los extremos continuos usan los intervalos abiertos hacia infinito.
- `count`, `frequency`, `zeros`, `ones` y `rate` describen la población del mapa. `woe` es el valor que reemplaza la categoría.
- `iv_raw` y `iv_applied` son aportes al IV descriptivo y al IV con el tratamiento elegido. Con «separación», el IV descriptivo es infinito y la celda queda vacía. Con «sin soporte», el peso aplicado es cero y la categoría no aporta al IV.

### Reproducir la demostración

Los resultados locales quedan fuera de Git. Si falta la base, ejecutar la prueba en una carpeta nueva y repetir el comando anterior. Usar siempre una carpeta nueva porque pytest limpia su directorio temporal.

```bash
mkdir -p reports
demo=$(mktemp -d "$PWD/reports/003-demo-XXXXXXXX") && uv run --locked --project services/propensity pytest services/propensity/tests/tracking/test_runs.py -q -W error --basetemp "$demo/pytest"
```

### Repetir la ronda exploratoria

El comando `batch` entrena [ocho recetas](services/propensity/src/evaluation/rounds.py) en serie. Comparte la selección en memoria y recalcula las transformaciones para medir los tiempos sin caché. Cada repetición crea ocho ejecuciones nuevas.

LightGBM requiere `libgomp.so.1`. Si el sistema ya la tiene, omitir este bloque. En Ubuntu 22.04 amd64 se puede usar una copia local sin sudo. Ejecutar desde la raíz. Repetir el `export` en cada sesión que use LightGBM o ejecute las pruebas.

```bash
uv sync --locked --project services/propensity
openmp="$PWD/services/propensity/.venv/openmp"
mkdir -p "$openmp"
(cd "$openmp" && apt-get download libgomp1 && dpkg-deb -x libgomp1_*.deb .)
export LD_LIBRARY_PATH="$PWD/services/propensity/.venv/openmp/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
```

Conservar el [perfil de la ronda](services/propensity/population.toml) para reproducir el muestreo por cliente y la validación en noviembre.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run --locked --project services/propensity python services/propensity/src/experiment.py batch
```

### Consultar experimentos reales

Detener la demostración y abrir la base independiente del servicio. Si aún no existe, el comando no inicia el servidor.

```bash
db=reports/003-experimentos/mlflow.db
test -f "$db" && uv run --locked --project services/propensity mlflow server --host 127.0.0.1 --port 5000 --backend-store-uri "sqlite:///$db" --no-serve-artifacts
```

1. Abrir [MLflow local](http://127.0.0.1:5000) y seleccionar `01-baselines`.
2. Filtrar por `tags.round = 'exploracion-v1-33bbefa6cdaf431aa96e9643f0c612b8'` y ordenar por `metrics.f1` de mayor a menor.
3. Comparar `f1_half`, `f1`, `threshold`, `train_f1`, `f1_gap`, `roc_auc`, `average_precision` y `brier`. Un Brier menor indica menor error cuadrático de las probabilidades.
4. Abrir la descripción de cada ejecución y sus artefactos. Descargar [comparison.csv](reports/003-experimentos/artifacts/2805d261fac04836abae14bb2214f532/artifacts/comparison.csv) o abrir [curves.html](reports/003-experimentos/artifacts/2805d261fac04836abae14bb2214f532/artifacts/curves.html) en el navegador. Cada ejecución contiene la misma comparación. En las logísticas WoE consultar también `woe.csv`.

### Mapa de IV y combinaciones

Abrir [08-iv-combinations](http://127.0.0.1:5000/#/experiments/9) y filtrar por `tags.round = 'iv-v1-c6e80b66e43349d5a0339cde5cb0bad3'`. En EXP-111, **Artifacts → iv-map** contiene el [mapa interactivo](reports/004-iv/c1e70f5047a3ddfd13bc0d63ab8cdbbc4a30dda597900f1242f8bb8b6553ed32/mapa-iv.html). Abrir el HTML descargado en el navegador.

- `iv.csv` ordena las variables por IV de entrenamiento con WoE neutro para faltantes. Revisar la cobertura y los grupos con una sola clase en `categorias.csv`.
- `iv-mensual.csv` muestra cobertura, niveles nuevos y deriva. En meses con cero observaciones, el cero del mapa corresponde a la ausencia de información.
- `dependencia.csv` mide la asociación entre las variables que entran en los contrastes. Consultar `comparison.csv` y `gaps/dashboard.html` en la raíz de los artefactos de cada ejecución.

Para reconstruir solo el mapa desde la raíz, usar el [entorno de LightGBM](#repetir-la-ronda-exploratoria) y el identificador de EXP-111 de la 4.4. Quitar `--audit-only` para ejecutar también los contrastes.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run --locked --project services/propensity python services/propensity/src/experiment.py iv-round 620e78009e8945adb16d6b0c9576835b --audit-only
```

### Evaluación de variables restantes

Abrir [07-remaining-features](http://127.0.0.1:5000/#/experiments/8). EXP-111 fue la candidata de 13 variables de la 4.4 y EXP-112 obtuvo el máximo exploratorio de noviembre. [Resultados y decisión](specs/004-ingenieria-variables/tasks.md#decisión-del-incremento-44). Revisar `comparison.csv` para los contrastes y `gaps/dashboard.html` para las brechas. El inventario y el estado de cada campo están en `remaining/audit.json`. El filtro `tags.experiment_code = 'EXP-028'` localiza el control de la ronda. Cada ejecución registra las variables añadidas en `tags.variables`.

Con el [entorno de LightGBM](#repetir-la-ronda-exploratoria), ejecutar desde la raíz. El primer comando realiza la auditoría. El segundo repite la auditoría y registra una nueva ronda.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked --project services/propensity python services/propensity/src/experiment.py remaining-audit
uv run --locked --project services/propensity python services/propensity/src/experiment.py remaining-round
```

### Historial de aceptación y otras obligaciones

En [MLflow local](http://127.0.0.1:5000) abrir **Experiments**. Cada ronda repite EXP-011 y EXP-028. Identificar las ejecuciones por su `run_id`.

- [06-acceptance-history](http://127.0.0.1:5000/#/experiments/6) · Filtrar por `tags.round = 'acceptance-v1-96b16fc3b57248d1b735db209d92dfed'`. Comparar EXP-030 y EXP-031 para aislar la aceptación previa. Revisar EXP-037 para la aplicación confirmada. [Tabla](reports/003-experimentos/artifacts/48b9282c1a184570b0e10d5d2a3098d3/artifacts/comparison.csv) · [Brechas](reports/003-experimentos/artifacts/48b9282c1a184570b0e10d5d2a3098d3/artifacts/gaps/dashboard.html).
- [05-customer-aggregates](http://127.0.0.1:5000/#/experiments/7) · Filtrar por `tags.round = 'customer-v1-ad55df803a0749bb80e9a8db0bce0c02'`. Comparar EXP-039 a EXP-041 con los controles. [Tabla](reports/003-experimentos/artifacts/c32335b4f1824412afa70774eb7bb1e5/artifacts/comparison.csv).
- En **Artifacts**, `comparison.csv` identifica el control de cada diferencia. Consultar `curves.html`, `gaps/dashboard.html` y `acceptance/audit.json` o `customer/audit.json`. Las cifras son de noviembre. Ver [evidencia y decisiones](specs/004-ingenieria-variables/tasks.md#incremento-43--aceptación-previa-y-organización-de-mlflow).
- Las rondas históricas también se conservan en `propensity-003`. Evitar sumarlas dos veces. Los enlaces de los experimentos corresponden a esta base local.

Desde la raíz con el [entorno de LightGBM](#repetir-la-ronda-exploratoria), ejecutar solo el comando necesario. `migrate` muestra el inventario. Con `--apply` respalda, ensaya y verifica las copias. Ya se aplicó en esta base. `acceptance-audit` calcula agregados sin entrenar. `history-rounds` crea nuevas ejecuciones. Para repetir una sola ronda usar `acceptance-round` o `customer-round`.

```bash
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
uv run --locked --project services/propensity python services/propensity/src/experiment.py migrate
uv run --locked --project services/propensity python services/propensity/src/experiment.py acceptance-audit
uv run --locked --project services/propensity python services/propensity/src/experiment.py history-rounds
```

### Comportamiento histórico de pago

En `04-payment-behavior`, filtrar por `tags.round = 'pagos-v1-1746540111c3425eb6d53a49caf3ef32'`. Consultar la [decisión](specs/004-ingenieria-variables/tasks.md#decisión-del-incremento-42), [tabla](reports/003-experimentos/artifacts/3fc037aae1104309af5684f18ee7121c/artifacts/comparison.csv), [curvas](reports/003-experimentos/artifacts/3fc037aae1104309af5684f18ee7121c/artifacts/curves.html) y [brechas](reports/003-experimentos/artifacts/3fc037aae1104309af5684f18ee7121c/artifacts/gaps/dashboard.html).

- Comparar `f1`, `delta_f1`, `delta_low`, `delta_high` y `f1_gap`. Los límites son diferencias frente a EXP-011. Las métricas `complete_f1`, `partial_f1` y `absent_f1` agrupan por meses comparables de la obligación objetivo.
- Revisar `payment/audit.json` para calidad y cobertura, `payment/protocol.json` para el remuestreo y `recipe.json` para verificar las columnas.
- Desde la raíz, usar el [entorno de LightGBM](#repetir-la-ronda-exploratoria). El primer comando solo audita. El segundo repite la auditoría y entrena una ronda nueva. Requiere los datos y el registro local original de EXP-011.

```bash
uv run --locked --project services/propensity python services/propensity/src/experiment.py payment-audit
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run --locked --project services/propensity python services/propensity/src/experiment.py payment-round
```

### Perfil histórico y WoE

En `03-customer-profile`, filtrar por `tags.round = 'perfiles-v1-cd63c3160a4c47af9d39107adf9a349e'`. Ver [resultados y decisión](specs/004-ingenieria-variables/tasks.md), [comparación](reports/003-experimentos/artifacts/b8a3c0a8b97b4a5aaec2952a58e6b4fb/artifacts/comparison.csv), [brechas](reports/003-experimentos/artifacts/b8a3c0a8b97b4a5aaec2952a58e6b4fb/artifacts/gaps/dashboard.html) y [mapas de EXP-015](reports/003-experimentos/artifacts/be0130e538034755b3278937fe42cdfa/artifacts/woe.csv).

- Comparar `f1`, `delta_f1`, `delta_low`, `delta_high`, `with_profile_f1` y `without_profile_f1`. Los límites corresponden al cambio frente a EXP-011, con cortes fijos.
- Revisar `profile/audit.json` para cobertura y calidad, `profile/protocol.json` para el remuestreo y las omisiones y `recipe.json` para la configuración aplicada.
- En `woe.csv`, filtrar por `code = 0`. Comparar `rate`, `reference_rate`, `woe_calculated` y `woe`. Los mapas por grupo solo usan la parte de entrenamiento que excluye a los clientes de ese grupo.

Desde la raíz y con el [entorno de LightGBM](#repetir-la-ronda-exploratoria), el primer comando audita sin entrenar. El segundo vuelve a auditar y entrena una nueva ronda. Requiere la base local con la ejecución original de EXP-011 y sus artefactos.

```bash
uv run --locked --project services/propensity python services/propensity/src/experiment.py profile-audit
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run --locked --project services/propensity python services/propensity/src/experiment.py profile-round
```

### Comparar ventanas históricas

En `02-feature-selection`, filtrar por `tags.round = 'seleccion-v1-d3d65bf3c91640d786346eb6f9a95127'`. [Tabla de selección](reports/003-experimentos/artifacts/4d7539fb303e4b4d93f4dd641cb77425/artifacts/comparison.csv) · [Distribuciones y cobertura de las 14 variables](reports/003-experimentos/artifacts/4d7539fb303e4b4d93f4dd641cb77425/artifacts/monthly.csv) · [Curvas](reports/003-experimentos/artifacts/4d7539fb303e4b4d93f4dd641cb77425/artifacts/curves.html).

Para repetir las seis ejecuciones desde la raíz, usar el [entorno de LightGBM](#repetir-la-ronda-exploratoria) y el perfil original de muestreo por cliente.

```bash
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 uv run --locked --project services/propensity python services/propensity/src/experiment.py selection
```

Cada ejecución guarda la configuración resuelta en `recipe.json`. EXP-012 se construye con los resultados de EXP-009 a EXP-011. Consultar la [regla de selección](specs/003-componentes-experimentacion/plan.md#selección-de-variables-históricas).

### Comparar brechas de generalización

En MLflow, abrir **Artifacts → gaps** de cualquier ejecución de la ronda. Descargar [dashboard.html](reports/003-experimentos/artifacts/2805d261fac04836abae14bb2214f532/artifacts/gaps/dashboard.html) para explorar las cuatro gráficas en el navegador. La [tabla de brechas](reports/003-experimentos/artifacts/2805d261fac04836abae14bb2214f532/artifacts/gaps/comparison.csv) incluye los identificadores de las ocho ejecuciones.

- `f1_gap` compara entrenamiento y validación al mismo corte seleccionado en noviembre. `f1_gap_half` usa 0,5. Las gráficas los muestran en puntos porcentuales.
- `f1_gap_relative` divide la brecha al corte elegido entre el F1 de validación. Si este vale cero se omite la razón. Multiplicar por 100 para expresarla como porcentaje.
- `roc_auc_gap` y `average_precision_gap` restan validación a entrenamiento. `brier_gap` resta entrenamiento a validación porque un error mayor es peor.
- Una brecha positiva indica deterioro en validación. Puede reflejar sobreajuste o cambios en la población. El corte elegido en noviembre limita la interpretación de la brecha de F1.

Las nuevas validaciones externas calculan estas métricas automáticamente. El comando `batch` también genera las gráficas. Para enriquecer la ronda inicial sin entrenar ni duplicar métricas, ejecutar desde la raíz.

```bash
uv run --locked --project services/propensity python services/propensity/src/experiment.py gaps exploracion-v1-33bbefa6cdaf431aa96e9643f0c612b8
```

## Reportes locales

Los informes se agrupan en `reports/` por número de especificación. Los datos permanecen en `data/`. Ambas carpetas de resultados quedan fuera de Git.

| Etapa | Informe |
| --- | --- |
| 001 · Exploración | [01 Inventario](reports/001-eda/01-inventario/inventory.md) · [02 Calidad](reports/001-eda/02-calidad/quality.md) · [03 Distribuciones](reports/001-eda/03-distribuciones/distributions.html) · [04 Hallazgos](reports/001-eda/04-hallazgos/findings.md) |
| 002 · Validación | [Informe interactivo](reports/002-validacion/d8f20f55fbd577e7ee95ba3b94a597c8c1a1ba4fda5bfe8c779e6b693a193fa9/report.html) · [Métricas](reports/002-validacion/d8f20f55fbd577e7ee95ba3b94a597c8c1a1ba4fda5bfe8c779e6b693a193fa9/metrics.json) |

## Reproducir el análisis

1. Colocar los CSV extraídos y un único `Metadata.xlsx` en `data/raw/`. Los datos locales quedan fuera de Git.
2. Seguir la [guía para ejecutar el EDA completo, repetir una etapa o correr pruebas](specs/001-datos-etiqueta/plan.md) desde la raíz.

## Preparar los datos para experimentos

Ejecutar desde la raíz con los CSV originales y el entorno de [propensity](services/propensity/).

```bash
uv run --locked --project services/propensity python services/propensity/src/prepare.py
```

Usar los archivos de `data/prepared/<version>/` y guardar el identificador impreso con cada experimento. Consultar el [plan de verificación](specs/002-preparacion-datos/plan.md) y la [versión validada](specs/002-preparacion-datos/tasks.md).

## Revisar las variables

Seguir la [guía de validación estadística](specs/002-preparacion-datos/plan.md#ejecución-y-comprobaciones) o consultar los [resultados resumidos](specs/002-preparacion-datos/tasks.md#validación-estadística). Cada versión genera su propia carpeta en `reports/002-validacion/<version>/`.
