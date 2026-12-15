# Agente de cobranza | Validación de opciones de pago

## 1. Qué construimos y cómo trabajamos

El proyecto partió de una pregunta de negocio. **Cuando un cliente pide ayuda para pagar, ¿qué alternativa puede comunicarle el agente con la información disponible?** Para responderla trabajamos por incrementos. Antes de programar cada función, definimos la conducta esperada con ejemplos, revisamos el diseño y acordamos cómo probarlo.

Una *obligación* es una deuda concreta del cliente. La *elegibilidad* indica si las reglas vigentes permiten ofrecerle una alternativa para esa deuda. El agente debe distinguir tres situaciones que para el cliente tienen consecuencias distintas.

| Evidencia disponible | Respuesta que se espera del agente |
| --- | --- |
| Hay opciones vigentes y comparables. | Atender la preferencia del cliente, por ejemplo identificar la cuota más baja. |
| Existe una restricción confirmada. | Explicar el motivo que consta en la consulta. |
| Falta evidencia de vigencia. | Informar que la opción sigue sin verificar. En un contacto proactivo, pedir permiso para que un gestor la revise. |

La demostración se ejecuta localmente y recurre a un proveedor externo, OpenRouter, para interpretar los mensajes. En la modalidad **reactiva**, el cliente solicita opciones. En la **proactiva**, al iniciar la sesión el sistema decide si corresponde abrir la conversación y por cuál deuda empezar. El modelo de propensión usa respuestas históricas para priorizar las deudas del mes siguiente.

La prueba combina una cartera histórica enmascarada con diálogos de prueba. Las condiciones vigentes de las ofertas se simularon en escenarios controlados. Los traslados terminan en un comprobante local. La aplicación efectiva de acuerdos y el recaudo quedan pendientes de validación operativa.

## 2. Cómo desarrollamos el proyecto con agentes

Usamos **desarrollo guiado por especificaciones** (SDD, por sus siglas en inglés). El equipo definió el alcance, revisó los criterios de negocio y autorizó los planes. El agente de desarrollo ayudó a redactar las especificaciones, implementar las tareas y ejecutar las pruebas. El agente de cobranza es la aplicación que se construyó con ese método.

```mermaid
flowchart LR
    A["Necesidad y<br/>casos de prueba"] --> B["Revisar la<br/>especificación"]
    B --> C["Diseñar y<br/>aprobar el plan"]
    C --> D["Implementar<br/>y probar"]
    D --> E["Revisar resultados<br/>y decidir qué sigue"]
    E -->|Nuevo incremento| A
    style C fill:#ffda55,color:#171717
```

### Del requisito a una prueba de conversación

Primero ensayamos reglas con datos sintéticos. Al incorporar la cartera histórica apareció una pregunta sobre la vigencia de las ofertas. Decidimos consultar los hechos por medio de **MCP**, un protocolo que permite al agente invocar herramientas de otro servicio. Así cada respuesta puede vincularse a la consulta que la respalda.

| Etapa | Aplicación al proyecto |
| --- | --- |
| Especificar | Identificar al cliente mediante un código enmascarado, recuperar el periodo correcto y conservar evidencia de cada consulta. [Requisitos](../specs/008-agente-conversacional/spec.md) |
| Planear y revisar | El plan aprobado asignó los hechos al servicio de consultas y el estado de la conversación al agente. Reservó las pruebas con opciones vigentes para escenarios sintéticos. [Diseño](../specs/008-agente-conversacional/plan.md) |
| Implementar | Se preparó el contexto histórico, se publicaron los datos y se conectó la política de selección con las herramientas de consulta. [Adaptador MCP](../services/conversational-agent/src/adapters/mcp_accounts.py) |
| Verificar | Las pruebas comprobaron una apertura sin oferta confirmada, el cierre ante un rechazo y el tratamiento de un cliente ausente. [Evidencia](../specs/008-agente-conversacional/tasks.md) |

El siguiente cambio nació de un incidente. El clasificador local interpretó «Si transladame» como una solicitud fuera de alcance y la sesión quedó abierta. Incorporamos un **modelo de lenguaje (LLM)** para interpretar expresiones del cliente. La aplicación conservó el control de la autorización y el registro del traslado. La nueva prueba incluyó el error ortográfico original, negativas y mensajes ambiguos. El plan y las pruebas documentan la decisión y su resultado. El detalle de cada conversación de revisión queda fuera del registro disponible. [Bitácora](process.md#008--interpretación-con-openrouter-en-gradio)

## 3. Diseño general de la solución

### Vista funcional

Tres componentes resuelven preguntas diferentes. El primero se ejecuta por lotes, antes de la atención. Los otros dos colaboran durante la conversación.

```mermaid
flowchart TD
    P["Propensión · ¿por dónde empezar?<br/>Calcula una puntuación por deuda"]
    C["Consultas · ¿qué se puede verificar?<br/>Recupera hechos y restricciones"]
    A["Agente · ¿qué procede comunicar?<br/>Aplica las reglas y registra la decisión"]
    U["Cliente o gestor en la demostración"]
    P -->|Publicación mensual| C
    C -->|Contexto y elegibilidad| A
    A <-->|Solicitud y respuesta| U
    style A fill:#ffda55,color:#171717
```

La división permite consultar un lote publicado mientras el entrenamiento está detenido. También obliga a identificar el periodo de cada hecho. Una predicción para enero puede convivir con un saldo observado en diciembre y con una elegibilidad todavía desconocida. Para establecer la vigencia se necesita consultar la elegibilidad en una fuente actualizada.

## 4. Cómo se construyó el modelo de propensión

### Vista analítica

El modelo asigna una puntuación o *score* a cada combinación de cliente, número de deuda original, número actual y mes. Su objetivo es anticipar la respuesta a una opción de pago en el mes siguiente.

La *etiqueta* es la respuesta histórica que el modelo intenta predecir. Al explorar los datos encontramos registros positivos que reflejaban interés sin aceptación y negativos en los que se desconocía si se había presentado una oferta. Por eso usamos la puntuación para ordenar oportunidades de conversación. Convertirla en una probabilidad de aceptación efectiva exigiría validar primero la etiqueta. [Exploración de datos](../specs/001-datos-etiqueta/tasks.md)

```mermaid
flowchart TD
    F["Historial de pagos, cuotas, mora y gestión"] --> V["Preparar variables anteriores al mes objetivo"]
    V --> A["Agosto a octubre de 2023 · entrenar"]
    A --> N["Noviembre · comparar modelos y elegir el corte"]
    N --> D["Diciembre · evaluar la configuración elegida"]
    N --> M[("MLflow<br/>Experimentos y métricas")]
    D --> M
    D --> E["Enero de 2024 · generar y publicar las puntuaciones"]
    style D fill:#ffda55,color:#171717
```

El equipo registró las comparaciones y sus parámetros en MLflow, una herramienta de seguimiento de experimentos.

La configuración elegida combina **14 variables**. Diez describen pagos y cuotas, incluida la cobertura de otras deudas. Las cuatro restantes reflejan mora, producto, mejor gestión y segmento. Para representar categorías mediante la respuesta histórica se utilizó una codificación estadística llamada WoE. Se agruparon los registros de un mismo cliente al dividir los datos para evitar usar sus propias respuestas al codificarlos. Queda por confirmar cuándo está disponible cada fuente en operación. [Ingeniería de variables](../specs/004-ingenieria-variables/tasks.md)

### Qué se ajustó y cómo se eligió

LightGBM combina árboles de decisión para generar una predicción. Comparamos dos configuraciones con las mismas 14 variables. Llamamos **base** a la de 100 árboles y **ajustada** a la elegida tras probar cambios en la cantidad y complejidad de los árboles y en el ritmo de aprendizaje. Esta última usa 300 árboles, hasta 31 hojas por árbol y una tasa de aprendizaje de 0,03.

Usamos **F1** para combinar precisión y sensibilidad. La precisión pregunta cuántas predicciones positivas coincidieron con la etiqueta. La sensibilidad pregunta cuántos de los positivos registrados se recuperaron. La brecha mide cuánto cambia F1 entre el entrenamiento y la validación.

| Configuración | F1 en noviembre | Brecha absoluta | Tiempo para puntuar noviembre |
| --- | ---: | ---: | ---: |
| Base · 100 árboles | 0,693590 | 0,001316 | 0,49 s |
| Ajustada · 300 árboles | 0,693456 | 0,000592 | 1,92 s |

La base fue más rápida y aventajó a la ajustada en 0,000134 de F1. El intervalo de confianza de la diferencia incluía cero. Ante resultados tan cercanos se eligió la ajustada por su menor brecha. Se fijaron sus parámetros y el corte antes de examinar diciembre. [Comparación EXP-125](../specs/005-optimizacion-seleccion-modelo/tasks.md)

![Comparación de noviembre y evaluación independiente de diciembre](figuras/propension.png)

Solo se evaluó la configuración elegida en la prueba independiente de diciembre. Obtuvo **F1 de 0,673257**, precisión de **55,59 %** y sensibilidad de **85,35 %**. Estas métricas corresponden al corte de clasificación de 0,346636 elegido en noviembre. Con el corte de 0,5 el F1 habría sido 0,621591. El filtro de contacto de la demo tiene otro propósito y se explica en el capítulo 6.

### Qué recibió el agente

La primera versión del modelo (v1) produjo **112.549 puntuaciones** de enero. Se publicó por su vínculo con la evaluación de diciembre. Una segunda versión del modelo (v2) incorporó diciembre al entrenamiento. Los análisis posteriores exploraron nuevas señales con ese mes ya observado. La calificación externa de enero frente a la meta de F1 de 0,715 sigue pendiente. [Entrega y reajuste](../specs/005-optimizacion-seleccion-modelo/tasks.md) · [Contrastes posteriores](../specs/006-mejora-predictiva/tasks.md)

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

En la demo, para interpretar un turno se envían la modalidad, las posiciones disponibles, la selección, estados recientes y el mensaje actual con los datos detectados ocultos. La redacción asistida utiliza variantes con marcadores. El sistema resuelve los valores localmente. El acceso al servicio de consultas depende de la red habilitada. La autorización individual por cliente y operación sigue pendiente para un despliegue operativo. [Interpretación](../services/conversational-agent/src/models/intent.py) · [Configuración de la aplicación](../services/conversational-agent/src/app.py)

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

El agente conserva referencias de consulta para relacionar los registros de ambas bases. La publicación por lote se confirma en una transacción. Cada conversación se puede investigar a partir de la versión que se consultó.

### Qué guarda cada componente

| Almacén | Escritura y lectura | Pregunta que permite resolver |
| --- | --- | --- |
| MLflow local | Propensión registra receta, parámetros, métricas y artefactos por ejecución. El analista compara versiones. | ¿Cómo se eligió el modelo del lote? |
| SQLite de cobranza | El importador carga `lotes`, `scores`, `contextos` y `contexto_filas`. El servicio consulta esos datos y registra operaciones en `consultas` y respuestas de contexto en `respuestas_contexto`. | ¿Qué hechos y qué versión recibió el agente? |
| SQLite del agente | La aplicación guarda sesiones, revisiones y aperturas en `sessions`, `reviews` y `openings`. Persiste turnos, eventos y traslados en `turns`, `events` y `handoffs`. | ¿Qué se pidió, qué decidió el agente y qué efecto quedó confirmado? |

La clave de una obligación combina cliente, número original y número actual. Como un número puede repetirse, las consultas por número devuelven candidatas ante una ambigüedad. La referencia exacta permite resolver la elección. El operador conserva el identificador de consulta para reconstruir la respuesta incluso si cambia el lote activo. [Publicación y consultas](../specs/007-consulta-obligaciones-propension/tasks.md)

**Dato complementario.** De las 112.549 filas preparadas para enero, 29.040 tenían saldo de capital disponible. El score puede existir aunque falte el saldo. Para comunicar un importe se necesita el hecho correspondiente y su fecha de corte de diciembre de 2023. [Preparación del contexto](../services/propensity/src/preparar_contexto_cobranza.py)

**Ejecución local.** Compose inicia dos procesos de atención. El agente espera a que el servicio de consultas esté disponible. Expone Gradio y la API en `127.0.0.1:8010` y llama a `http://collections-mcp:8011/mcp` en la red interna. Cada servicio monta su directorio de estado. La alternativa Bash usa localhost para ambos. La publicación se prepara previamente. El acceso a la cartera depende del acceso a la red del servicio. [Compose](../compose.yaml) · [Arranque y recuperación](../specs/010-arranque-servicios/tasks.md)

## 6. Cómo se validan las opciones de pago

### Decisiones durante un turno

El modelo de lenguaje interpreta la intención. El agente identifica la deuda y consulta la elegibilidad. Una política local decide qué acción está permitida. Por último, la aplicación valida el mensaje y registra la respuesta. Este es el recorrido de negociación dentro del grafo de LangGraph. [Grafo del turno](../services/conversational-agent/src/conversation/flow.py) · [Reglas de decisión](../services/conversational-agent/src/conversation/policy.py)

```mermaid
flowchart TD
    A["Interpretar la solicitud"] --> B{"¿Deuda identificada?"}
    B -->|Falta precisión| C["Pedir aclaración"]
    B -->|Sí| D{"Consultar elegibilidad"}
    D -->|Restricción| E["Explicar la causa"]
    D -->|Sin verificar| F["Informar la incertidumbre"]
    D -->|Vigente| G{"¿Preferencia y opciones comparables?"}
    G -->|Sí| H["Proponer la menor cuota"]
    G -->|Falta información o hay empate| C
    style D fill:#ffda55,color:#171717
```

### Flujo reactivo · el cliente pide alternativas

El cliente puede iniciar una consulta aunque su puntuación sea baja. Si tiene varias deudas y falta la selección, se le pide identificar cuál quiere revisar. La respuesta depende de lo que el servicio de elegibilidad pueda confirmar para esa deuda.

```mermaid
sequenceDiagram
    participant C as Cliente
    participant A as Agente
    participant M as Consultas MCP
    C->>A: ¿Qué opciones tengo?
    A->>M: Recuperar obligaciones
    M-->>A: Deudas disponibles
    opt Hace falta identificar una deuda
        A-->>C: ¿Cuál quieres revisar?
        C->>A: Elegir una
    end
    A->>M: Verificar elegibilidad
    alt Opciones vigentes
        M-->>A: Alternativas y condiciones
        opt Falta conocer la preferencia
            A-->>C: ¿Qué condición prefieres?
            C->>A: Quiero la cuota más baja
        end
        A-->>C: Proponer la menor cuota si es comparable y única
    else Restricción confirmada
        M-->>A: Motivo registrado
        A-->>C: Explicar la restricción
    else Vigencia sin verificar
        M-->>A: Falta confirmación
        A-->>C: Informar que no se pudo verificar una opción
    end
```

La secuencia reúne variantes de prueba independientes. En el control local se simuló la elegibilidad sobre perfiles históricos enmascarados. Estas respuestas permiten observar cómo cambia la conducta al cambiar la evidencia.

| Solicitud | Evidencia del escenario | Resultado comprobado |
| --- | --- | --- |
| «Quiero la cuota más baja» | Alternativas vigentes comparables en pesos. | Se propuso la opción de prueba DEMO-B, con cuota de 120.000 COP. |
| «¿Qué opciones tengo?» | El servicio confirmó que no había opciones autorizadas. | El agente comunicó la restricción. |
| «¿Puedo negociar?» | Se había aplicado una opción recientemente. | El agente explicó la causa de la restricción. |
| «¿Qué opciones tengo?» | Faltaba confirmación de vigencia. | El agente informó que no pudo verificar una opción. |

La política compara cuotas en la misma moneda y requiere un mínimo único. Si falta la preferencia, las monedas difieren o hay empate en la cuota menor, se solicita una aclaración. La preferencia por la cuota más baja tampoco determina cuál alternativa tiene menor coste total. [Escenarios E02 y E03](../services/conversational-agent/src/evaluation/historical.py)

### Flujo proactivo · el agente abre una revisión

La modalidad proactiva comienza al iniciar la sesión de prueba en Gradio. El agente evalúa si corresponde preguntar por alternativas de pago. El **sondeo** es esa invitación inicial. En esta prueba, el corte configurable de 0,70 filtró las deudas que pasarían a revisión. Su rendimiento como política de contacto está pendiente de evaluación.

```mermaid
sequenceDiagram
    participant G as Demo en Gradio
    participant A as Agente
    participant M as Consultas MCP
    participant C as Cliente
    G->>A: Iniciar revisión de opciones de pago
    A->>M: Consultar contexto y puntuaciones
    M-->>A: Deudas del periodo
    loop Cada candidata que supera el filtro
        A->>M: Consultar elegibilidad
        M-->>A: Estado y evidencia
    end
    A->>A: Aplicar restricciones y elegir candidata
    alt Existe opción vigente confirmada
        A-->>C: Comunicar disponibilidad y pedir autorización
    else Vigencia sin verificar
        A-->>C: ¿Quieres que un gestor revise las alternativas?
    else Sin candidata o empate en el máximo
        A-->>G: Omitir el sondeo
    end
    opt Hay sondeo abierto
        alt El cliente autoriza
            C->>A: Solicitar traslado
            A->>A: Registrar traslado simulado
            A-->>C: Confirmar solo con comprobante
        else El cliente rechaza
            C->>A: Rechazar
            A-->>C: Registrar rechazo y cerrar
        end
    end
```

**Una sesión histórica de enero de 2024.** De las 18 deudas de un perfil de prueba, 15 quedaron por debajo del filtro. Las otras tres recibieron la misma respuesta sobre vigencia. Se muestran ordenadas por puntuación y sin identificadores de cliente.

| Candidata | Puntuación | Elegibilidad | Decisión |
| --- | ---: | --- | --- |
| A | 0,78280 | Sin verificar | Abrir una revisión por tener la puntuación más alta. |
| B | 0,77963 | Sin verificar | Descartar por menor puntuación. |
| C | 0,77963 | Sin verificar | Descartar por menor puntuación. |

El valor 0,78280 estableció una prioridad. Interpretarlo como un 78,28 % de probabilidad de aceptar la oferta excedería la evidencia. El agente pidió permiso para revisar alternativas con un gestor. Tras la autorización del cliente, registró el traslado simulado y cerró la sesión. Si falla la entrega, la aplicación permite reintentarla. [Reconstrucción del caso](../specs/012-informe-tecnico/verificar.py)

**¿Tiene prioridad una oferta confirmada?** La política elige la mayor puntuación entre las deudas que admiten sondeo. Dos controles sintéticos muestran cómo influye el estado de la deuda con mayor puntuación.

| Deuda con 0,92 | Deuda con 0,81 | Resultado observado |
| --- | --- | --- |
| Restricción confirmada | Opción vigente | Se excluyó la de 0,92 y se eligió la de 0,81. |
| Vigencia sin verificar | Opción vigente | Se eligió la de 0,92 para pedir una revisión, sin presentar una oferta. |

Una consulta indisponible excluye a la candidata. Si dos candidatas empatan en el máximo, se omite la apertura. Antes de operar conviene acordar con negocio si una oferta confirmada debe tener preferencia sobre una revisión pendiente. [Política proactiva](../services/conversational-agent/src/conversation/proactive.py) · [Controles reproducibles](../specs/012-informe-tecnico/verificar.py)

### Cómo se controla el mensaje final

Con la redacción asistida activa, la aplicación parte de una plantilla asociada al estado autorizado. Reemplaza valores por marcadores y ofrece al modelo variantes permitidas. Después valida la elección y resuelve los valores localmente. Ante una variante inválida conserva la redacción de respaldo y registra el motivo. [Redacción controlada](../services/conversational-agent/src/conversation/wording.py)

Un mismo identificador de turno y mensaje permite recuperar la respuesta guardada. Si el mensaje cambia con ese identificador, la aplicación rechaza el conflicto. El control de integración verificó que al repetir el traslado por API se recupera el resultado y se conserva el cierre. Esta garantía se refiere al comprobante local de la demo. [Integración de la 009](../specs/009-cierre-evaluacion-agente/tasks.md)

## 7. Evaluación y monitoreo

### Vista de observabilidad

Para responder «¿por qué se pidió un traslado?» conviene empezar por el comprobante. La apertura contiene el motivo de selección y las referencias MCP. La respuesta del turno permite comprobar si la solicitud terminó en recepción, rechazo o indisponibilidad.

```mermaid
flowchart TD
    H["Comprobante<br/>handoffs"] -->|Sesión| T["Resultado<br/>turns"]
    T -->|Sesión y solicitud| E["Etapas<br/>events"]
    T -->|Sesión| O["Selección<br/>openings"]
    O -->|Referencia de consulta| C["Historial MCP<br/>consultas"]
    C -->|Lote| L["Versión y score"]
    style T fill:#ffda55,color:#171717
```

El [verificador del informe](../specs/012-informe-tecnico/verificar.py) abre las bases en modo de lectura. En la sesión del ejemplo comprobó tres vínculos.

1. El comprobante del turno coincide con el registro de traslado y con la evidencia de la acción `solicitar_transferencia`. La sesión quedó cerrada.
2. Las referencias de contexto y elegibilidad apuntan a operaciones exitosas en MCP. La segunda devolvió elegibilidad sin verificar. El éxito técnico de la consulta indica que se obtuvo una respuesta válida.
3. La clave compuesta de la obligación seleccionada recupera el mismo score en la publicación SQLite y en el CSV de v1. La ejecución de origen de la entrega coincide con la de la variante ajustada.

**Monitoreo disponible.** Los eventos de esa solicitud registraron recibir, orientar, preparar, validar, ejecutar y esperar. El historial MCP permite filtrar por operación y estado. Si falla el registro en SQLite, el servicio dispone de un archivo JSONL de contingencia. MLflow permite investigar la receta y sus métricas a partir de la ejecución de origen. El enlace entre la conversación y el experimento se reconstruye mediante las referencias de publicación. [Historial de consultas](../services/collections-mcp/src/consultas/registro.py) · [Seguimiento de experimentos](experimentacion.md)

**Pendiente operativo.** Para detectar incidentes mientras ocurren hacen falta una traza común entre servicios, alertas, responsables y criterios de actuación. También queda por definir cómo vigilar la frescura de cada lote, la evolución de los scores y el F1 cuando lleguen las etiquetas.

### Qué se evaluó

El catálogo de conversaciones, en su segunda versión, reúne **18 variantes de siete familias**. Hay 15 con criterios definidos. Las tres pendientes dependen de reglas de negocio sobre señales de pago, alternativas tras rechazo y recurrencia. Las pruebas combinan dos perfiles históricos enmascarados con diálogos y efectos simulados. [Catálogo de conversaciones](../services/conversational-agent/cases/v2.json)

| Dimensión | Evidencia que se revisa | Límite de interpretación |
| --- | --- | --- |
| Interpretación | Intención, recorrido y consultas observadas frente al guion. | Una respuesta ambigua puede requerir revisar el propio guion. |
| Reglas de negocio | Acción, autorización, estado final y comprobante. | Los efectos están simulados. |
| Respuesta al cliente | Hechos, términos requeridos, ofertas prohibidas y origen del texto. | La claridad y el tono requieren una evaluación adicional de los supervisores. |
| Disponibilidad | Fallos del proveedor y reintentos por escenario. | Un fallo de ejecución impide evaluar la conducta esperada. |

El [evaluador](../services/conversational-agent/src/evaluation/historical_run.py) exige que se cumplan los criterios obligatorios del caso. La tabla muestra resultados finales sobre el catálogo completo. Cada pareja de caso y modelo se cuenta una sola vez después de los reintentos.

| Ejecución | Éxitos / catálogo | Fallos de conducta | Fallos de ejecución | Pendientes | Sin ejecutar |
| --- | ---: | ---: | ---: | ---: | ---: |
| Control local | 15/18 | 0 | 0 | 3 | 0 |
| Nemotron | 14/18 | 1 | 0 | 3 | 0 |
| Gemma | 1/18 | 0 | 14 | 3 | 0 |
| Ruta gratuita | 3/18 | 0 | 12 | 0 | 3 |

![Matriz de los 18 casos con resultados consolidados de control, Nemotron, Gemma y enrutamiento gratuito](figuras/casos.png)

**Cómo leer la matriz.** El control local usa inferencia simulada. Un fallo de conducta indica que se incumplió un criterio en un recorrido evaluable. Un fallo técnico indica que la ejecución tuvo un problema. La ruta gratuita omitió las tres variantes pendientes de reglas.

- **Nemotron** superó 14 de los 15 casos evaluables. En el catálogo completo de 18, hubo un fallo de recuperación tras una caída y tres casos pendientes de criterios de negocio.
- **Gemma** solo superó la indisponibilidad prevista del LLM. Los errores HTTP 429 limitaron el resto de la comparación. El caso de indisponibilidad usa un fallo inducido para verificar la respuesta del sistema.
- **La ruta gratuita** puede cambiar de modelo entre llamadas. Sus tres éxitos describen esa configuración de enrutamiento. [Ejecuciones y reintentos](../specs/009-cierre-evaluacion-agente/tasks.md)

La revisión de los criterios de mensaje y de las respuestas fallidas no identificó ofertas indebidas en los casos revisados. Los fallos de proveedor y las reglas abiertas limitan la cobertura. Las diferencias de disponibilidad impiden clasificar a los proveedores por calidad conversacional. El catálogo mide comportamiento en escenarios seleccionados. El impacto sobre aceptación y recaudo requiere seguimiento de resultados de negocio.

### Prueba complementaria de recuperación ante fallos

En `E06_caida` el guion interrumpió la consulta de contexto tras «¿Cuánto debo?». En el segundo turno, «La primera», el evaluador esperaba recuperar el contexto e informar el saldo histórico de la primera obligación. Nemotron orientó el turno a `solicitud_fuera_de_alcance`. El agente hizo **cero consultas** de las dos esperadas y falló en recorrido, consultas, estado y mensaje. [Guion de recuperación](../services/conversational-agent/src/evaluation/historical.py)

Hay una decisión de negocio abierta. Si la caída impidió mostrar la lista, ¿tiene el cliente una referencia inequívoca para decir «la primera»? El criterio vigente espera informar el saldo. Proponemos probar por separado el caso con una lista ya presentada y el caso sin lista visible. En el segundo, una respuesta candidata sería «Puedo volver a consultar tus obligaciones. ¿Quieres que te muestre la lista para elegir una?». Esa redacción queda sujeta a revisión.

## 8. Evolución futura

Para preparar un piloto conviene acordar primero qué fuente confirma la elegibilidad vigente, cómo se acredita una autorización y cuándo debe volver a preguntarse al cliente. También faltan las reglas para registrar acuerdos y revisar nuevas alternativas tras un rechazo.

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

### Calidad del agente

| Mejora y problema | Cambio y dependencia | Cómo comprobarlo |
| --- | --- | --- |
| Evaluación · un fallo mezcla recuperación, interpretación y acceso a datos. | Versionar guiones con variaciones de lenguaje, caídas y contexto previo. Acordar con negocio la acción esperada por escenario. | Ejecutar las mismas variantes por versión y comparar por turno la acción, las consultas, el efecto y el mensaje. Registrar reintentos y fallos del proveedor. |
| Respuestas · una frase permitida puede dejar al cliente sin un siguiente paso claro. | Comparar la respuesta entregada, la de respaldo y una alternativa revisada. Definir con supervisores una rúbrica de claridad, tono, fidelidad y utilidad. | Revisar a ciegas pares de mensajes con los mismos hechos. Documentar diferencias de criterio y comprobar importes, fechas y autorizaciones. |
| Código · simplificar cambios en reglas y recorridos. | Evaluar formateadores, analizadores y herramientas para detectar duplicación. Elegir reglas de limpieza y preparar versiones pequeñas por responsabilidad. | Ejecutar las mismas pruebas antes y después. Revisar cambios en contratos, eventos y comprobantes además de los hallazgos de las herramientas. |

### Despliegue y operación

| Mejora y problema | Cambio y dependencia | Cómo comprobarlo |
| --- | --- | --- |
| Nube · la demo depende de directorios y procesos locales. | Separar el trabajo por lote de los servicios de atención. Definir red privada, identidad, autorización por cliente y almacenamiento persistente con el proveedor elegido. | Desplegar un entorno de prueba, publicar un lote y verificar acceso autorizado, aislamiento y recuperación de sesión tras reinicio. |
| Integración y despliegue continuos (CI/CD) · la comprobación y entrega de versiones requiere intervención manual. | Automatizar pruebas, construcción de imágenes y promoción de versiones compatibles. Acordar condiciones de despliegue y reversión. | Introducir una regresión controlada, verificar que se detiene la entrega y ensayar la vuelta a la versión anterior. |
| Infraestructura como código · reproducir un entorno exige conocer su configuración. | Versionar red, permisos, servicios y persistencia. Definir cómo separar ambientes y administrar el estado y los secretos. | Crear un entorno desde cero, repetir la aplicación y revisar las diferencias y el tiempo hasta la primera consulta exitosa. |
| Monitoreo · investigar un fallo exige cruzar registros locales. | Comparar Datadog y otras candidatas con una referencia común por turno. Definir datos permitidos, retención, coste y responsables. | Provocar un error MCP y una indisponibilidad del LLM. Medir si el operador localiza el turno, el componente y el motivo, y cuánto tarda. |
| Persistencia · operaciones, auditoría y diagnóstico tienen patrones de consulta distintos. | Explorar una base no relacional para logs y eventos. Definir esquemas, índices y retención por uso. Preservar la consistencia de sesiones, lotes y comprobantes. | Reproducir un turno, buscar errores por periodo y comprobar que un reintento conserva un solo comprobante tras la migración. |

Las prioridades se acordarán con los responsables técnicos y de negocio. Para la revisión del agente conviene resolver qué puede afirmar ante contexto incompleto, qué señales autorizan un acuerdo y qué evidencia debe conservar una derivación.

## 9. Conclusiones

- **Decisión de negocio.** La demo distingue una restricción confirmada de la falta de evidencia. El ensayo con opciones simuladas mostró cómo presentar la cuota menor. La sesión histórica permitió comprobar la solicitud de revisión y su traslado local.
- **Diseño.** Separar el cálculo mensual, la consulta de hechos y las reglas del agente permitió reconstruir la decisión desde el lote hasta el comprobante. La prioridad depende de la propensión y de los filtros de negocio.
- **Evaluación.** El fallo de recuperación muestra por qué conviene revisar tanto la interpretación como la información que vio el cliente. La disponibilidad de los proveedores limitó las comparaciones.
- **Antes de operar.** Quedan por validar la fuente vigente de opciones, las reglas abiertas, el acceso por cliente y el efecto sobre aceptación y recaudo. El despliegue y el monitoreo propuestos requieren decisiones de infraestructura.

## Anexo · Dónde verificar cada decisión

| Incrementos | Pregunta | Evidencia y procedimientos |
| --- | --- | --- |
| 001–004 | ¿Cómo se definió la señal? | [Exploración](../specs/001-datos-etiqueta/tasks.md), [preparación](../specs/002-preparacion-datos/tasks.md), [experimentos](../specs/003-componentes-experimentacion/tasks.md) y [variables](../specs/004-ingenieria-variables/tasks.md). |
| 005–006 | ¿Qué versión se publicó? | [Selección y entrega](../specs/005-optimizacion-seleccion-modelo/tasks.md) y [evaluación retrospectiva](../specs/006-mejora-predictiva/tasks.md). |
| 007–009 | ¿Cómo se consultó, decidió y evaluó? | [Publicación](../specs/007-consulta-obligaciones-propension/tasks.md), [agente](../specs/008-agente-conversacional/tasks.md) y [evaluación](../specs/009-cierre-evaluacion-agente/tasks.md). |
| 010–011 | ¿Cómo se ejecutó la demo? | [Arranque](../specs/010-arranque-servicios/tasks.md) e [interfaz](../specs/011-readme-y-demo/tasks.md). |
| 012 | ¿Cómo repetir la conciliación y generar los gráficos? | [Comandos, fuentes locales y verificaciones](../specs/012-informe-tecnico/tasks.md). |

Las bases, los CSV de entrega y los resultados individuales residen en `reports/` de la instalación local. Los anexos enlazan los procedimientos versionados. Las figuras publicadas muestran resultados agregados y nombres de casos de prueba.
