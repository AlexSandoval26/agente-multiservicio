# Plan — Feature 007

**Estado** · Aprobado y ejecutado. [Evidencia](tasks.md). [Especificación y requisitos](spec.md).

## Diseño propuesto

- Implementar un servicio en `services/collections-mcp/`. Un comando importa el lote y un proceso FastAPI atiende HTTP y MCP sobre la misma base SQLite.
- Para enero de 2024, usar la entrega v1 de la 005. Verificar el CSV contra la huella SHA-256, versión y recuentos de su manifiesto. Conciliar sus claves con la población de enero para validar el periodo.
- Leer los tres componentes de la clave como texto. Cruzar producto por cliente, obligación actual y mes anterior, siguiendo las [reglas históricas](../../services/propensity/src/preparation/remaining.py). Conservar la fila si el producto falta o el cruce es ambiguo.
- Guardar lote, scores y consultas en tres tablas. Identificar la publicación por periodo y huellas de las fuentes, incluida la maestra. Validar y publicar en una transacción. Un reintento idéntico reutiliza el lote. Importar un mes anterior no desplaza al más reciente.
- Listar con `GET /clientes/{cliente}/obligaciones`. Consultar mediante `GET /obligaciones/{obligacion_id}/propension`. El identificador estable representa la clave completa.
- Registrar las cuatro operaciones de consulta descritas en el README. Montar MCP en `/mcp` y exponer solo esas operaciones. La importación se ejecuta por línea de comandos.
- Ejecutar en localhost. En un eventual despliegue, el entorno limitará quién puede alcanzar el servicio.

## Tecnologías y dependencias

- Usar Python 3.12, SQLite de la biblioteca estándar, FastAPI, Uvicorn y el adaptador `fastapi-mcp`. Fijar versiones compatibles con `uv` y conservar el bloqueo en la raíz del servicio.
- Mantener los comandos en `src/`, agrupar la importación y las consultas por función y reflejar esas carpetas en `tests/`.

## Ejecución local

Comandos previstos desde la raíz. Las rutas de las fuentes, la base SQLite y el acceso de demostración se configurarán localmente.

1. Preparar el entorno con `uv sync --locked --project services/collections-mcp`.
2. Publicar la entrega con `uv run --locked --project services/collections-mcp python services/collections-mcp/src/importar.py --periodo 2024-01`.
3. Iniciar ambas interfaces con `uv run --locked --project services/collections-mcp uvicorn app:app --app-dir services/collections-mcp/src --host 127.0.0.1 --port 8000`. Detener con Ctrl+C.

El proceso puede arrancar antes de la primera importación. La entrega existente permite operar aunque MLflow y el entrenamiento estén detenidos.

## Validación

| Requisito | Prueba y evidencia prevista |
| --- | --- |
| R01 | Conciliar claves, scores y clases contra el CSV v1. Repetir la carga, rechazar una entrega alterada y verificar que una carga interrumpida conserva la publicación anterior. |
| R02 | Reproducir la cobertura de producto de enero. Con datos sintéticos probar clave ambigua, producto vacío, ausencia y coincidencia en un mes incorrecto. |
| R03–R04 | Listar dos tarjetas del mismo cliente y consultar cada referencia. Cambiar el lote activo y verificar lista vacía o `sin_score_para_el_periodo` según la operación. |
| R05 | Descubrir las herramientas MCP, listar dos clientes y consultar usando únicamente la referencia pública. Verificar la resolución de dos obligaciones con el mismo número. |
| R06–R07 | Simular falta de lote y base indisponible. Conciliar una entrada de auditoría por llamada HTTP o MCP y comprobar el registro técnico cuando SQLite falle. Comprobar ausencia de secretos e identificadores personales en logs, incluidos los de acceso HTTP. |
| R08 | Ejecutar consultas sintéticas por HTTP y MCP, consultar el historial por identificador y por filtros y cotejar cada registro con la solicitud y la respuesta capturadas. Incluir lista vacía, score encontrado, referencia ausente, acceso denegado y fallo técnico. |

Usar clientes sintéticos para probar las consultas. Conservar pruebas y evidencia agregada por requisito. Documentar el contrato y los comandos en el repositorio al cerrar el incremento.

### Ampliación por número · R09

Buscar por igualdad de texto mediante índices SQLite de lote y número. Contrastar por HTTP y MCP las tres cardinalidades para ambos tipos de número y reconstruir desde el historial las candidatas devueltas.

## Operación

- Una consulta exitosa registra operación, hora, resultado, lote y referencia interna cuando corresponda. La respuesta se entrega después de confirmar la escritura. Los parámetros de consulta se registran mediante HMAC.
- Una lista vacía es una respuesta correcta. Para una referencia ausente, HTTP devuelve 404 y el código de dominio. La falta de lote y la indisponibilidad de SQLite producen 503 con causas distinguibles. MCP debe conservar causas reconocibles por el agente.
- Conservar las publicaciones anteriores. Ante un fallo de importación, verificar la publicación que sigue activa antes de reintentar.

### Historial local de consultas

- Registrar una fila por llamada de negocio con fecha, identificador, interfaz, operación y referencias protegidas de los parámetros solicitados. Incluir la referencia de obligación únicamente cuando se recibió. Excluir rutas con identificadores personales de los logs técnicos.
- Conservar el estado que recibió el consumidor: código HTTP para la API, o éxito/error de la herramienta para MCP. Guardar además el desenlace de negocio y el identificador del lote servido cuando exista.
- Para un score, enlazar la fila inmutable del lote que contiene periodo, score, clase y versión. Para un listado, conservar las referencias devueltas en orden, incluida la lista vacía. Para un fallo, registrar el código comunicado. Una publicación posterior debe permitir seguir reconstruyendo la respuesta original.
- Ofrecer un comando local de historial con búsqueda por identificador y filtros de fecha, operación y estado. Incluir los fallos registrados en el log técnico cuando SQLite estuvo indisponible y conciliar por identificador de llamada.

## Decisiones aprobadas

- Publicar primero v1 por su trazabilidad y evaluación independiente. Esta decisión selecciona una entrega de demostración.
- Ejecutar en localhost. En un eventual despliegue, el entorno limitará quién puede alcanzar el servicio.
