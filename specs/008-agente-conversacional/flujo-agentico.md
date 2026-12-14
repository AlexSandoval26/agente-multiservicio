# Cómo funciona el sistema agéntico

## Flujo propuesto · Siguiente mejor acción

El prototipo usa un agente con nodos de LangGraph. Cada nodo recibe datos definidos por contrato y entrega un resultado que el grafo puede validar. Un turno completo puede terminar con una consulta, una aclaración, una oferta elegible, una explicación de restricciones o una solicitud de atención humana. La gestión proactiva comienza con un caso de cobranza. La reactiva comienza con el mensaje del cliente.

```mermaid
flowchart TD
    P["Inicio proactivo: caso de cobranza"] --> S["Cargar sesión y ámbito del cliente"]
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

Las rutas de negociación y escalamiento representan el objetivo de la feature. El tercer incremento implementará E02 y E03 tras aprobar el [plan](plan.md#tercer-incremento--siguiente-mejor-acción). La coordinación multiagente solicitada por el enunciado sigue como requisito de entrega por resolver.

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
