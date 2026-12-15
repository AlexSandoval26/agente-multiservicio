# Diseño de arquitectura y operación de la solución

Se propone separar el cálculo mensual de propensión de la atención en línea. Así se podría actualizar el modelo sin interrumpir las conversaciones. La puntuación serviría para priorizar la revisión de una deuda. La posibilidad de ofrecer una opción de pago se verificaría durante la atención.

## 1. Servicios y conexiones

### Arquitectura de la demostración local

Se integraron tres servicios. El primero prepara las predicciones por lotes. Los otros dos atienden las conversaciones con los datos ya publicados, incluso cuando el entrenamiento está detenido.

| Servicio | Responsabilidad | Tecnologías | Acceso en la demo |
| --- | --- | --- | --- |
| [`propensity`](../services/propensity/) | Preparar datos, entrenar y evaluar el modelo y calcular una puntuación por deuda. | Python, LightGBM y MLflow | Por lotes, sin puerto de atención. |
| [`collections-mcp`](../services/collections-mcp/) | Publicar el lote y consultar deudas, puntuaciones, propuestas anteriores y elegibilidad simulada. | FastAPI, MCP y SQLite | Puerto interno `8011`. |
| [`conversational-agent`](../services/conversational-agent/) | Interpretar mensajes, validar las acciones permitidas y registrar cada turno. | FastAPI, LangGraph, Gradio, LiteLLM y SQLite | Chat y API en `127.0.0.1:8010`. |

El agente utiliza el protocolo MCP (Model Context Protocol) para consultar los datos de cobranza. La línea discontinua representa el traslado simulado en el flujo proactivo.

```mermaid
flowchart TD
    U["Cliente · Gradio o API"] <-->|HTTP| A["conversational-agent"]
    A <-->|MCP sobre HTTP| C["collections-mcp"]
    A <-->|LiteLLM| L["OpenRouter · proveedor externo"]
    A <-->|Turnos y eventos| S[("SQLite del agente")]
    A -.->|Traslado simulado| G["Gestor"]
    C <-->|Consultas e historial| B[("SQLite de cobranza")]
    P["propensity"] -->|CSV y contexto| I["Importador de collections-mcp"]
    I -->|Publicación del lote| B
    P -->|Parámetros, métricas y artefactos| M["MLflow"]
    style A fill:#ffda55,color:#171717
    style C fill:#ffda55,color:#171717
    style P fill:#ffda55,color:#171717
```

### Qué ocurre durante una consulta

- **Inicio.** [Docker Compose](../compose.yaml) inicia el agente cuando el servicio de consultas está disponible. Solo se publica el puerto del agente en la máquina local.
- **Consulta de datos.** Desde el agente se envían solicitudes a `http://collections-mcp:8011/mcp`. La base de cobranza se consulta a través de ese servicio.
- **Interpretación y redacción.** Mediante LiteLLM se consulta a OpenRouter para interpretar el mensaje y, cuando se habilita la redacción asistida, elegir entre variantes permitidas. Las reglas del agente validan la acción antes de ejecutarla.

### Qué se guarda y cómo se rastrea una respuesta

- **SQLite de cobranza.** Se guardan los lotes, las puntuaciones, el contexto histórico y las consultas con sus respuestas de contexto.
- **SQLite del agente.** Se registran las sesiones, los turnos, las revisiones, las aperturas proactivas, los eventos y los comprobantes de traslado.
- **Trazabilidad.** Desde un turno se puede seguir la referencia de consulta hasta el lote publicado y localizar en MLflow la ejecución del modelo que generó las puntuaciones. [Ejemplo verificado](informe-tecnico.md#vista-de-observabilidad)

### Arquitectura propuesta para producción

Se expondría al público únicamente el canal del agente. Los servicios y sus bases de datos permanecerían en una intranet local o en la nube. Se conectaría el servicio de consultas a una fuente de elegibilidad vigente y se habilitaría el traslado real al gestor en ambos flujos.

```mermaid
flowchart TD
    U["Cliente"] <-->|Canal autenticado| A
    subgraph R["Red privada"]
        A["conversational-agent<br/>Valida cada turno"] <--> S[("Sesiones y comprobantes")]
        A <-->|Consultas MCP| C["collections-mcp<br/>Consulta de cobranza"]
        C <-->|Verificación al momento| V["Fuente de elegibilidad vigente"]
        C <--> B[("Historial y puntuaciones")]
        D["Datos de cartera y gestión"] --> P["propensity<br/>Cálculo mensual"]
        P -->|Lote validado| B
        A <-->|Solicitud autorizada y recepción| G["Gestor de cobranza"]
    end
    A <-->|Texto enmascarado e interpretación| L["Proveedor de lenguaje"]
    style A fill:#ffda55,color:#171717
    style P fill:#ffda55,color:#171717
```

- **Acceso.** Se verificaría la identidad del cliente y su permiso sobre cada deuda antes de consultar datos. El agente usaría el protocolo MCP para pedir al servicio de cobranza solo la información autorizada.
- **Control del mensaje.** Se ocultarían los datos personales antes de consultar al proveedor de lenguaje. Se validaría la respuesta contra los hechos y las acciones permitidas. Ante una salida inválida se usaría una plantilla de respaldo.

## 2. Del dato a la decisión del gestor

1. **Preparar el corte.** Se validarían fechas, claves por cliente y deuda, duplicados y cobertura. Un lote incompleto quedaría aislado para evitar que reemplace la última publicación válida.
2. **Calcular y publicar.** Cada mes se aplicarían las transformaciones y el modelo aprobados. Se publicarían juntas las puntuaciones, el periodo y la versión para poder reconstruir cada consulta.
3. **Iniciar la revisión.** En el flujo reactivo se atendería la solicitud del cliente. En el proactivo se priorizarían las deudas según su puntuación. En ambos se consultarían las propuestas anteriores y las restricciones vigentes.
4. **Explicar el resultado.** Si existe una restricción, se comunicaría el motivo. Si no se puede confirmar la vigencia, se explicaría la incertidumbre sin presentar una alternativa histórica como disponible.
5. **Transferir y confirmar.** Si procede la revisión y el cliente solicita una propuesta y autoriza el traslado, se enviarían los antecedentes y su preferencia al gestor. Solo se confirmaría la recepción con un comprobante. El gestor decidiría si corresponde una oferta y definiría sus condiciones.

## 3. Despliegue y mantenimiento

```mermaid
flowchart TD
    C["Cambio de código, reglas o modelo"] --> T["Pruebas automáticas"]
    T --> I["Entorno de pruebas<br/>Validación de extremo a extremo"]
    I -->|Aprobación| P["Despliegue gradual"]
    P --> M["Monitoreo de servicio y resultados"]
    M -->|Regresión| R["Restaurar la versión compatible anterior"]
    R --> T
    M -->|Mejora identificada| C
    style M fill:#ffda55,color:#171717
```

- **Infraestructura como código.** Se versionarían la red, los permisos, los servicios y el almacenamiento para reproducir los entornos. Se mantendrían los secretos fuera del repositorio.
- **Actualización del modelo.** El cálculo mensual usaría la versión vigente. Para sustituirla se entrenaría una candidata con datos históricos y se compararían ambas en un periodo posterior reservado para prueba. Se registrarían los parámetros y resultados en MLflow antes de aprobar el cambio.
- **Integración y despliegue continuos (CI/CD).** Se probarían los contratos entre servicios, el aislamiento entre clientes y ambos recorridos hasta el gestor. Antes de ampliar el despliegue se comprobaría que un reintento conserve un único comprobante.
- **Recuperación.** Se mantendrían versiones compatibles del agente, las consultas y el lote. Se ensayaría la restauración de las bases desde copias de seguridad y se conciliarían los traslados pendientes antes de reenviarlos.

## 4. Monitoreo y mejora continua

Se vincularían la sesión, el turno, la consulta y la versión del lote para localizar el origen de un fallo sin copiar la conversación completa en los registros de diagnóstico.

| Qué se vigilaría | Cómo se actuaría |
| --- | --- |
| Disponibilidad, tiempos de respuesta y errores por servicio | Se alertaría al responsable del componente y se rastrearía el turno afectado. Si el fallo coincide con una nueva versión, se evaluaría su reversión. |
| Antigüedad del lote y cambios en las puntuaciones | Se revisaría la carga antes de reutilizar datos vencidos. Se suspendería la priorización si el lote pierde vigencia. |
| Calidad del modelo cuando se conozcan los resultados | Se revisaría el F1, que combina precisión y sensibilidad. Si baja, se comprobaría si cambiaron los datos o la definición de aceptación antes de reentrenar. |
| Respuestas y traslados | Se revisarían con supervisores la claridad, la fidelidad a los datos, el consentimiento y la recepción. Los errores se incorporarían a las pruebas de la siguiente versión. |

**Antes del piloto** se debe acordar qué fuente confirma la elegibilidad, cómo se recibe el caso en gestión y qué evidencia acredita el consentimiento. También quedan por definir los responsables de alertas, los límites de operación y los plazos de conservación y recuperación de datos.
