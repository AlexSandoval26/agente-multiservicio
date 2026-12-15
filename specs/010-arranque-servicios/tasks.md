# Tareas · Feature 010

- Documentos · [Especificación](spec.md) y [plan aprobado](plan.md).

## Trabajo

- [x] T01 · R01, R03 · Crear los Dockerfiles y configurar la red, los directorios persistentes y el arranque con Compose.
- [x] T02 · R02, R03 · Implementar el script Bash y el control de procesos.
- [x] T03 · R01–R03 · Verificar el arranque de extremo a extremo con Bash y Compose.
- [ ] T05 · R04 · Probar el túnel en una instancia EC2.
- [x] T04 · R01–R04 · Documentar las dos opciones, la ejecución en EC2 y la evidencia.

## Evidencia

- T01 y T03 · R01 y R03 · `docker compose config --quiet` y `docker compose build` pasaron. Gradio consultó por MCP y, tras recrear los dos contenedores, recuperó la sesión y volvió a consultar el lote. [Ejecución en Docker](../../reports/010-arranque-servicios/docker.lRjhue/validacion.txt).
- T02 y T03 · R02 y R03 · `bash -n iniciar-servicios.sh` pasó. Se verificaron el arranque conjunto e individual, Gradio, las consultas MCP, la sesión tras reiniciar, la parada por señales y el rechazo de una ruta SQLite ausente. [Ejecución local](../../reports/010-arranque-servicios/verificacion.5ZznmL/validacion.txt).
- T03 · R01–R03 · Pasaron 6 pruebas de MCP, 14 de conversación y 17 de evaluación. Se verificó la aceptación de la dirección interna de Compose y el rechazo de otros hosts.
- T05 · R04 · `ss` confirmó que ambos procesos Bash escuchan en localhost. `ssh -G` confirmó el reenvío local documentado. El túnel queda por probar con una instancia disponible.
- T04 · R01–R04 · [Comandos para operar la demo](../../README.md#abrir-los-microservicios-con-docker-o-bash).

## Reproducción

Desde la raíz, crear un directorio de prueba y generar una publicación con datos ficticios. Iniciar el script en esa terminal.

```bash
mkdir -p -m 700 reports/010-arranque-servicios
prueba="$(mktemp -d "$PWD/reports/010-arranque-servicios/prueba.XXXXXX")"
export DEMO_COLLECTIONS_DIR="$prueba/coleccion" DEMO_AGENT_DIR="$prueba/agente"
export COBRANZA_DB="$DEMO_COLLECTIONS_DIR/contexto-verificacion.sqlite"
PYTHONPATH=services/collections-mcp/src uv run --locked --project services/collections-mcp \
  python services/collections-mcp/tests/carga/preparar_demo_contexto.py --contrato-historico
printf '%s\n' "$prueba"
OPENROUTER_API_KEY=prueba-local AGENT_LLM_WORDING=0 bash iniciar-servicios.sh
```

En otra terminal, asignar a `prueba` la ruta que imprimió el bloque anterior. Ejecutar el verificador antes y después de detener con Ctrl+C y arrancar de nuevo con el mismo directorio. La prueba usa la apertura de la sesión y consultas MCP. No necesita llamar a OpenRouter.

```bash
check=services/conversational-agent/tests/conversation/check_startup.py
uv run --locked --project services/conversational-agent python "$check" "$prueba/apertura.json"
# Detener ambos servicios y arrancar de nuevo.
uv run --locked --project services/conversational-agent python "$check" "$prueba/apertura.json" --reinicio
```

Para la validación en Docker, usar los mismos pasos con directorios de prueba nuevos. Crear `$DEMO_AGENT_DIR` antes de arrancar, iniciar con los [comandos de Compose](../../README.md#docker-compose) y recrear con `docker compose down` seguido de `docker compose up --build`. Ejecutar el mismo verificador antes y después.
