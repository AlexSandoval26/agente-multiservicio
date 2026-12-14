# Tareas — Feature 007

## Trabajo y evidencia

| Tarea | Requisitos | Verificación realizada |
| --- | --- | --- |
| T01 · Publicar la entrega v1 y enriquecer producto | R01–R02 | Importación y repetición devuelven el lote 1. El verificador contrasta cada clave, score y clase con el CSV v1. 112.549 filas conciliadas, 112.354 con producto y 195 sin producto. |
| T02 · Resolver las consultas de clientes y obligaciones | R03–R06 | Casos sintéticos de dos tarjetas, producto desconocido, lista vacía, score ausente del nuevo lote, dos clientes distintos y falta de lote. Descubrimiento de cuatro herramientas con el cliente oficial MCP. |
| T03 · Registrar y reconstruir los resultados | R07–R08 | Conciliación del historial por identificador, operación y estado con las respuestas originales, incluso después de publicar febrero. Fallo de SQLite recuperable desde el registro técnico. |
| T04 · Verificar la ejecución local | R03–R08 | Prueba sobre TCP con Uvicorn en localhost. Se lista por HTTP y se consulta por MCP la referencia obtenida. Se comprueban los dos registros. |

### T05 · R09 · Consulta por número

Las pruebas de interfaces verificaron acierto, ausencia y ambigüedad tanto por número original como actual en HTTP y MCP. Verificaron también la distinción entre `01` y `1`, los identificadores de las candidatas y la reconstrucción del historial después de cambiar el lote.

## Reproducción

Desde la raíz, preparar el servicio y publicar enero mediante los [comandos de ejecución](../../README.md#consultar-obligaciones-y-scores-en-local). Después ejecutar:

```bash
uv run --locked --project services/collections-mcp python services/collections-mcp/tests/carga/verificar_enero.py
uv run --locked --project services/collections-mcp pytest -q services/collections-mcp/tests
```

- [Carga y validación transaccional](../../services/collections-mcp/tests/carga/test_publicacion.py). Verifica también reintento, manifiesto alterado y reversión de una carga fallida.
- [Consultas e historial](../../services/collections-mcp/tests/consultas/test_interfaces.py) y [recorrido en localhost](../../services/collections-mcp/tests/consultas/test_localhost.py). Cuatro pruebas superadas en total, incluida la regresión de número repetido y la lectura del historial anterior. Pydantic emitió un aviso de obsolescencia al cargar las dependencias.

## Cierre

La entrega cubre la consulta local y su historial. El acceso local se limita a localhost. La red del futuro despliegue definirá los consumidores habilitados. La base individual y los registros generados quedan fuera de Git.
