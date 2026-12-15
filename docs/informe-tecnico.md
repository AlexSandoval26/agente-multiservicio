# Propensión y cobranza | Del entrenamiento a la conversación

## 1. Qué se desarrolló y cómo se trabajó

Se trabajó por incrementos. Para cada funcionalidad se acordó el objetivo, se revisó el diseño y se definió cómo comprobar el resultado antes de implementarla.

- **Modelo de propensión.** Se estimó la probabilidad de aceptación de una opción de pago para el mes siguiente. Se calculó una puntuación por deuda para priorizar la revisión cuando un cliente tiene varias.
- **Agente conversacional.** Se consultan las propuestas anteriores y se verifica la elegibilidad, es decir, si se cumplen las condiciones para ofrecer una opción de pago. Para consultar los datos se usa el protocolo MCP (Model Context Protocol).
- **Decisión final.** Si el cliente desea recibir una propuesta y autoriza el traslado, se remite el caso a un gestor. Le corresponde revisar si procede una oferta y definir sus condiciones.

```mermaid
flowchart TD
    A["Historial de pagos y gestión"] --> B["Modelo de propensión"]
    B -->|Puntuación por deuda| C["Servicio de consultas"]
    D["Historial de propuestas y elegibilidad"] --> C
    C -->|Herramientas MCP| E["Agente de cobranza"]
    F["Solicitud del cliente"] --> E
    E --> G["Revisar antecedentes y elegibilidad"]
    G -->|El cliente solicita una propuesta y autoriza el traslado| H["Gestor · revisión final del caso"]
    G -->|Restricción confirmada| I["Explicar la restricción"]
    style B fill:#ffda55,color:#171717
    style E fill:#ffda55,color:#171717
```

- **Inicio de la atención.** En el flujo reactivo se responde a una solicitud del cliente. En el proactivo se usa la puntuación para priorizar la revisión.
- **Alcance de la demostración local.** Se utiliza OpenRouter para interpretar los mensajes. Solo en el flujo proactivo se simula el traslado y se genera un comprobante. Quedan pendientes el traslado reactivo y la revisión real por un gestor.

## 2. Cómo se desarrolló el proyecto con agentes

Se aplicó el **desarrollo guiado por especificaciones** (SDD, por sus siglas en inglés).

- Se definió el alcance, se revisaron las reglas de negocio y se aprobaron los planes mediante revisión humana.
- Con apoyo del agente de desarrollo se redactaron los requisitos, se implementaron las tareas y se ejecutaron las pruebas.
- En cada revisión se comparó lo observado con lo esperado para decidir el siguiente incremento.

```mermaid
flowchart LR
    A["Necesidad y<br/>casos de prueba"] --> B["Revisar la<br/>especificación"]
    B --> C["Diseñar y<br/>aprobar el plan"]
    C --> D["Implementar<br/>y probar"]
    D --> E["Revisar resultados<br/>y decidir qué sigue"]
    E -->|Nuevo incremento| A
    style C fill:#ffda55,color:#171717
```

### Un ejemplo del modelo · medir el aporte de una variable

- **Hipótesis.** El comportamiento en otras deudas del cliente podía aportar información sobre su respuesta a una oferta.
- **Prueba.** Se añadió la proporción de cuotas cubiertas en otras deudas y se mantuvieron los mismos casos de evaluación.
- **Decisión.** Mejoró la predicción de noviembre, pero aumentó la distancia frente al entrenamiento. Se conservó la variable para comprobar su aporte con más datos. [Experimento de pagos](../specs/004-ingenieria-variables/tasks.md)

### Un ejemplo del agente · verificar una opción antes de comunicarla

- Se probaron las reglas con escenarios sintéticos para controlar qué alternativas estaban disponibles.
- Al incorporar datos históricos, se vinculó cada respuesta con su consulta MCP para poder comprobar la vigencia.

| Etapa | Aplicación al proyecto |
| --- | --- |
| Especificar | Identificar al cliente mediante un código enmascarado, recuperar el periodo correcto y conservar evidencia de cada consulta. [Requisitos](../specs/008-agente-conversacional/spec.md) |
| Planear y revisar | Se asignó la consulta de hechos al servicio MCP y la gestión de la conversación al agente. Se reservaron los escenarios sintéticos para probar opciones vigentes. [Diseño](../specs/008-agente-conversacional/plan.md) |
| Implementar | Se preparó el contexto histórico, se publicaron los datos y se conectó la política de selección con las herramientas de consulta. [Adaptador MCP](../services/conversational-agent/src/adapters/mcp_accounts.py) |
| Verificar | Se verificaron la apertura sin oferta confirmada, el cierre tras un rechazo y la respuesta ante un cliente ausente. [Evidencia](../specs/008-agente-conversacional/tasks.md) |

- El clasificador inicial dejó abierta una sesión porque interpretó «Si transladame» como una solicitud fuera de alcance.
- Se incorporó un **modelo de lenguaje (LLM)** para reconocer expresiones del cliente. La aplicación conservó el control de la autorización y el registro del traslado.
- Se repitió la prueba con la frase original, negativas y mensajes ambiguos. La bitácora documenta las decisiones y resultados disponibles. [Registro de la integración](process.md#008--interpretación-con-openrouter-en-gradio)

## 3. Diseño general de la solución

### Vista funcional

Se separó el cálculo mensual de la atención en línea para consultar las puntuaciones incluso cuando el entrenamiento está detenido.

```mermaid
flowchart TD
    P["propensity<br/>Calcula la puntuación por deuda"]
    P -->|Publica el lote mensual| L["Archivo CSV y contexto histórico"]
    L -->|Importación| C["collections-mcp<br/>Consulta datos y restricciones"]
    A["conversational-agent<br/>Interpreta la solicitud y prepara la respuesta"]
    A -->|Consulta por MCP| C
    C -->|Puntuación, antecedentes y elegibilidad| A
    style A fill:#ffda55,color:#171717
```

Se conserva el periodo de cada dato para evitar que una puntuación reciente se interprete como autorización. Por ejemplo, una predicción de enero puede coexistir con antecedentes de diciembre y una elegibilidad pendiente de confirmar.

## 4. Cómo se entrenó y se publicó el modelo de propensión

### Qué se buscó predecir

- **Objetivo.** Estimar la respuesta del mes siguiente para priorizar clientes en mora de gestión directa o de aliados.
- **Unidad.** Una fila por cliente, número original, número actual y mes permite distinguir deudas incluso cuando se repite un número. [Población](product.md)

### Cómo se eligió la variable respuesta

- **Campo elegido.** Se usó `var_rpta_alt`, la respuesta binaria suministrada para medir la aceptación de una opción de pago. El diccionario define 1 como aceptación y 0 como ausencia de aceptación.
- **Análisis.** Se cruzó la respuesta con el tipo de evento (`tipo_var_rpta_alt`) y la aplicación de la alternativa (`marca_alt_apli`). Se revisó su distribución por mes, producto y rango de mora. [Análisis de la respuesta](../services/propensity/src/exploration/response.py)
- **Hallazgo.** Se encontraron 19.518 positivos con interés sin aceptación y 278.200 negativos en los que se desconocía si hubo oferta.
- **Decisión.** Se conservó la etiqueta original para comparar modelos sobre las 568.251 filas. Limitarse a aceptaciones y rechazos explícitos habría reducido la población a 270.533 filas y elevado la proporción de positivos del 48,00 % al 93,61 %. [Comparación de escenarios](recomendaciones.md#1-qué-población-conservar)

### Vista analítica

- **MLflow** permite registrar cada entrenamiento y comparar sus parámetros y resultados.
- **F1** combina la precisión (qué proporción de las predicciones positivas fue correcta) y la sensibilidad (qué proporción de los positivos reales se detectó). Se eligió para equilibrar ambos objetivos.

```mermaid
flowchart TD
    F["Historial de pagos, cuotas, mora y gestión"] --> V["Construir variables anteriores al mes objetivo"]
    V --> A["Agosto a octubre de 2023 · entrenar"]
    A --> N["Noviembre · comparar y elegir el corte"]
    N --> D["Diciembre · evaluar el modelo congelado"]
    N --> M[("MLflow<br/>Experimentos y métricas")]
    D --> M
    D --> E["Enero de 2024 · publicar puntuaciones"]
    style D fill:#ffda55,color:#171717
```

- Se reservaron meses posteriores para comprobar la generalización a otro periodo.
- Se excluyeron pagos posteriores al corte y cruces ambiguos para evitar información futura o atribuida a otra deuda.
- Se conservaron los historiales incompletos. Falta confirmar la disponibilidad operativa de gestión y mora al cierre. [Preparación](../specs/002-preparacion-datos/tasks.md)

### Qué muestra se utilizó para el entrenamiento

| Etapa | Periodo | Clientes | Filas | Positivos |
| --- | --- | ---: | ---: | ---: |
| Exploración y ajuste | Agosto–octubre de 2023 | 38.467 | 70.696 | 34.048 |
| Entrenamiento completo de los finalistas | Agosto–octubre de 2023 | 192.336 | 350.639 | 168.456 |
| Validación y elección del umbral | Noviembre de 2023 | 82.348 | 117.146 | 57.271 |

- Para reducir el coste de exploración, se seleccionó al azar el **20 % de los clientes** con semilla 42 y se conservaron todas sus filas.
- La proporción de positivos fue similar en la muestra (48,16 %) y en entrenamiento completo (48,04 %).
- Se compararon los candidatos con todos los registros de noviembre y se reentrenaron cinco finalistas con las 350.639 filas para comprobar su estabilidad. [Muestreo](../services/propensity/population.toml)

### Las 14 variables del modelo publicado

Se tomó como referencia el mes de la predicción. Por ejemplo, para enero el mes anterior fue diciembre y la ventana de seis meses abarcó julio a diciembre.

| Variable en la receta | Cómo se calculó o qué representa | Por qué se incluyó |
| --- | --- | --- |
| `meses_pago_observado_6m` | Meses con pago observable en seis meses. | Distinguir historia incompleta de ausencia de pagos positivos. |
| `pago_medio_6m` | Promedio de pagos observados. | Estimar la actividad habitual de pago. |
| `frecuencia_pago_positivo_6m` | Meses con pago positivo sobre meses observados. | Medir regularidad. |
| `cuota_media_6m` | Promedio de cuotas disponibles. | Caracterizar la carga habitual. |
| `meses_desde_pago_positivo_6m` | Meses transcurridos desde el pago positivo más reciente dentro de la ventana. | Identificar interrupciones de pago. |
| `cuota_1m` | Cuota del mes anterior. | Medir la carga reciente. |
| `pago_1m` | Pago del mes anterior. | Incorporar el comportamiento más reciente. |
| `pago_relativo_1m` | Pago dividido por la cuota anterior cuando es positiva. | Comparar pagos entre deudas de distinta cuantía. |
| `cambio_cuota_1m` | Cuota anterior menos la del mes precedente. | Detectar aumentos o reducciones recientes. |
| `cobertura_otras_obligaciones_6m` | Proporción de cuotas válidas cubiertas en otras deudas del cliente durante seis meses. | Incorporar comportamiento fuera de la deuda evaluada. |
| `development_dias_mora_fin` | Días de mora al cierre previo. | Distinguir etapas de mora. |
| `history_producto` | Producto del mes anterior. | Recoger diferencias entre tipos de crédito. |
| `development_descripcion_ranking_mejor_ult` | Primera mejor gestión del mes anterior. | Incorporar la respuesta previa a la gestión. |
| `history_segmento` | Segmento histórico de la obligación. | Captar diferencias dentro de un mismo producto. |

- Se excluyó la deuda evaluada del cálculo de cobertura para aislar el comportamiento de las demás. [Cálculo](../services/propensity/src/preparation/payment_behavior.py)
- Para producto, gestión y segmento se usó el peso de la evidencia (WoE). Se asignó un valor a cada categoría según su frecuencia relativa entre casos positivos y negativos. Se aplicó un suavizado de 0,5 y se usó un valor neutro para datos ausentes.
- Se dividió a los clientes en cinco grupos. Para evitar que sus respuestas influyeran en su propia codificación, se usaron los datos de los otros cuatro grupos. [Transformaciones](../services/propensity/src/transformations/features.py)

### Cuántos experimentos se realizaron

En MLflow se registraron **20 grupos de experimentos y 187 ejecuciones completadas**, incluidas las repeticiones de controles.

| Grupo de trabajo | Ejecuciones completadas | Pregunta |
| --- | ---: | --- |
| Comparación inicial | 8 | ¿Qué algoritmos conviene explorar? |
| Selección e ingeniería de variables | 125 | ¿Qué información adicional mejora la predicción? |
| Comparación de algoritmos finalistas | 9 | ¿Se mantiene la ventaja con otros conjuntos de variables? |
| Ajuste de hiperparámetros | 12 | ¿Cómo cambia el resultado al variar los árboles? |
| Confirmación con todos los datos | 5 | ¿Qué configuración se debe congelar? |
| Evaluación final y reajustes | 3 | ¿Cómo generaliza y qué cambia al incorporar diciembre? |
| Diagnóstico y comparaciones posteriores | 25 | ¿Dónde falla y qué señales merecen otra validación? |

- **159 ejecuciones** cubrieron desarrollo y selección. Otras 28 correspondieron a evaluación, reajustes y análisis posteriores.
- Se excluyeron 30 registros duplicados por migración y cinco intentos fallidos. [Inventario](../specs/012-informe-tecnico/verificar.py)

### Qué se observó al comparar algoritmos

- Como referencia para comparar F1, se clasificaron todas las filas como positivas.
- Se comparó el corte fijo de 0,5 con el que maximizaba F1 para cada modelo. En caso de empate se eligió el umbral más alto. [Métricas](../services/propensity/src/evaluation/metrics.py)

![F1 de las ocho configuraciones con umbral fijo y elegido en noviembre](figuras/algoritmos.png)

- Con el corte fijo, ningún candidato superó la referencia.
- Con umbrales optimizados, LightGBM (0,66998) y CatBoost (0,66971) quedaron muy cerca.
- Se reservó diciembre porque elegir umbrales y modelos sobre noviembre podía sobreestimar su rendimiento. [Comparación inicial](../specs/003-componentes-experimentacion/tasks.md)

### Cómo evolucionó la selección de variables

![Aporte observado de cada grupo de variables frente al control de su ronda](figuras/variables.png)

- **Pagos y cuotas.** Nueve señales alcanzaron 0,670444. Añadir datos de perfil financiero no mejoró F1.
- **Otras deudas.** Su cobertura elevó F1 a 0,673505.
- **Producto, gestión y mora.** Se obtuvo un F1 de 0,689420. Retirar cualquiera de las tres variables redujo F1.
- **Segmento.** Se alcanzó un F1 de 0,691743. En cada comparación se usó la misma muestra y un umbral propio por configuración. [Contrastes](../specs/004-ingenieria-variables/tasks.md)

### Qué variables se descartaron y por qué

- **Información posterior al corte.** Se excluyeron el tipo de respuesta y la aplicación de la alternativa del mes objetivo porque revelarían información de la gestión que se buscaba predecir.
- **Perfil financiero.** Se descartaron la antigüedad y la relación entre egresos e ingresos porque ninguna configuración de perfil mejoró el F1 de referencia.
- **Comportamiento de pago.** Se descartaron la frecuencia de pagos parciales, la racha de meses sin cubrir la cuota y la dispersión del pago relativo. En los tres casos, el intervalo del 95 % del cambio en F1 incluía cero. [Comparaciones de noviembre](../specs/004-ingenieria-variables/tasks.md)

### Cómo se ajustaron los hiperparámetros

LightGBM agrega árboles que corrigen errores anteriores. Los hiperparámetros regulan su complejidad y cuánto aporta cada árbol. Se distribuyó el presupuesto de **26 ejecuciones** en tres etapas.

| Etapa | Cómo se ejecutó | Por qué |
| --- | --- | --- |
| 9 referencias | LightGBM, CatBoost y XGBoost sobre tres conjuntos de variables. | Comparar 13 variables con dos variantes que añadían la primera alternativa previa o el segmento. |
| 12 ajustes | Seis combinaciones para cada una de las dos variantes de LightGBM seleccionadas. | Explorar la líder por F1 y una alternativa competitiva con menor brecha. |
| 5 confirmaciones | Reentrenar las tres referencias LightGBM y dos variantes ajustadas con todos los clientes. | Comprobar si la ventaja se mantenía al ampliar la muestra. |

| Parámetro | Valores ensayados por conjunto | Por qué variarlo |
| --- | --- | --- |
| Máximo de hojas por árbol | 15 y 31 | Controla cuántas subdivisiones puede aprender cada árbol. |
| Árboles y tasa de aprendizaje | 100 con 0,05 · 200 con 0,05 · 300 con 0,03 | Permite comparar más iteraciones con una contribución menor de cada árbol en la configuración más larga. |

- Se combinaron dos límites de hojas con tres pares de cantidad de árboles y tasa de aprendizaje. Se usó la semilla 42. [Parámetros](../services/propensity/optimization.toml) · [Búsqueda](../services/propensity/src/contracts/optimization.py)

**F1 de noviembre en los 12 ensayos de ajuste** con las 70.696 filas de entrenamiento.

| Variable adicional | Hojas | 100 árboles · 0,05 | 200 árboles · 0,05 | 300 árboles · 0,03 |
| --- | ---: | ---: | ---: | ---: |
| Primera alternativa | 15 | 0,689799 | 0,691121 | 0,691199 |
| Primera alternativa | 31 | 0,691152 | 0,691305 | 0,691204 |
| Segmento | 15 | 0,689734 | 0,691216 | 0,691123 |
| Segmento | 31 | 0,690554 | 0,691732 | 0,691750 |

- El mejor ajuste con segmento ganó apenas 0,000008 de F1 frente a su referencia en la muestra. El beneficio principal fue reducir la brecha de entrenamiento en 0,005788.
- La variante con primera alternativa y 15 hojas pasó por su brecha de apenas 0,000460 en valor absoluto. Su intervalo de diferencia frente a la líder incluía cero.
- Avanzaron la variante con segmento (31 hojas, 300 árboles, tasa 0,03) y la de primera alternativa (15 hojas, 100 árboles, tasa 0,05).
- Antes de la selección se comprobó la coherencia de las predicciones por aceptación previa, frecuencia de pagos y mora. [Regla de selección](../services/propensity/src/evaluation/optimization.py)

### Por qué se eligió la versión ajustada

Con todos los datos, las dos candidatas de la familia con segmento compartían las 14 variables. La brecha absoluta mide la distancia entre F1 de entrenamiento y de noviembre.

| LightGBM con segmento | F1 entrenamiento | F1 noviembre | Brecha absoluta | Predicción de noviembre |
| --- | ---: | ---: | ---: | ---: |
| Base · 100 árboles | 0,694906 | 0,693590 | 0,001316 | 0,49 s |
| Ajustada · 300 árboles | 0,694049 | 0,693456 | 0,000592 | 1,92 s |

- La base fue más rápida y aventajó a la ajustada en 0,000134. El intervalo del 95 % de la diferencia iba de −0,000675 a +0,000881 e incluía cero.
- Se eligió la versión ajustada por su menor brecha. Se fijaron las transformaciones, los parámetros y el umbral para medir el rendimiento en otro mes. [Confirmación de las cinco candidatas](../specs/005-optimizacion-seleccion-modelo/tasks.md)

![Comparación de noviembre y evaluación independiente en diciembre](figuras/propension.png)

### Qué resultado se obtuvo en diciembre

Se evaluó una sola vez la versión congelada sobre 100.466 filas, con el corte elegido en noviembre.

| Métrica | Resultado | Interpretación |
| --- | ---: | --- |
| Precisión | 55,59 % | De 72.233 predicciones positivas, 40.151 coincidieron con la etiqueta y 32.082 fueron falsos positivos. |
| Sensibilidad | 85,35 % | Se detectaron 40.151 de los 47.041 positivos. Quedaron 6.890 sin detectar. |
| F1 | 0,673257 | Combina precisión y sensibilidad. Con el corte de 0,5 habría sido 0,621591. |

- La meta de F1 de 0,715 corresponde a enero y sigue pendiente de calificación externa.
- En un análisis posterior con 31 variables se obtuvo un F1 de 0,675597 en diciembre. Como ya se conocían los resultados de ese mes, se requiere otra validación. [Análisis retrospectivo](../specs/006-mejora-predictiva/tasks.md)

### Cómo se desplegó el modelo para la demostración

- **Registro.** Se guardaron en MLflow parámetros, transformaciones, métricas y umbral para rastrear la ejecución elegida. [Experimentos](experimentacion.md)
- **Inferencia por lote.** La versión 1 generó 112.549 puntuaciones para enero de 2024. El CSV conserva identificador, clase y puntuación.
- **Publicación.** El importador validó periodo y claves. Una transacción SQLite evitó exponer cargas parciales. [Publicación local](../specs/007-consulta-obligaciones-propension/tasks.md)
- **Consulta.** MCP sirve los resultados con el entrenamiento detenido. Actualizarlos requiere importar otro lote.
- **Versión.** Se publicó la versión v1 por su evaluación independiente. La v2 incorporó diciembre al entrenamiento.
- **Uso.** El corte 0,346636 determina la clase publicada. El filtro 0,70 decide qué deudas revisar en la demo.

## 5. Arquitectura tecnológica

### Vista conversacional

Gradio presenta el chat. FastAPI recibe las solicitudes y LangGraph coordina las etapas de cada turno. El agente utiliza dos integraciones distintas para interpretar el mensaje y consultar los hechos.

```mermaid
flowchart TD
    G["Chat Gradio o cliente de la API"] <-->|HTTP| A["conversational-agent<br/>FastAPI y LangGraph"]
    A <-->|MCP sobre HTTP| C["collections-mcp<br/>Herramientas de consulta"]
    A <-->|Interpretación y redacción| L["LiteLLM · cliente local"]
    L <-->|Solicitud al proveedor| O["Externo · OpenRouter"]
    style A fill:#ffda55,color:#171717
    style O fill:#e2edfa,color:#171717
```

- Para interpretar un turno se envían al proveedor la modalidad, las posiciones disponibles, la selección, los estados recientes y el mensaje con los datos detectados ocultos. [Interpretación](../services/conversational-agent/src/models/intent.py)
- Para redactar, el modelo elige una variante con marcadores. La aplicación sustituye los valores localmente.

### Seguridad y aislamiento de los servicios

- **Intranet local o en la nube.** Se separaron los microservicios y sus bases de datos para que el agente conversacional sea el único punto de entrada previsto para el público. El cálculo de propensión, las consultas MCP y los datos de cobranza permanecen en la red privada.
- **Control de la conversación.** Se valida la acción propuesta por el modelo de lenguaje con las reglas de negocio y el estado de la sesión. Para transferir el caso al gestor se requiere autorización expresa del cliente. [Flujo de validación](../services/conversational-agent/src/conversation/flow.py)
- **Trazabilidad.** Se registran los turnos, las referencias de consulta y los comprobantes para reconstruir qué información respaldó cada acción. [Registro de sesiones](../services/conversational-agent/src/conversation/store.py)
- **Alcance verificado.** En la demo con Docker Compose solo se publica el puerto del agente en `localhost`. Antes de habilitar el acceso público queda pendiente verificar la identidad del usuario y autorizar el acceso por cliente y operación. [Configuración de red](../compose.yaml) · [Controles pendientes](tech.md#seguridad-y-pendientes)

### Vista de datos

```mermaid
flowchart TD
    P["propensity · proceso por lote"] -->|CSV y contexto| I["Importador de collections-mcp"]
    I -->|Publica una versión| B[("SQLite de cobranza")]
    B -->|Lee hechos y puntuaciones| C["Servicio de consultas"]
    C -->|Guarda historial| B
    C <-->|Solicitud y referencia MCP| A["Agente conversacional"]
    A <-->|Lee y guarda la sesión| S[("SQLite del agente")]
    style B fill:#fff2b7,color:#171717
    style S fill:#fff2b7,color:#171717
```

- El agente conserva referencias de consulta para relacionar los registros de ambas bases.
- La publicación por lote se confirma en una transacción.
- Cada conversación se puede investigar a partir de la versión que se consultó.

### Qué guarda cada componente

| Almacén | Escritura y lectura | Pregunta que permite resolver |
| --- | --- | --- |
| MLflow local | Propensión registra receta, parámetros, métricas y artefactos por ejecución. El analista compara versiones. | ¿Cómo se eligió el modelo del lote? |
| SQLite de cobranza | El importador carga `lotes`, `scores`, `contextos` y `contexto_filas`. El servicio consulta esos datos y registra operaciones en `consultas` y respuestas de contexto en `respuestas_contexto`. | ¿Qué hechos y qué versión recibió el agente? |
| SQLite del agente | La aplicación guarda sesiones, revisiones y aperturas en `sessions`, `reviews` y `openings`. Persiste turnos, eventos y traslados en `turns`, `events` y `handoffs`. | ¿Qué se pidió, qué decidió el agente y qué efecto quedó confirmado? |

- La clave combina cliente, número original y número actual porque un número puede repetirse. La referencia exacta resuelve la ambigüedad. [Consultas](../specs/007-consulta-obligaciones-propension/tasks.md)
- De las 112.549 filas de enero, 29.040 tenían saldo de capital. Para comunicar un importe, el agente necesita el saldo y su fecha de corte. [Contexto](../services/propensity/src/preparar_contexto_cobranza.py)

### Arranque de la demostración

- Docker Compose inicia el servicio de consultas y espera a que esté disponible antes de arrancar el agente.
- Gradio y la API escuchan en `127.0.0.1:8010`. El agente consulta `http://collections-mcp:8011/mcp` por la red interna. [Compose](../compose.yaml)
- Cada servicio monta su directorio para conservar el estado al reiniciar. También se puede iniciar la demo con Bash en Linux. [Arranque y recuperación](../specs/010-arranque-servicios/tasks.md)

## 6. Cómo se revisan las opciones de pago y se transfiere el caso

### Alcance de la revisión

- **Antecedentes.** Se consulta qué alternativas se registraron para la deuda y en qué fecha. Solo se describe una opción como propuesta anterior si consta que se le presentó al cliente. [Preparación del historial](../services/propensity/src/preparar_contexto_cobranza.py)
- **Elegibilidad.** Se revisan las condiciones y restricciones actuales. Una propuesta anterior puede haber perdido vigencia. [Grafo del turno](../services/conversational-agent/src/conversation/flow.py)
- **Consentimiento.** Se pregunta si el cliente desea recibir una propuesta y autoriza el traslado. Ese consentimiento permite continuar la gestión. La aceptación de condiciones de pago es una decisión posterior.
- **Revisión final.** Con la autorización del cliente, se transfiere el caso al gestor. Le corresponde confirmar si procede una oferta y definir la opción y sus condiciones.

En la publicación histórica de enero, la exposición a las alternativas registradas figura como desconocida. En esos casos se puede solicitar una revisión sin afirmar que ya se presentó una oferta. [Política de apertura](../services/conversational-agent/src/conversation/proactive.py)

```mermaid
flowchart TD
    A["Interpretar la solicitud"] --> B{"¿Deuda identificada?"}
    B -->|Falta precisión| C["Pedir aclaración"]
    B -->|Sí| H["Revisar propuestas anteriores"]
    H --> D{"¿Qué indica la elegibilidad?"}
    D -->|Restricción| E["Explicar la causa"]
    D -->|Sin verificar| F["Informar que falta confirmar la vigencia"]
    D -->|Posible| G{"¿Desea recibir una propuesta<br/>y autoriza el traslado?"}
    F --> G
    G -->|Sí| I["Transferir al gestor para revisión final"]
    G -->|No| J["Cerrar sin traslado"]
    style D fill:#ffda55,color:#171717
```

### Flujo reactivo · solicitud de alternativas

- El cliente puede iniciar una consulta aunque su puntuación sea baja.
- Si tiene varias deudas y falta la selección, se le pide identificar cuál quiere revisar.
- La secuencia describe el proceso de negocio previsto para una solicitud iniciada por el cliente.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant A as Agente
    participant M as Consultas MCP
    participant G as Gestor
    C->>A: «¿Qué opciones tengo?»
    A->>M: Consultar obligaciones y antecedentes
    M-->>A: Deudas y alternativas registradas
    opt Hace falta identificar una deuda
        A-->>C: Solicitar la selección de la deuda
        C->>A: Elegir una
    end
    A->>M: Verificar elegibilidad
    alt Restricción confirmada
        M-->>A: Motivo registrado
        A-->>C: Explicar la restricción
    else Es posible continuar o falta confirmar la vigencia
        M-->>A: Estado de elegibilidad
        A-->>C: Explicar qué se pudo verificar
        A-->>C: Solicitar autorización para la revisión
        alt Desea una propuesta y autoriza el traslado
            C->>A: Confirmar autorización
            A->>G: Transferir el caso y sus antecedentes
            G->>G: Revisar el caso y definir si procede una propuesta
        else Rechaza el traslado
            A-->>C: Cerrar sin transferir
        end
    end
```

El diagrama describe el proceso previsto. Queda pendiente implementar y verificar el traslado reactivo con los antecedentes y la autorización del cliente.

### Flujo proactivo · apertura de una revisión

- La modalidad proactiva comienza al iniciar la sesión de prueba en Gradio.
- El agente decide si corresponde abrir un **sondeo**, la invitación inicial a revisar alternativas de pago.
- En esta prueba, el corte configurable de 0,70 filtró las deudas que pasarían a revisión.
- Para adoptar ese corte en operación falta evaluar su efecto sobre el contacto con clientes.

```mermaid
sequenceDiagram
    participant G as Demo en Gradio
    participant A as Agente
    participant M as Consultas MCP
    participant C as Cliente
    G->>A: Iniciar revisión de opciones de pago
    A->>M: Consultar contexto, antecedentes y puntuaciones
    M-->>A: Deudas y alternativas registradas
    loop Cada candidata que supera el filtro
        A->>M: Consultar elegibilidad
        M-->>A: Estado y evidencia
    end
    A->>A: Priorizar una deuda y revisar propuestas anteriores
    alt Existe opción vigente confirmada
        A-->>C: Comunicar disponibilidad y pedir autorización
    else Vigencia sin verificar
        A-->>C: Pedir autorización para una revisión con un gestor
    else Sin candidata o empate en el máximo
        A-->>G: Omitir el sondeo
    end
    opt Hay sondeo abierto
        alt El cliente autoriza
            C->>A: Solicitar propuesta y autorizar traslado
            A->>A: Registrar traslado simulado
            A-->>C: Confirmar solo con comprobante
        else El cliente rechaza
            C->>A: Rechazar
            A-->>C: Registrar rechazo y cerrar
        end
    end
```

En una sesión histórica de enero de 2024, 15 de las 18 deudas quedaron bajo el corte. Las tres candidatas restantes tuvieron la misma respuesta de elegibilidad.

| Candidata | Puntuación | Elegibilidad | Decisión |
| --- | ---: | --- | --- |
| A | 0,78280 | Sin verificar | Abrir una revisión por tener la puntuación más alta. |
| B | 0,77963 | Sin verificar | Descartar por menor puntuación. |
| C | 0,77963 | Sin verificar | Descartar por menor puntuación. |

- El valor 0,78280 estableció una prioridad.
- Interpretarlo como un 78,28 % de probabilidad de aceptar la oferta excedería la evidencia.
- Se pidió autorización para transferir el caso a un gestor.
- Tras la autorización se registró el traslado simulado y se cerró la sesión. El comprobante acredita la recepción de la solicitud. La propuesta de pago queda pendiente de revisión humana.
- Si falla la entrega, la aplicación permite reintentarla. [Reconstrucción del caso](../specs/012-informe-tecnico/verificar.py)

**¿Tiene prioridad una oferta confirmada?** La política elige la mayor puntuación entre las deudas que admiten sondeo. Dos controles sintéticos muestran cómo influye el estado de la deuda con mayor puntuación.

| Deuda con 0,92 | Deuda con 0,81 | Resultado observado |
| --- | --- | --- |
| Restricción confirmada | Opción vigente | Se excluyó la de 0,92 y se eligió la de 0,81. |
| Vigencia sin verificar | Opción vigente | Se eligió la de 0,92 para pedir una revisión, sin presentar una oferta. |

- Una consulta indisponible excluye a la candidata.
- Si dos candidatas empatan en el máximo, se omite la apertura.
- Antes de operar conviene acordar con negocio si una oferta confirmada debe tener preferencia sobre una revisión pendiente. [Política proactiva](../services/conversational-agent/src/conversation/proactive.py) · [Controles reproducibles](../specs/012-informe-tecnico/verificar.py)

### Cómo se controla el mensaje final

- Con la redacción asistida activa, la aplicación parte de una plantilla asociada al estado autorizado.
- Reemplaza valores por marcadores y ofrece al modelo variantes permitidas.
- Después valida la elección y resuelve los valores localmente.
- Ante una variante inválida conserva la redacción de respaldo y registra el motivo. [Redacción controlada](../services/conversational-agent/src/conversation/wording.py)

## 7. Evaluación y monitoreo

### Vista de observabilidad

- Para responder «¿por qué se pidió un traslado?» conviene empezar por el comprobante.
- La apertura contiene el motivo de selección y las referencias MCP.
- La respuesta del turno permite comprobar si la solicitud terminó en recepción, rechazo o indisponibilidad.

```mermaid
flowchart TD
    H["Comprobante<br/>handoffs"] -->|Sesión| T["Resultado<br/>turns"]
    T -->|Sesión y solicitud| E["Etapas<br/>events"]
    T -->|Sesión| O["Selección<br/>openings"]
    O -->|Referencia de consulta| C["Historial MCP<br/>consultas"]
    C -->|Lote| L["Versión y puntuación"]
    style T fill:#ffda55,color:#171717
```

El [verificador del informe](../specs/012-informe-tecnico/verificar.py) abre las bases en modo de lectura. En la sesión del ejemplo comprobó tres vínculos.

1. El comprobante del turno coincide con el registro de traslado y con la evidencia de la acción `solicitar_transferencia`. La sesión quedó cerrada.
2. Las referencias de contexto y elegibilidad apuntan a operaciones exitosas en MCP. La segunda devolvió elegibilidad sin verificar. El éxito técnico de la consulta indica que se obtuvo una respuesta válida.
3. La clave compuesta de la obligación seleccionada recupera la misma puntuación en la publicación SQLite y en el CSV de v1. La ejecución de origen de la entrega coincide con la de la variante ajustada.

- **Sesión.** Los eventos permiten reconstruir las etapas de recepción, orientación, preparación, validación, ejecución y espera.
- **Consultas.** El historial MCP permite filtrar por operación y estado. Un archivo JSONL registra fallos de SQLite. [Historial](../services/collections-mcp/src/consultas/registro.py)
- **Modelo.** Las referencias de publicación permiten localizar la ejecución y sus métricas en MLflow. [Seguimiento](experimentacion.md)
- **Pendiente.** Para detectar incidentes en operación hacen falta trazas entre servicios, alertas y responsables. También se debe vigilar la antigüedad del lote, la distribución de puntuaciones y el F1 cuando lleguen las etiquetas.

### Trazabilidad de turnos repetidos

- Si se repiten el identificador de turno y el mensaje, se recupera la respuesta guardada. Si cambia el mensaje con el mismo identificador, se rechaza la solicitud para evitar un conflicto.
- Al repetir el traslado por API se recuperó el comprobante local y se conservó el cierre de la sesión. La prueba cubre el traslado simulado. [Prueba de integración](../specs/009-cierre-evaluacion-agente/tasks.md)

### Qué se evaluó

- El catálogo de conversaciones, en su segunda versión, reúne **18 variantes de siete familias**.
- Hay 15 con criterios definidos.
- Las tres pendientes dependen de reglas de negocio sobre señales de pago, alternativas tras rechazo y recurrencia.
- Las pruebas combinan dos perfiles históricos enmascarados con diálogos y efectos simulados. [Catálogo de conversaciones](../services/conversational-agent/cases/v2.json)

| Dimensión | Evidencia que se revisa | Límite de interpretación |
| --- | --- | --- |
| Interpretación | Intención, recorrido y consultas observadas frente al guion. | Una respuesta ambigua puede requerir revisar el propio guion. |
| Reglas de negocio | Acción, autorización, estado final y comprobante. | Los efectos están simulados. |
| Respuesta al cliente | Hechos, términos requeridos, ofertas prohibidas y origen del texto. | La claridad y el tono requieren una evaluación adicional de los supervisores. |
| Disponibilidad | Fallos del proveedor y reintentos por escenario. | Un fallo de ejecución impide evaluar la conducta esperada. |

### Qué se comprobó en las pruebas reactivas

- En el control local se simuló la elegibilidad sobre perfiles históricos enmascarados.
- **Criterio original de E02.** Se contabilizó como éxito proponer la cuota más baja. En el proceso previsto se debe comunicar esa preferencia al gestor y dejar la propuesta a su cargo. [Reglas de la prueba](../services/conversational-agent/src/conversation/policy.py)

| Solicitud | Evidencia del escenario | Resultado comprobado |
| --- | --- | --- |
| «Quiero la cuota más baja» | Alternativas vigentes comparables en pesos. | Se propuso la opción de prueba DEMO-B, con cuota de 120.000 COP. |
| «¿Qué opciones tengo?» | El servicio confirmó que no había opciones autorizadas. | El agente comunicó la restricción. |
| «¿Puedo negociar?» | Se había aplicado una opción recientemente. | El agente explicó la causa de la restricción. |
| «¿Qué opciones tengo?» | Faltaba confirmación de vigencia. | El agente informó que no pudo verificar una opción. |

Se utilizaron los [guiones de prueba E02 y E03](../services/conversational-agent/src/evaluation/historical.py).

### Resultados del catálogo completo

- Se conservaron los criterios originales, incluido el de E02. Los éxitos registrados no acreditan el traslado reactivo al gestor.
- El [evaluador](../services/conversational-agent/src/evaluation/historical_run.py) exige que se cumplan los criterios obligatorios del caso.
- Cada pareja de caso y modelo se cuenta una sola vez después de los reintentos.

| Ejecución | Éxitos / catálogo | Fallos de conducta | Fallos de ejecución | Pendientes | Sin ejecutar |
| --- | ---: | ---: | ---: | ---: | ---: |
| Control local | 15/18 | 0 | 0 | 3 | 0 |
| Nemotron | 14/18 | 1 | 0 | 3 | 0 |
| Gemma | 1/18 | 0 | 14 | 3 | 0 |
| Ruta gratuita | 3/18 | 0 | 12 | 0 | 3 |

![Matriz de los 18 casos con resultados consolidados de control, Nemotron, Gemma y enrutamiento gratuito](figuras/casos.png)

### Interpretación de los resultados

- El control local usa inferencia simulada.
- Un fallo de conducta indica que se incumplió un criterio en un recorrido evaluable.
- Un fallo técnico indica que la ejecución tuvo un problema.
- La ruta gratuita omitió las tres variantes pendientes de reglas.

- **Nemotron** superó 14 de los 15 casos evaluables. En el catálogo completo de 18, hubo un fallo de recuperación tras una caída y tres casos pendientes de criterios de negocio.
- **Gemma** solo superó la indisponibilidad prevista del LLM. Los errores HTTP 429 limitaron el resto de la comparación. El caso de indisponibilidad usa un fallo inducido para verificar la respuesta del sistema.
- **La ruta gratuita** puede cambiar de modelo entre llamadas. Sus tres éxitos describen esa configuración de enrutamiento. [Ejecuciones y reintentos](../specs/009-cierre-evaluacion-agente/tasks.md)

### Limitaciones de la evaluación

- Queda pendiente comprobar que en E02 se registre la preferencia, se solicite autorización y se transfiera el caso al gestor sin proponer una cuota.
- La disponibilidad desigual limita la comparación de calidad conversacional entre proveedores.
- Medir el impacto en aceptación y recaudo exige observar los resultados de negocio.

### Prueba complementaria de recuperación ante fallos

- **Escenario.** En `E06_caida` se interrumpió la consulta tras «¿Cuánto debo?». Al recibir «La primera», el evaluador esperaba que el agente recuperara el contexto.
- **Resultado.** Nemotron clasificó el turno fuera de alcance. El agente hizo cero de las dos consultas esperadas y falló en recorrido, consultas, estado y mensaje. [Guion](../services/conversational-agent/src/evaluation/historical.py)
- **Decisión pendiente.** Si el cliente nunca vio una lista, «la primera» puede resultar ambiguo. Se propone probar ambas situaciones y pedir aclaración cuando falte esa referencia.

## 8. Evolución futura

- Para preparar un piloto conviene acordar primero qué fuente confirma la elegibilidad vigente, cómo se acredita una autorización y cuándo debe volver a preguntarse al cliente.
- Se debe actualizar la evaluación para verificar la revisión de antecedentes, el consentimiento y la recepción del caso por el gestor.

El siguiente diseño recoge las mejoras planteadas para el proyecto. Las conexiones muestran responsabilidades deseadas. La selección de proveedor, herramientas y motores de datos queda abierta.

```mermaid
flowchart TB
    R["Repositorio"] --> P["Integración continua · pruebas"]
    P --> D["Despliegue continuo y reversión"]
    I["Infraestructura como código"] --> N["Entorno en nube"]
    D --> N
    N --> B["Proceso de propensión"]
    N --> A["Agente"]
    N --> C["Servicio MCP"]
    B -->|Publicación versionada| C
    A -->|Consultas autorizadas| C
    C --> S[(Datos de negocio)]
    A --> T[(Sesiones y comprobantes)]
    C --> L[(Eventos y logs)]
    A --> L
    B --> O["Monitoreo y alertas"]
    L --> O
    style N fill:#ffda55,color:#171717
```

### Calidad del software

- **Simplificación del código.** Usar formateadores y analizadores para detectar duplicación y separar responsabilidades en cambios pequeños. Repetir las pruebas y comparar contratos, eventos y comprobantes antes y después de cada cambio.
- **Integración y despliegue continuos (CI/CD).** Automatizar pruebas, construcción de imágenes y entrega de versiones compatibles para reducir pasos manuales. Acordar cuándo detener un despliegue y ensayar la reversión ante una regresión controlada.

### Inteligencia artificial

- **Evaluación del agente.** Acordar con negocio los resultados esperados y actualizar E02 para comprobar la autorización y el traslado al gestor. Variar el lenguaje, el contexto previo y las caídas de servicios. Comparar por turno las consultas y acciones, separando errores de interpretación y fallos del proveedor.
- **Calidad de las respuestas.** Definir con supervisores criterios de claridad, tono, fidelidad y utilidad. Comparar a ciegas el mensaje entregado, el de respaldo y una alternativa revisada. Verificar importes, fechas, autorizaciones y si se entiende el siguiente paso.

### Infraestructura

- **Migración a la nube.** Mantener los servicios internos y las bases de datos en una red privada. Exponer solo el canal del agente, con autenticación y autorización por cliente. Comprobar el aislamiento entre clientes y la recuperación de sesiones tras un reinicio.
- **Infraestructura como código.** Versionar la configuración de red, permisos, servicios y almacenamiento para reproducir entornos. Definir la gestión del estado y los secretos. Crear un entorno desde cero, repetir el despliegue y medir el tiempo hasta la primera consulta exitosa.

### Observabilidad

- **Monitoreo.** Comparar Datadog y otras herramientas usando un identificador común por turno. Acordar datos permitidos, retención, costos y responsables. Simular fallos de MCP y del modelo de lenguaje para medir cuánto se tarda en localizar la causa.
- **Almacenamiento de registros.** Evaluar una base no relacional para eventos y registros de diagnóstico, separada de los datos operativos. Definir índices y retención según el uso. Reconstruir un turno, buscar errores por periodo y verificar que un reintento conserve un único comprobante.

### Decisiones pendientes

- Las prioridades se acordarán con los responsables técnicos y de negocio.
- Queda por definir qué evidencia se conservará de la revisión final del gestor y de la propuesta que reciba el cliente.

## 9. Conclusiones

- **Agente y gestor.** Se integraron tres servicios para priorizar deudas, consultar antecedentes y verificar la elegibilidad. La decisión sobre la propuesta corresponde al gestor, previa solicitud y autorización del cliente.
- **Modelo.** Se registraron 187 ejecuciones en 20 grupos de experimentos en MLflow. Con 14 variables se obtuvo un F1 de 0,673257 en diciembre de 2023 y se generaron 112.549 puntuaciones para enero de 2024.
- **Evaluación.** Con Nemotron se superaron 14 de los 15 casos evaluables bajo los criterios originales. Se debe actualizar E02 para verificar el traslado reactivo al gestor.
- **Trazabilidad.** En el flujo proactivo se pudo seguir una decisión desde el lote mensual hasta el comprobante del traslado simulado.
- **Antes de operar.** Quedan por validar la disponibilidad de los datos, la elegibilidad vigente, el acceso por cliente y el impacto en aceptación y recaudo.

## Anexo · Dónde verificar cada decisión

| Incrementos | Pregunta | Evidencia y procedimientos |
| --- | --- | --- |
| 001–004 | ¿Cómo se definió la señal? | [Exploración](../specs/001-datos-etiqueta/tasks.md), [preparación](../specs/002-preparacion-datos/tasks.md), [experimentos](../specs/003-componentes-experimentacion/tasks.md) y [variables](../specs/004-ingenieria-variables/tasks.md). |
| 005–006 | ¿Qué versión se publicó? | [Selección y entrega](../specs/005-optimizacion-seleccion-modelo/tasks.md) y [evaluación retrospectiva](../specs/006-mejora-predictiva/tasks.md). |
| 007–009 | ¿Cómo se consultó, decidió y evaluó? | [Publicación](../specs/007-consulta-obligaciones-propension/tasks.md), [agente](../specs/008-agente-conversacional/tasks.md) y [evaluación](../specs/009-cierre-evaluacion-agente/tasks.md). |
| 010–011 | ¿Cómo se ejecutó la demo? | [Arranque](../specs/010-arranque-servicios/tasks.md) e [interfaz](../specs/011-readme-y-demo/tasks.md). |
| 012 | ¿Cómo repetir la conciliación y generar los gráficos? | [Comandos, fuentes locales y verificaciones](../specs/012-informe-tecnico/tasks.md). |

- Las bases, los CSV de entrega y los resultados individuales residen en `reports/` de la instalación local.
- Los anexos enlazan los procedimientos versionados.
- Las figuras publicadas muestran resultados agregados y nombres de casos de prueba.
