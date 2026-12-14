# Feature 007 — Consulta local de obligaciones y propensión

- **Estado** · Completada en su alcance local. [Plan](plan.md) · [Evidencia](tasks.md).
- **Componente** · Servicio de consultas para el agente, previsto en `services/collections-mcp/`.

## Objetivo

Responder dos preguntas durante la atención de un cliente. ¿Qué obligaciones suyas tienen score en el último lote publicado? ¿Qué score recibió una obligación concreta y para qué mes?

Si el cliente pregunta por «mi tarjeta», el agente puede listar sus obligaciones y reconocer el producto observado. Si aparecen dos tarjetas, cada una debe tener una referencia distinta que permita consultar la elegida.

## Alcance

- Un servicio local FastAPI con cuatro operaciones de lectura, expuestas también como herramientas MCP en la misma aplicación. Las consultas comparten lógica y registro.
- Una base SQLite propia del servicio conserva lotes, resultados por obligación e historial de consultas. La importación del lote es una operación local de administración.
- El primer lote corresponde a enero de 2024. Se enriquece al importarlo con el producto de la maestra de cuotas y pagos de diciembre de 2023.
- El incremento termina en la consulta mediante HTTP y MCP. El agente conversacional, la inferencia en línea, saldos, mora, elegibilidad y despliegue remoto quedan para otros incrementos.

## Entradas y salidas

| Operación | Entrada | Salida |
| --- | --- | --- |
| Importar lote | Entrega mensual existente, periodo, versión verificable del modelo y maestra del mes anterior | Lote publicado con una fila por clave de la entrega. La clave conserva cliente, obligación original y obligación actual como texto. |
| `listar_obligaciones` | Identificador del cliente | Periodo del lote y lista de obligaciones. Cada elemento contiene identificador estable, número visible, producto y mes de observación del producto cuando esté disponible. |
| `consultar_propension` | Un único `obligacion_id` | Periodo, score publicado, clasificación y versión del modelo. La referencia también permite consultar directamente una obligación conocida. |
| Consulta por número actual u original | Número como texto y tipo de búsqueda elegido | Score único, ausencia o candidatas con cliente, ambos números y referencia exacta. |

El score corresponde a la etiqueta histórica, que incluye interés. El mes del score y el mes de observación del producto tienen significados distintos. La lista describe la población puntuada en el lote. [Definición del producto](../../docs/product.md)

## Requisitos y aceptación

| ID | Dado | Cuando | Resultado verificable |
| --- | --- | --- | --- |
| R01 | Una entrega identificada | Se importa o se repite la importación | Las claves, scores y clases coinciden con el archivo publicado. Repetir la carga conserva una fila por clave. Una carga fallida conserva el lote activo anterior. |
| R02 | Una obligación del lote | Se busca su producto por cliente y obligación actual en el mes anterior | Una coincidencia válida y única aporta producto y mes de origen. Ante ausencia, ambigüedad o producto vacío, se conserva la obligación con producto desconocido. |
| R03 | Un cliente identificado | Se listan sus obligaciones | Se devuelven todas sus referencias del último lote publicado. Dos obligaciones del mismo producto siguen siendo distinguibles. Un cliente sin filas en ese lote obtiene una lista vacía con el periodo. |
| R04 | Una referencia concreta | Se consulta su score | Se devuelve el resultado del último lote publicado. Si la obligación solo aparece en un lote anterior, se informa `sin_score_para_el_periodo` y el periodo consultado. |
| R05 | Dos clientes o dos obligaciones con igual número visible | Se consulta por HTTP o MCP desde la red habilitada | Se puede listar cada cliente. El identificador emitido para cada obligación recupera su propio score con un solo argumento. |
| R06 | El servicio carece de lote publicado o falla el almacenamiento | Se intenta consultar | El resultado distingue indisponibilidad de lista vacía o score ausente. HTTP y MCP permiten al consumidor reconocer la causa. |
| R07 | Una consulta HTTP o MCP | Se devuelve la respuesta | Queda un registro con identificador, fecha, interfaz, operación, parámetros consultados mediante referencias protegidas, estado devuelto y resultado de negocio. Se puede reconstruir la respuesta usando el lote servido. Si SQLite falla, el error se registra en el log técnico. |
| R08 | Llamadas registradas | El operador consulta el historial local | Puede buscar una llamada por identificador o filtrar por fecha, operación y estado. Puede distinguir qué cliente y obligación se consultaron mediante referencias protegidas, y qué lista, score o error se devolvió. |
| R09 | Número actual u original | Se busca en el último lote por HTTP o MCP | La operación distingue cero, una y múltiples coincidencias. Un resultado ambiguo permite identificar cada candidata y queda registrado. |

## Evaluación

- **Referencia de datos** · Conciliar el lote con la [entrega de enero seleccionada](../005-optimizacion-seleccion-modelo/tasks.md). Reproducir el cruce con las [reglas históricas](../../services/propensity/src/preparation/remaining.py) y reportar cobertura de producto y claves ambiguas. La cobertura es descriptiva.
- **Casos sintéticos** · Cliente con dos tarjetas, producto desconocido, obligación de otro cliente, cliente ausente, obligación presente solo en el mes anterior y servicio sin lote disponible.
- **Evidencia de aceptación** · Verificar los casos por HTTP y con un cliente MCP local. Conciliar cada llamada con su registro, probar el reintento de importación y conservar evidencia agregada por requisito. Las pruebas conversacionales usarán datos sintéticos.

## Decisiones de la implementación

- Primera publicación con la entrega v1 de enero de 2024.
- El acceso depende de la red del despliegue. El arranque de la demostración se limita a localhost.
- Cuatro operaciones HTTP expuestas mediante `fastapi-mcp` en el mismo proceso.
