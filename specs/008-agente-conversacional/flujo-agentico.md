# Cómo funciona el sistema agéntico

## Flujo propuesto · Siguiente mejor acción

El prototipo usa un agente con nodos de LangGraph. Cada nodo recibe datos definidos por contrato y entrega un resultado que el grafo puede validar. Un turno completo puede terminar con una consulta, una aclaración, una oferta elegible, una explicación de restricciones o una solicitud de atención humana. La gestión proactiva comienza con un caso de cobranza. La reactiva comienza con el mensaje del cliente.

```mermaid
flowchart TD
    P["Inicio proactivo: evaluar y priorizar obligaciones"] --> N
    R["Inicio reactivo: mensaje del cliente"] --> S
    S --> I["Clasificar intención y datos aportados"]
    I --> C["Identificar obligación y consultar contexto pertinente"]
    C --> D{"¿Qué requiere el caso?"}
    D -->|Consulta| B["Verificar saldo y corte"]
    D -->|Negociación| E["Verificar elegibilidad y vigencia"]
    D -->|Dato faltante o conflicto| A["Determinar aclaración o escalamiento"]
    D -->|Atención humana| H["Determinar transferencia"]
    B --> N["Seleccionar la siguiente mejor acción y registrar el motivo"]
    E --> N
    A --> N
    H --> N
    N --> V{"¿Acción y evidencia válidas?"}
    V -->|Sí| X["Responder o ejecutar la acción autorizada"]
    V -->|Requiere verificación| F["Comunicar estado verificable y conservar la causa"]
    X --> G["Guardar decisión, eventos y respuesta"]
    F --> G
    G --> T["Esperar otro turno o cerrar"]
    T -->|Aclaración, rechazo o cambio de intención| S
```

| Nodo | Resultado que entrega |
| --- | --- |
| Clasificar | Intención, referencia aportada y preferencia expresada. El backend valida los valores antes de seguir. |
| Consultar | Obligación autorizada, hechos vigentes y referencias de los servicios. La propensión aporta contexto sobre aceptación. |
| Verificar elegibilidad | Alternativas vigentes y restricciones comprobadas. El servicio distingue una respuesta sin opciones de una consulta fallida. |
| Decidir | Acción, alternativa elegida cuando aplica, motivo, versión de política y evidencia. |
| Validar y comunicar | Acción autorizada y respuesta sustentada. Una operación confirmada conserva el comprobante del servicio. |
| Registrar | Resultado del turno y evidencia para contrastar decisión, ejecución y mensaje. |

### Cómo se vería una negociación

- **E02 · Varias opciones elegibles.** El cliente quiere negociar y pide la cuota más baja. Se simulan dos opciones vigentes y comparables. Para este caso, la política propuesta usa la preferencia explícita por menor cuota. La respuesta comunica la opción elegida, su cuota y el motivo.
- **E03 · Restricción vigente.** El servicio de elegibilidad devuelve una restricción por aplicación reciente. La acción esperada es explicar la restricción. Si falta una fecha comprobada, la respuesta conserva esa incertidumbre.
- **Si el cliente pide otra opción.** En la ruta prevista para E04, se registra el rechazo y se vuelve a consultar qué alternativas siguen vigentes antes de decidir.

Las rutas de negociación y escalamiento representan el objetivo de la feature. El tercer incremento implementa E02 y E03 con datos sintéticos según el [plan](plan.md#tercer-incremento--siguiente-mejor-acción). La coordinación multiagente solicitada por el enunciado sigue como requisito de entrega por resolver.

## Gestión reactiva y proactiva

Las dos modalidades usan el mismo agente, el mismo contexto por obligación y las mismas validaciones. Cambia quién inicia la gestión y el primer resultado que se espera.

| Modalidad | Inicio | Primer resultado |
| --- | --- | --- |
| Reactiva | El cliente escribe para consultar su deuda, negociar o contar una dificultad. | El agente resuelve la intención, identifica la obligación y decide si responde, pide un dato, consulta elegibilidad o deriva a un gestor. Un score bajo omite el sondeo proactivo. La consulta iniciada por el cliente conserva su propia ruta. |
| Proactiva en Gradio | El evaluador selecciona un perfil sintético y abre su sesión. La evaluación se ejecuta una vez al inicio de esa sesión. | Si la política habilita el sondeo, el agente escribe primero sobre la obligación seleccionada. Si se abstiene, registra el motivo y deja disponible el chat para una consulta reactiva. |
| Revisión a petición del gestor | El gestor pide revisar un cliente o una cartera. | Cada cliente se evalúa con sus obligaciones. El gestor recibe una recomendación con su motivo. La apertura del contacto es un paso posterior. |

La apertura en Gradio es un contacto simulado verificado con el MCP local. [Evidencia y ejecución](tasks.md#decisión-de-cobranza-y-sondeo-proactivo) La revisión solicitada por un gestor usa la misma política y puede terminar en una recomendación interna. El contacto por un canal real requiere autorización y un registro de envío. La revisión programada queda como opción para el diseño de operación.

```mermaid
flowchart LR
    R["Reactiva: el cliente escribe"] --> T["Clasificar la solicitud"]
    P["Proactiva: abrir sesión sintética en Gradio"] --> C["Revisar perfil, scores y antecedentes por obligación"]
    H["Gestor solicita revisar una cartera"] --> C
    C --> D{"¿Corresponde sondear interés?"}
    D -->|Sí| O["Priorizar una obligación entre las que permiten sondeo"]
    O --> M["Preparar mensaje inicial y registrar el motivo"]
    D -->|No| J["Registrar abstención e informar según el origen"]
    M --> K{"¿Qué inició la evaluación?"}
    K -->|Gradio| S["El agente abre la conversación simulada"]
    K -->|Gestor| Q["Entregar recomendación interna"]
    J -->|Cliente escribe en Gradio| T
    S --> W["Esperar respuesta del cliente"]
    W --> T
    T --> A["Aplicar el flujo de decisión y registrar el resultado"]
```

## Sondeo de interés con propensión e historial

- El corte de propensión se aplica por obligación y es propio del sondeo. La política registra su versión, modelo y periodo. Para el prototipo se propone que un score igual al corte pase este filtro. El valor operativo y el desempate entre obligaciones siguen pendientes.
- Para mencionar una alternativa histórica concreta como algo que se habló con el cliente, verificar la exposición y su vínculo con esa alternativa. Si la exposición específica es desconocida, usar una pregunta general.
- La autorización para ofrecer condiciones requiere elegibilidad vigente por obligación y fecha. Un sondeo registra interés. El gestor recibe la derivación para revisar la opción cuando el cliente desea continuar.

### Apertura y traslado a un gestor

1. El agente evalúa las obligaciones y decide si abre el chat. El mensaje identifica la obligación con una referencia enmascarada y pregunta si el cliente quiere saber más. Con una opción vigente verificada puede decir «Hay una opción de pago para tu tarjeta terminada en 42. ¿Te interesa saber más?». Si solo hay evidencia de una oferta anterior, pregunta si quiere que un gestor revise si sigue disponible.
2. Si el cliente muestra interés, el agente solicita autorización para trasladar el chat. Cuando el cliente autoriza, transmite al gestor la obligación, la opción mencionada cuando aplique, el contexto pertinente, el score y su periodo, las restricciones conocidas, el motivo de la selección y las referencias de evidencia. Al recibir el comprobante, comunica el traslado y cierra su sesión. El gestor se encarga de la validación de la opción y sus condiciones.
3. Si el cliente rechaza, el agente registra el rechazo y cierra ese chat proactivo. Si falta el comprobante tras una respuesta positiva, el agente registra el fallo e informa al cliente. La sesión sigue abierta para un reintento.

```mermaid
flowchart TD
    A["Evaluar y priorizar obligación"] --> B{"¿La política habilita el sondeo?"}
    B -->|No| C["Registrar abstención"]
    B -->|Sí| D["Abrir chat y preguntar si quiere saber más"]
    D --> E{"¿Le interesa?"}
    E -->|No| F["Registrar rechazo y cerrar el chat proactivo"]
    E -->|Sí| G["Pedir autorización para trasladar el chat"]
    G -->|Autoriza| H["Trasladar contexto y evidencia al gestor"]
    G -->|Declina| F
    H --> J{"¿El gestor confirmó recepción?"}
    J -->|Sí| I["Comunicar traslado y cerrar la sesión del agente"]
    J -->|No| W["Informar el fallo y permitir reintento"]
```

| Caso de uso | Datos a consultar | Acción y resultado esperado |
| --- | --- | --- |
| Score habilita sondeo y hay oferta histórica verificable | Propensión, periodo y versión, corte del sondeo, obligación, alternativa y evidencia de que fue comunicada. | Preguntar si al cliente le interesa que un gestor revise esa alternativa. Presentarla como antecedente hasta obtener confirmación vigente. |
| Score habilita sondeo y la exposición es desconocida | Propensión y corte, código y descripción de la preaprobación histórica, estado de exposición. | Preguntar de manera general si quiere revisar alternativas con un gestor. |
| Score habilita sondeo y falta historial verificable | Propensión y corte, obligación y resultado de la consulta histórica. | Si la política habilita el contacto, preguntar por interés de manera general y registrar la falta de historial. |
| Score bajo en una obligación | Propensión, periodo, versión y corte. | Excluir esa obligación con motivo `score_bajo` y revisar las demás. Si ninguna supera todos los filtros, abstenerse de abrir el sondeo. |
| Score ausente o de otro periodo | Estado de la consulta y periodo requerido, versión si existe. | Registrar el estado y omitir el sondeo basado en score. Si el cliente escribió, responder su solicitud con el contexto verificable. |
| Inelegibilidad confirmada | Obligación, fuente, restricción y vigencia. | Omitir ofertas restringidas aunque la propensión sea alta. Si el cliente pregunta, explicar la restricción comunicable y cualquier fecha verificada. |
| Cliente interesado | Intención explícita, obligación, opción o antecedente si aplica, contexto, evidencia, autorización y respuesta del canal del gestor. | Trasladar el chat con el contexto para que el gestor valide la opción. Comunicar recepción con comprobante y distinguir traslado de aprobación. |
| Cliente rechaza | Respuesta explícita y propuesta o sondeo al que se refiere. | Registrar el rechazo y cerrar el chat proactivo. Si pide otra alternativa, tratarlo como una nueva solicitud. |
| Contacto reactivo con score bajo o ausente | Intención, obligación, saldo o contexto disponible y elegibilidad vigente cuando corresponda. | Resolver la consulta de deuda. Si solicita negociar, verificar elegibilidad o derivar según la política cuando falte confirmación. |

La evaluación deberá distinguir una revisión interna de un contacto abierto. También verificará que un rechazo cierre la gestión, que una solicitud positiva se derive con autorización y que las confirmaciones al cliente estén respaldadas por el canal del gestor. Los casos de frontera del corte comprueban la decisión de sondear. Las restricciones vigentes se verifican por separado.

### Priorización de obligaciones del cliente

1. Listar las obligaciones puntuadas del cliente en el lote vigente y consultar el score, periodo y versión de cada una. Recuperar los antecedentes y restricciones de esa misma obligación. Una búsqueda sin registro en el lote indica score no disponible.
2. Aplicar el filtro de sondeo a cada obligación. Conservar el motivo de descarte si falta un score comparable, queda bajo el corte o existe una restricción que impide el sondeo. Comprobar también las restricciones que afectan a toda la gestión del cliente.
3. Para el prototipo, proponer primero la obligación con **mayor propensión entre las que permiten sondeo**, comparando scores del mismo periodo y modelo. El desempate y el posible uso de mora, saldo o impacto esperado como criterios adicionales quedan pendientes de definición.
4. Abrir el sondeo sobre una obligación identificada. Si ninguna permite sondeo, registrar el resultado y dejar disponible el chat. El antecedente determina la redacción del mensaje y cualquier oferta vigente requiere su propia confirmación.

La revisión registra las obligaciones consideradas, los motivos de descarte y la obligación seleccionada. Si el cliente pregunta por otra obligación, el flujo reactivo atiende esa selección una vez comprobado que le corresponde.

Para evaluar la priorización, incluir un cliente con dos obligaciones comparables donde la de mayor score tiene una restricción que impide el sondeo. El resultado esperado es considerar la otra si supera el filtro. Añadir casos con empate, score ausente y ninguna obligación disponible para sondeo. Verificar que reabrir el mismo evento de sesión no duplica el mensaje inicial, que un cliente puede escribir tras una abstención y que el rechazo termina el sondeo de esa obligación.

## Flujo de referencia implementado

### Flujo implementado · Consulta de saldo E05

Gradio envía cada mensaje a FastAPI con el identificador de conversación y un identificador de turno. La API recupera la selección anterior y ejecuta LangGraph. Si recibe el mismo turno con el mismo mensaje, devuelve la respuesta guardada. Si el identificador llega con otro mensaje, responde con HTTP 409.

```mermaid
flowchart TD
    A["Cliente envía un mensaje en Gradio"] --> B{"¿Turno ya registrado?"}
    B -->|Mismo mensaje| C["Devolver respuesta guardada"]
    B -->|Mensaje distinto| K["Responder HTTP 409"]
    B -->|Turno nuevo| recibir["Recibir turno"]
    recibir --> orientar["Interpretar mensaje y validar el JSON del modelo"]
    orientar -->|Consulta o selección| identificar["Resolver obligación dentro de la sesión"]
    orientar -->|Fallo del modelo u otra solicitud| preparar["Preparar respuesta"]
    identificar -->|Obligación válida| contexto["Consultar saldo y fecha de corte"]
    identificar -->|Selección ambigua o lista vacía| preparar
    contexto -->|Saldo disponible o ausente| preparar
    preparar --> validar["Validar los datos que se comunican"]
    validar --> esperar["Guardar estado, respuesta y eventos en SQLite"]
    esperar --> Z["Responder y esperar el siguiente mensaje"]
```

El modelo interpreta la intención y propone una posición. El backend resuelve esa posición con la lista que mostró al cliente. Si hay saldo, compone el mensaje con el monto, la moneda y el corte que devuelve el adaptador sintético. [Implementación del grafo](../../services/conversational-agent/src/conversation/flow.py)

### Ejemplo de conversación en tres turnos

```mermaid
sequenceDiagram
    actor Cliente
    participant Agente as Gradio y agente
    participant Saldo as Adaptador sintético
    participant DB as SQLite
    Cliente->>Agente: ¿Cuánto debo en mi tarjeta?
    Agente->>Saldo: Listar obligaciones de la sesión
    Saldo-->>Agente: Tarjetas 1 y 2
    Agente->>DB: Guardar orden de tarjetas y eventos del turno 1
    Agente-->>Cliente: ¿Cuál deseas consultar, tarjeta 1 o tarjeta 2?
    Cliente->>Agente: La primera.
    Agente->>Saldo: Consultar saldo de la tarjeta 1
    Saldo-->>Agente: 120000 COP al 14 de diciembre de 2026
    Agente->>DB: Guardar selección y eventos del turno 2
    Agente-->>Cliente: El saldo de la tarjeta 1 es 120000 COP al 2026-12-14.
    Cliente->>Agente: Ahora la segunda.
    Agente->>Saldo: Consultar saldo de la tarjeta 2
    Saldo-->>Agente: 90000 COP al 14 de diciembre de 2026
    Agente->>DB: Actualizar selección y guardar eventos del turno 3
    Agente-->>Cliente: El saldo de la tarjeta 2 es 90000 COP al 2026-12-14.
```

En el primer turno el evaluador espera una aclaración. En los dos siguientes compara la obligación, el saldo y el corte con el caso. También verifica las etapas recorridas en cada turno. [Dataset v1](../../services/conversational-agent/cases/v1.json) · [Evidencia de E05](tasks.md#segundo-incremento--primer-flujo-del-agente)
