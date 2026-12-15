# Diseño técnico

## Implementado

- EDA local por lotes en Linux con Python, Pandas, openpyxl y Plotly. [Método, pruebas y ejecución](../specs/001-datos-etiqueta/plan.md).
- `shared/report_paths.py` agrupa informes y evidencia en `reports/001-eda/` por etapa y en `reports/002-validacion/` por versión. Los JSON históricos conservan las rutas y huellas de la ejecución original.
- [Las plantillas HTML](../services/propensity/src/templates/) se versionan en `src/templates/`. Cada generador registra la huella de su plantilla junto a las del código.
- [Código y pruebas por función](experimentacion.md#código-y-pruebas) en `services/propensity/`. Los comandos están en la raíz de `src/`. Las pruebas comparten datos sintéticos mediante `tests/conftest.py`.
- `shared/schema.py` centraliza columnas y claves. `shared/provenance.py` calcula las huellas con rutas relativas al servicio. Mover el código cambia el identificador de una nueva ejecución aunque los CSV coincidan.
- [Preparación por lotes](../specs/002-preparacion-datos/plan.md) y [experimentación local](../specs/003-componentes-experimentacion/plan.md). Evaluación de diciembre e inferencia local de enero con la receta de la 005.

## Datos para modelado

- `prepare.py` usa `preparation/datasets.py` para validar claves y etiquetas, separar periodos y alinear enero con la plantilla por ID. Los identificadores se leen como texto.
- `preparation/features.py` calcula las mismas 14 variables sobre los seis meses anteriores. Omite claves históricas ambiguas y conserva vacíos los valores desconocidos.
- Las cuatro particiones comparten un identificador y un manifiesto en `data/prepared/<version>/`. La publicación local conserva las versiones anteriores.
- En cada experimento, verificar la versión por SHA-256 y seleccionar solo las columnas de `predictors`. Reservar ID y periodo para trazabilidad.
- `validate_features.py` ejecuta `validation/analysis.py` y `validation/feature_stats.py` para verificar la versión y calcular estadísticas mensuales e intervalos de entrenamiento. Publica [métricas e informe interactivo](../specs/002-preparacion-datos/plan.md#validación-estadística-de-variables) en `reports/002-validacion/<version>/`.
- El análisis contrasta noviembre, omite las filas de diciembre y separa el diagnóstico de enero de las recomendaciones.
- Ajustar las transformaciones aprendidas únicamente en entrenamiento. Reservar diciembre para la evaluación final y enero para inferencia.

## Componentes y experimentos

- [Selección de ventanas](../services/propensity/src/evaluation/selection.py) genera recetas a partir de LightGBM y conserva la misma población en memoria. Calcula cobertura y divergencia Jensen-Shannon por variable y mes respecto al entrenamiento con sus intervalos fijos. Los meses sin dato se distinguen del pago cero. La historia corresponde a cada par cliente y obligación actual.

- [Perfil de población](../services/propensity/population.toml) independiente de las recetas. [DataSplitter, Sampler y CrossValidator](../services/propensity/src/sampling/) operan sobre posiciones en memoria. El muestreo estratificado por cliente distribuye cuotas proporcionales entre grupos de igual número de filas y positivos. El reparto por restos mayores conserva la cantidad de clientes solicitada y aproxima la proporción de clases.
- Las recetas de una invocación comparten posiciones. La caché de transformaciones para muestras y pliegues se limita a esa ejecución. Para particiones completas se conserva la caché en disco. La clave incluye la versión, las filas ordenadas de ajuste y el pliegue.
- MLflow almacena el perfil resuelto, conteos y huellas en `population.json`. La comparación calcula diferencias de F1 solo entre ejecuciones de la misma etapa con versión, evaluación y protocolo coincidentes. Las diferencias de entrenamiento se indican por separado.
- En validación interna cada pliegue ajusta su pipeline, incluido WoE, exclusivamente con sus filas de entrenamiento. Se elige un umbral exploratorio común sobre las predicciones de los pliegues excluidos. Las métricas por pliegue usan ese umbral. No se registra un candidato congelable en esta etapa.
- [Catálogo](../services/propensity/datasets.toml) y [recetas TOML](../services/propensity/recipes/) en la raíz del servicio. Los [contratos](../services/propensity/src/contracts/recipe.py) permiten ramas secuenciales independientes que se unen antes del estimador. El formato impide ciclos.
- [Composición](../services/propensity/src/pipelines/build.py) con Pipeline y ColumnTransformer. La caché de ajuste en `data/transformed/` identifica cada paso por sus entradas, configuración, semilla, código y entorno. El manifiesto conserva esquema, huella y ejecución de origen.
- [WoE](../services/propensity/src/transformations/features.py) aplica intervalos aprendidos sobre entrenamiento y admite tabla clásica, suavizada y por grupos de clientes. La estrategia, el suavizado y los grupos distinguen la codificación en caché. Los intervalos se reutilizan. El [informe agregado](experimentacion.md#comparar-las-tablas-woe) distingue el mapa completo y los mapas por grupo.
- [MLflow local](../services/propensity/src/tracking/local.py) conserva metadatos en SQLite y artefactos en `reports/003-experimentos/`. Los ensayos registran métricas agregadas y los candidatos guardan el pipeline de joblib junto al umbral. El registro de modelos apunta al directorio del candidato. Usar exclusivamente artefactos locales propios y conservar juntos base y archivos.
- La [ronda exploratoria](../services/propensity/src/evaluation/rounds.py) compara ocho recetas en serie. LightGBM requiere OpenMP de Linux. CatBoost se ejecuta sin escribir archivos auxiliares. Random Forest usa scikit-learn.
- El ajuste incluye las transformaciones sin caché. La inferencia mide el lote de validación completo con transformaciones. Los tiempos excluyen lectura, registro, recarga y cálculo de métricas.
- El F1 de entrenamiento usa la matriz de ajuste y el corte de noviembre. La brecha es entrenamiento menos validación. La calibración agrupa por cuantiles con hasta diez grupos. Las curvas y tablas se guardan sin claves individuales.
- [Brechas](../services/propensity/src/evaluation/gaps.py) sobre métricas agregadas. El comando `gaps` verifica recetas, población y protocolo antes de completar una ronda v1. Registra las métricas faltantes y guarda tabla, panel y huellas en `gaps/` sin cambiar la procedencia del entrenamiento.
- El entorno bloqueado usa XGBoost para CPU. SQLAlchemy queda en la serie 2.0 por la advertencia de obsolescencia al iniciar MLflow con 2.1 y pruebas estrictas.

## Perfil histórico y WoE por rama

- [Preparación](../services/propensity/src/preparation/profiles.py) · `customer-profile-history:v1` elige el corte elegible más reciente antes del mes objetivo dentro de seis meses. Resuelve conflictos antes de seleccionar. Aplica la misma foto a todas las obligaciones del cliente, sin rellenar campos desde otros cortes.
- [Auditoría](../services/propensity/src/evaluation/profile_audit.py) · Inspecciona la fuente de perfiles y su diccionario. Guarda en `reports/004-perfiles/<huella>/audit.json` datos agregados sobre calidad, cobertura, antigüedad del corte, deriva y procedencia. Excluye el mes objetivo y posteriores al reconstruir cada perfil.
- Se calculan meses completos desde la vinculación al inicio del mes de gestión y egresos sobre ingresos positivos del mismo corte. Se conservan egresos cero y ratios mayores que uno. Se descartan importes negativos, no finitos o ausentes.
- [Ronda](../services/propensity/src/evaluation/profile_round.py) · Comparte el cruce y la selección en memoria. La huella de auditoría se incorpora a la clave de ajuste. Cada rama de `woe:v2` requiere `bins:v1`, `strategy = "cross_fit"`, `folds`, `alpha` y `missing_strategy`. El caché distingue las políticas. Las recetas v1 conservan su comportamiento.
- `observed` aplica el WoE de la categoría faltante con suavizado de celdas. `neutral` aplica cero. `smoothed` multiplica el WoE calculado por n/(n+k), con n faltantes y k igual a la mediana del soporte de categorías observadas en ese ajuste. Una categoría sin soporte recibe cero.
- El informe de WoE registra valores observados y aplicados en entrenamiento y en cada grupo. El umbral de cada modelo es común a ambos grupos de cobertura. Las diferencias de F1 se estiman con 1.000 remuestreos pareados de clientes de noviembre, semilla 42 y cortes fijos.
- Estas recetas se generan en `profile-round`. Para repetirlas se requiere la base local de MLflow con EXP-011 y sus artefactos. El candidato serializado recibe las columnas ya enriquecidas. La preparación histórica no se ejecuta dentro del estimador.

## Comportamiento histórico de pago

- [Preparación](../services/propensity/src/preparation/payment_behavior.py) · `payment-behavior:v1` recorre el histórico en bloques. Incluye todas las obligaciones históricas de los clientes de la selección, incluso las que no aparecen entre las filas objetivo. Se conservan los seis meses calendario anteriores a cada predicción.
- Se reutiliza el control de fechas de la 002. Se omiten pares cliente-obligación ambiguos en un mismo mes. Para calcular cobertura se requiere cuota positiva y pago no negativo observado. El pago completo alcanza o supera la cuota, el parcial es positivo e inferior. Los meses sin soporte no entran en el denominador.
- La racha se cuenta desde el último mes y se interrumpe ante un hueco. Se registra si la ventana o el hueco impiden saber cuándo empezó. La regularidad se mide por la desviación absoluta mediana de los cocientes con al menos dos meses. El cambio compara el último cociente con la mediana de los cinco meses anteriores disponibles.
- El cálculo de otras obligaciones resta del total mensual de cada cliente la contribución de la obligación actual. El denominador cuenta pares obligación-mes válidos. La auditoría distingue ausencia de otras obligaciones observadas de ausencia de montos comparables.
- [Auditoría](../services/propensity/src/evaluation/payment_audit.py) · Comprueba la huella del archivo de la 002 y registra concordancia de importes, cobertura, asociación, correlaciones y deriva en `reports/004-pagos/<huella>/audit.json`. Los porcentajes del archivo se contrastan con el cociente por cien admitiendo el redondeo al entero. Las marcas y ajustes solo se usan para diagnóstico.
- [Ronda](../services/propensity/src/evaluation/payment_round.py) · Registra cada cambio de columnas en MLflow. Comparte con la ronda de perfiles la verificación de EXP-011, los intervalos pareados y la publicación de curvas y brechas. Los grupos de cobertura usan seis, uno a cinco o cero meses comparables, siempre al umbral de la receta. Los datos enriquecidos se calculan fuera del estimador, en memoria.

### Aceptación y exposición

- [Historial](../services/propensity/src/preparation/acceptance.py) · `acceptance-history:v1` resume todas las obligaciones anteriores de cada cliente por mes. Una aceptación explícita requiere a o b. La exposición conocida incluye a, b, c y d. La proporción divide meses con aceptación por meses expuestos. Los indicadores quedan ausentes sin exposición. Un cliente con solo e tiene cero meses conocidos. Sin registros, el conteo queda ausente.
- [Auditoría](../services/propensity/src/evaluation/acceptance_audit.py) · Comprueba las huellas de la fuente de desarrollo y del diccionario inventariado. El objetivo se toma de las filas seleccionadas. En las transiciones por cliente se usa el máximo mensual de cada evento. Al separar obligación actual, original y otras, cada fila objetivo cuenta una vez. En `transitions.csv`, −1 identifica falta de registros en `exposures` o una señal ausente en `previous`.
- [Contrastes](../services/propensity/src/evaluation/history_round.py) · Las recetas añaden una columna al control indicado en `comparison.csv`. Las obligaciones distintas requieren al menos un mes comparable en la ventana de seis meses y excluyen la actual. El remuestreo conserva juntas las filas del cliente y fija los umbrales de noviembre. Se comparan M−1 y M−2 porque el diccionario solo indica el mes.
- El enriquecimiento se ejecuta antes del estimador. Para reproducir las rondas se necesitan las fuentes, la auditoría del diccionario y los registros locales de EXP-011 y EXP-028.

### Experimentos locales

- [Destinos](../services/propensity/experiments.toml) · Cada comando de ronda resuelve su experimento. El registro de modelos sigue en `propensity-003`. Los identificadores de ejecución son únicos. Los códigos EXP pueden repetirse.
- [Migración](../services/propensity/src/tracking/migration.py) · El servicio bloquea la copia mientras entrena. Evitar otras escrituras externas. La copia se ensaya en una base temporal. Se verifica el historial, incluidos paso y tiempo, y el contenido de cada artefacto. El respaldo y el manifiesto quedan en `reports/004-mlflow/<huella>/`. El inventario inicial usa el experimento histórico.
- Para volver a los originales, abrir `propensity-003` y usar los identificadores de origen del manifiesto. Al combinar resultados, deduplicar por `tags.origin_run` o, si falta, `run_id`. Excluir copias pendientes o incompletas. Los archivos históricos conservan sus referencias originales. La recarga de candidatos comprueba el código y entorno de su versión.

### Evaluación de variables restantes

- [Cruces históricos](../services/propensity/src/preparation/remaining.py) · Usa el mes anterior para niveles y categorías de obligación y hasta tres meses para medias y cambios. La media omite meses sin dato. El cambio compara el último mes con la media de los dos anteriores disponibles. El perfil usa una sola foto válida de los seis meses previos. Las partidas ambiguas se excluyen antes de cruzar.
- [Auditoría y ronda](../services/propensity/src/evaluation/remaining_round.py) · Registra inventario por campo, cobertura, variación y Jensen–Shannon por mes. Repite los controles sobre las mismas filas. Contrasta cada propuesta con LightGBM y usa los mismos remuestreos de cliente para estimar diferencias. Las categorías se codifican por nivel con WoE cruzado por cliente. Faltantes y niveles desconocidos reciben el valor neutro.
- Los artefactos de auditoría quedan en `reports/004-restantes/<huella>/audit.json`. Los modelos y gráficos quedan en `07-remaining-features` del almacén local. La ronda genera las variables enriquecidas a partir de las fuentes suministradas y conserva la versión de datos del control.

### IV y combinaciones

- [Mapa por variable](../services/propensity/src/evaluation/iv_round.py) · La unión de las 61 señales y las 13 columnas de EXP-111 contiene tres coincidencias. El IV descriptivo sin suavizar queda vacío si algún intervalo observado contiene una sola clase. El IV aplicado usa suavizado de 0,5 por clase en intervalos con soporte y WoE cero para ausencias.
- Los cortes y niveles se fijan en agosto–octubre. El IV mensual se calcula dentro de esos mismos grupos con las frecuencias del mes. El contraste con WoE congelado usa la diferencia de distribuciones mensuales por clase ponderada por el WoE de entrenamiento. Un signo negativo indica inversión de la asociación agregada. Interpretar cada valor con su cobertura y soporte.
- La dependencia entre pares usa información mutua normalizada en filas con ambos valores observados y Jaccard de disponibilidad. La comparación de F1 se hace con 1.000 remuestreos de clientes, semilla 42 y umbrales fijos. Cada adición se compara con la receta que la precede y, si difiere, también con EXP-111.
- La reconstrucción verifica las huellas de las fuentes usadas y la población aprobada en la 4.4. Se omite la lectura de la fuente de scores excluidos. Las tablas se guardan en `reports/004-iv/<huella>/` y en los artefactos de MLflow del control y la receta elegida.

### Auditoría de negocio

El [verificador de EXP-125](../services/propensity/tests/evaluation/check_business.py) reconstruye las mismas filas y comprueba el F1 del modelo guardado antes de medir la sensibilidad por permutación. El cálculo usa el umbral registrado. Los archivos locales `business.csv` y `permutation.csv` se guardan por huella de IV y ejecución en `reports/004-iv/`.

Por mes e intervalo, `positive` es la proporción de unos de la etiqueta suministrada, `exposure` la proporción con oferta conocida y `acceptance` la proporción de aceptaciones explícitas entre las ofertas conocidas. Cada fila representa una obligación. La probabilidad media del modelo en noviembre corresponde a la etiqueta suministrada. Las tasas por grupo son descriptivas y pueden reflejar diferencias en exposición y en la composición de la cartera.

## Selección de la 005

- [Configuración](../services/propensity/optimization.toml) y [contrato](../services/propensity/src/contracts/optimization.py). Tres controles por identificador y dos niveles de complejidad por tres parejas de árboles y tasa.
- [Preparación](../services/propensity/src/preparation/optimization.py). Verificar las fuentes y reconstruir el mes previo por obligación y los seis meses de cobertura de otras obligaciones. Derivar la muestra del entrenamiento completo y conciliar sus claves con el selector. Ajustar las transformaciones por receta y escala. La etiqueta y los eventos del mes objetivo solo intervienen en sus funciones de supervisión y evaluación.
- [Comparación](../services/propensity/src/evaluation/optimization.py). Revisar en noviembre la dirección de la aceptación entre ofertas conocidas, la etiqueta y la probabilidad. Contrastar aceptación previa frente a rechazo, pagos en todos los meses observables frente a ninguno y mora de 1–14 días frente a más de 79. Una dirección inversa o sin soporte bloquea la receta para revisión. Son asociaciones descriptivas.
- Cada comparación usa las mismas filas y cortes fijos en 1.000 remuestreos por cliente. Las tres familias de variables consumen las mismas dos fuentes. Aplicar los [desempates aprobados](../specs/005-optimizacion-seleccion-modelo/plan.md) dentro de cada escala.
- Un bloqueo local serializa las rondas de búsqueda. Se guarda el estado por etapa con escritura atómica y huellas de código, configuración y población. MLflow conserva los intentos, incluidos fallos, que consumen presupuesto. Cada etapa admite un sucesor por ronda. La recuperación exige conservar las fuentes, los artefactos, el código y la base local.

## Congelación y entrega de la 005

- El registro usa las huellas de los módulos Python, el entorno y el modelo de la ejecución de entrenamiento. El [comando de cierre](../services/propensity/src/finalize) es un script Python independiente con su propia huella. Conserva los módulos de entrenamiento intactos y archiva código y configuración en `source.zip`.
- La referencia reproduce los scores de noviembre con el recorrido original. Se comprueban los identificadores ordenados, todas las métricas de validación al corte elegido y la curva de precisión y sensibilidad frente a MLflow. El recorrido de inferencia compara los bytes de todas las probabilidades mediante SHA-256 antes de congelar.
- El cierre verifica las fuentes y las particiones preparadas. Cada fila usa el mes previo para gestión, mora, segmento y producto, y seis meses previos para la cobertura de otras obligaciones. Diciembre y enero comparten la lectura de históricos. En v1 la etiqueta de diciembre solo se utiliza para evaluación.
- Un bloqueo de archivo protege el cierre local. `evaluation.json` conserva el resultado de diciembre por modelo, umbral y partición antes de publicarlo en MLflow. Un reintento recupera ese resultado y comprueba las métricas existentes. Conservar el directorio completo, los artefactos y la base de MLflow.
- Leer las claves de enero como texto. Componer el ID con cliente, obligación original y obligación actual separados por `#`. Ordenar según la plantilla, aplicar el umbral a la probabilidad sin redondear y comprobar la clase también con los cinco decimales publicados. La entrega se escribe mediante reemplazo atómico. MLflow recibe el resumen y la huella del CSV, sin identificadores individuales.

## Reajuste para la entrega v2

- [Comando de reajuste](../services/propensity/src/refit). Verificar la entrega v1, la receta, el código de inferencia y las fuentes. Reconstruir por bloques las matrices temporales de los 14 predictores. Se guardan localmente con huellas de claves, contenido, receta y versión. El comando las elimina al completar la entrega.
- En `13-final-refit`, la etapa `threshold_review` reproduce noviembre con el modelo original y puntúa diciembre con un ajuste auxiliar de agosto a noviembre. Cada mes queda fuera del ajuste que lo puntúa. El mejor corte de cada mes es descriptivo. Diciembre ya se observó en la evaluación de v1.
- La etapa `refit` aprende desde cero intervalos, mapas WoE y estimador con agosto a diciembre. Mantiene la semilla, las ramas, el tratamiento neutro de ausencias, los cinco pliegues agrupados por cliente y el umbral. Enero queda excluido del ajuste y de la revisión del umbral.
- El registro distingue el reajuste de la evaluación independiente de v1. El resultado incluye el resumen de cambios por ID y diferencia entre probabilidades publicadas. Los dos CSV quedan fuera de Git y de MLflow.

## Servicios propuestos

- `services/propensity/`: preparación, entrenamiento, evaluación y scoring.
- `services/conversational-agent/`: conversación, análisis de propuestas y cliente MCP.
- `services/collections-mcp/`: consultas de contexto, score, elegibilidad y simulaciones.
- Configuración y dependencias propias por servicio.
- Crear carpetas al implementar cada incremento autorizado.

## Diseño inicial del agente · 008

- [Especificación en curso](../specs/008-agente-conversacional/spec.md). El [primer incremento](../specs/008-agente-conversacional/tasks.md) implementa el dataset sintético versionado y la comparación inicial de recorridos con eventos de control.
- Integración local · Gradio llama a la API FastAPI del agente. El backend ejecuta el flujo y consulta cobranza mediante MCP por Streamable HTTP.
- La demo `/demo/` carga [estilos locales](../services/conversational-agent/src/presentation/demo.css) al montar Gradio. Los controles de inicio y envío distinguen los estados habilitado, deshabilitado y de foco. [Diseño de la demo](../specs/011-readme-y-demo/plan.md)
- La 007 aporta listados y scores. Deuda, elegibilidad, simulaciones, acuerdos y transferencia requieren contratos propios y respuestas sintéticas identificadas para el prototipo.
- Contexto y elegibilidad · Reusar la base de cobranza como fuente de una vista de contexto por cliente, obligación y periodo. Enero aporta la población y el score. Diciembre aporta el último contexto histórico disponible con fuente y fecha. La elegibilidad vigente requiere su propio contrato por obligación y fecha de gestión. Una preaprobación histórica solo se puede mencionar como oferta anterior si se verifica su exposición al cliente.
- `propensity` prepara el contexto. `collections-mcp` publica las versiones y sirve el contexto y la elegibilidad por MCP. Gradio consulta el ID enmascarado en el lote de enero de 2024 con scores v1. La aplicación histórica usa OpenRouter para orientar el turno y SQLite para sesiones, decisiones y comprobantes. El prompt contiene el mensaje redactado, estados recientes y posiciones. LangGraph valida la acción con el estado local y usa MCP como fuente de los hechos. OpenRouter también evalúa casos sintéticos mediante un comando separado. [Ejecución y verificación](../specs/008-agente-conversacional/tasks.md#consulta-histórica-en-gradio)
- Registrar por separado el disparador, el resultado del filtro por obligación, la obligación seleccionada y la apertura del sondeo. Una restricción de sondeo puede excluir una obligación antes de comparar scores. Mantener la acción de negocio y su evidencia disponibles para el evaluador. [Priorización propuesta](../specs/008-agente-conversacional/flujo-agentico.md#priorización-de-obligaciones-del-cliente)
- Propuesta de ejecución · Python 3.12, LangGraph para etapas y transiciones y Pydantic para contratos. La integración LLM acordada usa LiteLLM con OpenRouter. Dependencias y versiones se concretarán en el plan, con uv y bloqueo propio del servicio.
- LiteLLM configura OpenRouter con `OPENROUTER_API_KEY` y modelos con el formato `openrouter/<identificador-del-modelo>`. La clave se cargará desde el `.env` del backend. [Integración oficial](https://docs.litellm.ai/docs/providers/openrouter)
- Los modelos serán configurables, con prioridad inicial para opciones gratuitas. Las variantes `:free` tienen límites de uso y disponibilidad que se verificarán al seleccionar candidatos. [Modelos gratuitos de OpenRouter](https://openrouter.ai/collections/free-models)
- Propuesta para las comparaciones · Fijar un identificador de modelo por ejecución y registrar el modelo solicitado y el informado en la respuesta. Verificar salidas estructuradas y herramientas según el contrato elegido para cada candidato. La política de sustitución automática queda pendiente.
- Propuesta de persistencia · SQLite para conversaciones y eventos por etapa. Checkpoints para recuperación y referencias a consultas MCP para reconstruir la evidencia.
- Cada evento identificará conversación, turno, ejecución, etapa, intento, estado, fecha, transición y evidencia. El evaluador contrastará orden y resultados con el caso esperado.
- Propuesta de trazas · MLflow para llamadas, duración, consumo disponible y evaluaciones vinculadas a versiones de grafo, prompt, modelo y dataset.
- Las expectativas del dataset estarán reservadas al evaluador. El agente recibirá únicamente contexto autorizado y respuestas de servicios.
- Configuración local · [`llm.yaml`](../services/conversational-agent/llm.yaml) fija el modelo y su razonamiento predeterminados. El [archivo de ejemplo](../services/conversational-agent/.env.example) reserva `OPENROUTER_API_KEY`. La evaluación admite `--model` y `--reasoning` para cambiar la configuración por ejecución.
- El flujo inicial expone FastAPI y Gradio. LangGraph procesa E05 con un adaptador de saldos sintéticos. SQLite confirma el resultado, la selección y los eventos de un turno en la misma transacción. La demo local serializa la escritura de turnos. [Ejecución y resultados](../specs/008-agente-conversacional/tasks.md#segundo-incremento--primer-flujo-del-agente)
- El diseño del tercer incremento usa nodos con contratos de intención, contexto, elegibilidad, decisión y respuesta. La política registra la acción y su evidencia. El evaluador contrasta la decisión, las acciones observadas y el mensaje enviado. [Flujo visual](../specs/008-agente-conversacional/flujo-agentico.md) · [Plan para aprobación](../specs/008-agente-conversacional/plan.md#tercer-incremento--siguiente-mejor-acción)
- El plan concretará orden de turnos, recuperación, idempotencia, persistencia de eventos y comportamiento ante fallos de almacenamiento.

## Ejecución local

- La [evaluación 009](../specs/009-cierre-evaluacion-agente/tasks.md) fija la publicación enmascarada de enero de 2024 y usa los mismos clientes y guiones por modelo. Consulta hechos por MCP y simula respuestas de elegibilidad y efectos de negocio al ejecutar los guiones correspondientes.
- La redacción usa plantillas versionadas con valores resueltos localmente. El LLM elige una redacción autorizada con marcadores y se conserva el resultado de validación por turno. La demo local activa esta etapa con `AGENT_LLM_WORDING=1`.

- El [arranque de la 010](../specs/010-arranque-servicios/plan.md) usa los puntos de entrada existentes y los entornos bloqueados de cada servicio. En el modo conjunto, MCP responde antes de iniciar el agente.
- Compose usa `collections-mcp:8011` dentro de su red y publica solo el puerto 8010 en localhost. Bash escucha en `127.0.0.1` en los puertos 8010 y 8011. En EC2 se accede a Gradio por un túnel SSH.
- La publicación SQLite, el registro de MCP y la base de sesiones se guardan en directorios del operador. OpenRouter se configura en ejecución con el `.env` local del agente.

## Integración MCP

- Herramientas iniciales: `consultar_obligacion`, `consultar_propension`, `listar_alternativas_elegibles` y `simular_alternativa`.
- Empezar por consultas y simulaciones con datos de prueba.
- Evaluar Streamable HTTP para comunicar servicios independientes.
- Contratos: entradas, salidas, vigencia, errores y manejo de indisponibilidad.
- Las consultas de la 007 asumen acceso restringido por red. Definir el control de acceso para futuras operaciones de negocio al diseñar su despliegue.
- Validar reglas antes de presentar o registrar una alternativa.

## Versionamiento

- Modelo: datos referenciados, código, transformaciones, parámetros, entorno, artefacto, umbral y F1.
- Agente: código, instrucciones, identificador/configuración del LLM, herramientas, reglas y casos de evaluación.
- Entrega integrada: versiones compatibles, resultados de validación y referencia para reversión.
- Git: código, documentos, manifiestos y archivos de bloqueo.
- Pendiente el almacenamiento compartido de modelos, datasets y registros.
- Mantener datos sensibles y artefactos grandes fuera del repositorio.

## Registros y monitoreo

- Conversación, estado y eventos de negocio: almacenamiento persistente de la aplicación.
- Llamadas LLM/MCP, errores, tiempos y consumo: backend de trazas con interfaz de consulta.
- Experimentos, F1, modelos, prompts y evaluaciones: plataforma de experimentación y registro.
- Propuesta: una traza por turno, vinculada a la conversación y propagada entre servicios.
- Registrar versiones utilizadas, motivos verificables y resultados.
- Conservar eventos de negocio independientemente del muestreo de trazas.
- Monitorear errores, latencia, consumo, herramientas fallidas, ofertas inválidas y escalamiento.
- Modelo: calidad/frescura de entradas, distribución de scores y F1 cuando maduren las etiquetas.
- Definir ventanas, umbrales, responsables y acciones antes de operar.

## Candidatas de observabilidad

- [OpenTelemetry](https://opentelemetry.io/docs/concepts/signals/): instrumentación.
- [MLflow Tracing](https://mlflow.org/docs/latest/genai/tracing/): trazas del agente. El seguimiento local de experimentos ya usa MLflow.
- [Prompt Registry](https://mlflow.org/docs/latest/genai/prompt-registry/): versiones de prompts.
- Adopción pendiente de verificar integración, persistencia y coste con el stack elegido.

## Seguridad y pendientes

- Usar datos de prueba identificados y minimizar el contenido registrado.
- Definir acceso, anonimización, retención y persistencia tras reinicios.
- Definir respuesta ante fallos del sistema de registro.
- MCP no sustituye autorización ni reglas de negocio.
- Pendientes de definición de negocio, tecnología y contratos.
- Pendientes: esquema de almacenamiento, plataforma de observabilidad y condiciones de despliegue.

## Diagnóstico y contrastes de la 006

- [Diagnóstico](../services/propensity/src/error_analysis) y [comparación](../services/propensity/src/challengers) son comandos independientes. Cargan componentes sin extensión mediante `run_path` para conservar el inventario de módulos Python verificado por v1. Cada manifiesto incorpora las huellas adicionales.
- El diagnóstico comprueba v1, la receta, el archivo de código, fuentes y claves. Reproduce probabilidades de noviembre y métricas y curva de diciembre. Las comprobaciones de integridad incluyen huellas de archivos de enero sin incorporar sus filas al análisis.
- [Desgloses](../services/propensity/src/evaluation/diagnosis) · Deciles de mora de entrenamiento, niveles nuevos y ausencias. La cobertura de otras deudas mide datos válidos. Distancia absoluta al corte en deciles conjuntos solo para descripción. La estandarización usa soporte común por dimensión.
- [Señales](../services/propensity/src/preparation/dynamics) · Cociente pago/cuota con cuota positiva y pago válido. Diferencia de medias entre M−1 a M−3 y M−4 a M−6, suma limitada a una cuota por mes y transiciones entre meses consecutivos. Los huecos interrumpen las transiciones.
- Participación en cuota y pago en M−1 y diferencia frente al cociente del resto. Se resta la obligación propia de ambos totales. Ausencia de otra cuota válida y falta de datos propios son estados distintos.
- Respuesta conocida de la misma clave en M−2 y M−3, cruce con cobertura de la cuota del mes siguiente y aceptación consecutiva en M−2 y M−1. Se excluyen del ajuste columnas sin observaciones en entrenamiento. Las fechas reales de disponibilidad requieren confirmación operativa.
- [Comparación](../services/propensity/src/evaluation/challengers) · Ajustar WoE por cliente para cada escala y etiqueta. Compartir únicamente matrices de la misma población y objetivo. En dos etapas ajustar la segunda rama entre expuestos. Categorías nativas limitadas a niveles de entrenamiento.
- Cada variante fija su corte en noviembre. La brecha utiliza las codificaciones cruzadas de entrenamiento. El tiempo de predicción cubre ambos meses sobre matrices preparadas. El tiempo de ajuste de dos etapas incluye ambas codificaciones. Los demás separan la codificación compartida.

## Consulta local · 007

- El [importador](../services/collections-mcp/src/importar.py) concilia periodo, claves, score y clase de la entrega. Publica el lote y sus resultados en una transacción SQLite. La consulta elige el periodo mayor y, ante una corrección del mismo mes, la publicación más reciente.
- [FastAPI y MCP](../services/collections-mcp/src/app.py) comparten la función de consulta. El cliente se indica al listar. El score recibe un único identificador estable que codifica en Base64 URL la clave compuesta en texto. El código decodifica la referencia y busca por la clave indexada del lote.
- El [registro local](../services/collections-mcp/src/consultas/registro.py) protege los parámetros mediante HMAC y conserva referencias ordenadas a filas inmutables. El operador puede reconstruir la respuesta después de cambiar el lote activo. Los fallos de SQLite se registran en JSONL.
- SQLite genera y conserva una clave interna para el HMAC de auditoría. El formato del historial permite reconstruir los listados anteriores con su respuesta original.
- [Comandos de importación, arranque y consulta del historial](../README.md#consultar-obligaciones-y-scores-en-local).

- Las búsquedas por número actual y original usan índices independientes sobre el lote y la columna buscada. Una coincidencia devuelve el score. El historial de una respuesta ambigua conserva las filas candidatas en el orden entregado.

## Presión financiera · 013

- [Reconstrucción](../services/propensity/src/pressure_base) · El inventario actual incluye el comando de contexto de cobranza añadido después de v1. Se cotejan los módulos originales con el archivo congelado, el entorno con la huella de v1 y las probabilidades con la evidencia. El cargador general queda intacto.
- [Señales](../services/propensity/src/preparation/pressure) · M−1 frente a M−2…M−6. Usar cuotas positivas, pares cliente y obligación actual sin ambigüedad y pagos válidos. La regularidad es la fracción de cuotas cubiertas entre los meses comparables. Basta una observación para la media. La desviación muestral exige dos y el cociente exige denominador positivo.
- Las cuotas consolidadas suman obligaciones observadas con cuota positiva incluso sin pago utilizable. La fracción insuficiente se limita a pagos observados. El cambio de conteo mide cuotas positivas observadas. No se conoce el total de deudas externas.
- Usar el perfil válido más reciente de los seis meses anteriores. Mantener ausente el ingreso inválido o cero. El margen después de restar egresos y cuotas puede descontar deudas dos veces. No usarlo para decidir capacidad de pago.
- [Auditoría](../services/propensity/src/evaluation/pressure_audit) · Intervalos, IV sin suavizar, información mutua, PSI y divergencia Jensen-Shannon de la 002. Correlaciones por pares y VIF sobre casos completos en dos bloques con siete variables de referencia. Ausencias e intervalos con una sola clase se documentan aparte.
- [Contrastes](../services/propensity/src/pressure) y [señales individuales](../services/propensity/src/pressure_single) · Ajustar en agosto–octubre. Seleccionar la familia y las configuraciones por F1 de noviembre. Ponderación alternativa proporcional a 1, 2 y 3 por orden de mes. Ensamble por media simple de las mejores configuraciones de las tres familias de algoritmos. Comparar el corte de noviembre y el corte común de la combinada.
- [Entrega v3](../services/propensity/src/v3) · La familia `aumento` conserva la matriz 006 de 31 variables y añade `crecimiento`, `sobre_mediana`, `salto` y `capacidad`. El comando reconstruye enero, ajusta LightGBM con 47 hojas, 200 árboles y tasa 0,05 desde agosto hasta diciembre, mantiene el corte de noviembre 0,3386749881891881 y genera la entrega local. El modelo queda registrado como versión 3. La fecha efectiva de disponibilidad sigue pendiente de confirmación operativa.
- Mantener las matrices individuales en un directorio temporal privado fuera de Git. MLflow recibe solo agregados, parámetros y huellas. Conservar las [instrucciones y evidencia](../specs/013-optimizacion-final-propension/tasks.md).

## Presentación HTML · 014

- [El generador](../specs/014-presentacion/generar.py) escribe una página autónoma en [docs/presentacion.html](presentacion.html).
- El HTML incorpora CSS, JavaScript, cuatro gráficos y dos capturas de Gradio en base64. [Las capturas](../specs/014-presentacion/capturar.sh) usan las aplicaciones locales de prueba, bases temporales, datos sintéticos e interpretación local. No requiere recursos externos.
- La navegación usa flechas, Espacio, Inicio y Fin. Un clic amplía cada gráfico y Esc lo cierra. El temporizador conserva 900 segundos y el tiempo planificado de cada diapositiva.
- [El verificador](../specs/014-presentacion/verificar.py) comprueba 14 diapositivas, bloques de 300 y 600 segundos, gráficos, frases esenciales y ausencia de URLs externas. También contrasta cifras con las fuentes y recalcula métricas de diciembre.
- [El renderizador](../specs/014-presentacion/render.cjs) abre el archivo en Chromium y verifica navegación, maquetación y desbordamiento.
