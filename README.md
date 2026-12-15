# Propensión y cobranza

El proyecto combina un modelo de propensión y un agente conversacional para apoyar la gestión de cobranza. El modelo estima la aceptación de opciones de pago por obligación para el mes siguiente. La demo usa los scores y el contexto de la publicación histórica a través de MCP.

## Por dónde empezar

- [Abrir la demo con Docker Compose o Bash](#abrir-los-microservicios-con-docker-o-bash).
- [Recorrer la conversación en Gradio](specs/008-agente-conversacional/tasks.md#abrir-la-demo-en-gradio).
- [Consultar obligaciones y scores por HTTP o MCP](#consultar-obligaciones-y-scores-en-local).
- [Reproducir experimentos con MLflow](docs/experimentacion.md#revisar-resultados-en-mlflow).

## Abrir los microservicios con Docker o Bash

Desde la raíz del repositorio, prepara una copia escribible de la publicación `reports/008-agente-conversacional/contexto-verificacion.sqlite`. Si falta, sigue los [pasos para publicar el contexto](specs/008-agente-conversacional/tasks.md#verificar-la-consulta-histórica). Crea `services/conversational-agent/.env` a partir de [`.env.example`](services/conversational-agent/.env.example) y configura allí `OPENROUTER_API_KEY`.

### Docker Compose

Con Docker y Compose instalados, ejecuta lo siguiente con la cuenta que posee la publicación SQLite.

```bash
mkdir -p -m 700 reports/010-arranque-servicios
export DEMO_UID="$(id -u)" DEMO_GID="$(id -g)"
docker compose up --build
```

- Abre [Gradio](http://127.0.0.1:8010/demo/). MCP escucha dentro de la red de Compose.
- Para arrancar solo las consultas, usa `docker compose up --build collections-mcp`. Con MCP en ejecución, puedes arrancar solo el agente con `docker compose up --build --no-deps conversational-agent`.
- Detén con Ctrl+C y retira los contenedores con `docker compose down`. La publicación, el registro de MCP y las sesiones quedan en sus directorios locales. Puedes definir `DEMO_COLLECTIONS_DIR` y `DEMO_AGENT_DIR` para usar otros directorios existentes y escribibles. La publicación se llama `contexto-verificacion.sqlite` dentro del primero.

### Bash en Linux y EC2

Con [`uv`](https://docs.astral.sh/uv/getting-started/installation/) y `curl` disponibles, ejecuta `bash iniciar-servicios.sh`. Para iniciar cada servicio en su propia terminal, usa `bash iniciar-servicios.sh mcp` y `bash iniciar-servicios.sh agente`. Detén con Ctrl+C. El script acepta `DEMO_COLLECTIONS_DIR` y `DEMO_AGENT_DIR` y conserva los mismos directorios por defecto que Compose.

En una EC2 existente, deja el repositorio, la copia de la publicación y la configuración de OpenRouter en la instancia. Desde tu equipo, abre una sesión SSH con reenvío del puerto 8010. Sustituye la ruta de la llave, el usuario de la AMI y el host. En el grupo de seguridad, permite SSH desde tu IP. [Conexión SSH a EC2](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/connect-linux-inst-ssh.html).

```bash
ssh -i ~/.ssh/demo-ec2.pem -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:8010:127.0.0.1:8010 usuario@host-ec2
```

En esa sesión, ejecuta `bash iniciar-servicios.sh` desde el repositorio y abre [Gradio](http://127.0.0.1:8010/demo/) en tu equipo. Ambos procesos escuchan en el localhost de EC2.

[Especificación de arranque y verificaciones](specs/010-arranque-servicios/tasks.md).

## Consultar obligaciones y scores en local

El [servicio de consultas](services/collections-mcp/src/app.py) expone FastAPI y MCP en el mismo proceso. Desde la raíz del repositorio, instalar el entorno e importar la entrega v1. Se necesitan los archivos locales de la 005 y las fuentes de enero y diciembre. La importación comprueba las huellas y reutiliza una carga idéntica.

```zsh
uv sync --locked --project services/collections-mcp
uv run --locked --project services/collections-mcp python services/collections-mcp/src/importar.py --periodo 2024-01
```

Desde la terminal de Linux (zsh), iniciar el servidor en localhost. Detenerlo con Ctrl+C.

```zsh
uv run --locked --project services/collections-mcp uvicorn app:app --app-dir services/collections-mcp/src --host 127.0.0.1 --port 8000 --no-access-log
```

- Listar con `GET /clientes/{cliente}/obligaciones`. Cada elemento devuelve `numero`, producto, mes de observación y un `obligacion_id` que distingue incluso dos registros con el mismo número.
- Consultar con `GET /obligaciones/{obligacion_id}/propension` usando el identificador tal como lo devolvió el listado.
- Si se conoce el número actual, usar `GET /obligaciones/por-numero-actual/{numero}/propension`. Para el original, usar `GET /obligaciones/por-numero-original/{numero}/propension`. Enviar el número como texto, incluidos sus ceros iniciales.
- Ambas búsquedas consultan el último lote. Una coincidencia devuelve el score (200), ninguna devuelve `sin_score_para_el_periodo` (404) y varias devuelven `obligacion_ambigua` (409) con las candidatas. Cada candidata incluye cliente, original, actual y la referencia para la consulta exacta.
- Conectar el cliente MCP a `http://127.0.0.1:8000/mcp`. Usar `listar_obligaciones(cliente)` y `consultar_propension(obligacion_id)`. Las herramientas por número son `consultar_propension_por_numero_actual(numero)` y `consultar_propension_por_numero_original(numero)`.
- El servicio confía en el acceso de red. Cualquier consumidor que pueda alcanzarlo puede consultar cualquier cliente. El arranque local escucha en `127.0.0.1`. La restricción de acceso de un futuro despliegue corresponde a la infraestructura.
- Cada respuesta incluye `consulta`, el identificador para reconstruirla. Consultar por identificador o filtrar por fecha UTC, operación y estado. En HTTP el estado corresponde al código numérico y en MCP admite `exito` o `error`.
- SQLite y el registro técnico de contingencia quedan en `reports/007-consultas/`. Se pueden configurar con `COBRANZA_DB` y `COBRANZA_LOG`. El historial es de uso local del operador.

```zsh
uv run --locked --project services/collections-mcp python services/collections-mcp/src/historial.py --id ID_DE_CONSULTA
uv run --locked --project services/collections-mcp python services/collections-mcp/src/historial.py --operacion consultar_propension --estado 404
```

[Requisitos y evidencia de validación](specs/007-consulta-obligaciones-propension/tasks.md).

## Servicios

| Servicio | Función | Código y pruebas |
| --- | --- | --- |
| Propensión | Prepara datos, entrena y evalúa modelos, y genera scores por obligación. | [Código](services/propensity/src/) · [Pruebas](services/propensity/tests/) |
| Consultas MCP | Publica lotes y sirve el contexto y los scores mediante FastAPI y MCP. | [Código](services/collections-mcp/src/) · [Pruebas](services/collections-mcp/tests/) |
| Agente conversacional | Recibe mensajes en la API o en Gradio y usa MCP para consultar los hechos del lote. | [Código](services/conversational-agent/src/) · [Pruebas](services/conversational-agent/tests/) |

## Documentación

- [Producto y reglas](docs/product.md) · [Diseño técnico](docs/tech.md) · [Proceso y resultados](docs/process.md).
- [Presentación final HTML](docs/presentacion.html) · [Informe técnico](docs/informe-tecnico.md).
- [Guía de experimentación](docs/experimentacion.md) · [Recomendaciones y predicción de enero](docs/recomendaciones.md).
- [Evaluación del agente con OpenRouter](specs/008-agente-conversacional/tasks.md#comparar-modelos-de-openrouter) · [Resultados de la evaluación histórica](specs/009-cierre-evaluacion-agente/tasks.md).
- [Instrucciones del repositorio](AGENTS.md) · [Plantillas de especificación](specs/templates/).
