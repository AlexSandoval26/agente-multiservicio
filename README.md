# Propensión y sistema agéntico de cobranza

- Predecir aceptación de opciones de pago por obligación durante el mes siguiente.
- Integrar el resultado con un agente conversacional y herramientas MCP para clientes en mora.
- Evaluar el modelo con F1; valor mínimo pendiente.
- Definir la métrica principal del agente.

## Forma de trabajo

- SDD incremental con revisión del usuario antes de aplicar cambios.
- Codex y VS Code.
- GPT-6.1 Sol en nivel High, según la configuración indicada por el usuario.
- Linux como entorno de desarrollo.
- uv para gestionar dependencias y fijar versiones de los componentes Python.
- EDA: Python, Pandas, openpyxl y Plotly; herramientas de los demás componentes pendientes.
- [001 — EDA](specs/001-datos-etiqueta/spec.md) ejecutado. Pendiente acordar la etiqueta y el corte temporal.
- Sin framework SDD instalado.
- Instrucciones para Codex: [AGENTS.md](AGENTS.md).

## Documentos

- [Producto](docs/product.md): objetivo, alcance y reglas.
- [Diseño técnico](docs/tech.md): servicios, integraciones, versiones y monitoreo.
- [Proceso y resultados](docs/process.md): recorrido e informe final, máximo 15 páginas de texto.

## Recepción de datos

- Copiar los archivos suministrados y su diccionario, si está disponible, en `data/raw/`.
- Conservar los originales sin modificarlos.
- `data/` queda fuera del control de versiones, salvo `data/raw/.gitkeep`.
- No incluir credenciales ni información personal en código, documentación o archivos versionados.
- Alcance, preparación del entorno y ejecución: [plan del EDA](specs/001-datos-etiqueta/plan.md).

## EDA local

- Desde la raíz, después de preparar el entorno según el plan:

```bash
uv run --locked --project services/propensity python services/propensity/src/eda.py --check-env
uv run --locked --project services/propensity python services/propensity/src/eda.py --inventory
uv run --locked --project services/propensity python services/propensity/src/eda.py --quality
uv run --locked --project services/propensity python services/propensity/src/eda.py --distributions
uv run --locked --project services/propensity python services/propensity/src/eda.py --findings
uv run --locked --project services/propensity pytest services/propensity/tests -q
```

- Entorno y pruebas usan datos sintéticos; el EDA revisa fuentes sin modificarlas.
- Pruebas por componente en subcarpetas de `services/propensity/tests/`.
- Revisar primero [hallazgos](data/eda/findings.md) y luego [distribuciones](data/eda/distributions.html). Ambos archivos se generan localmente.
- Cada fuente se puede desplegar para consultar campos, descripciones, resultados y exclusiones.
- El modo opcional `--render-html` actualiza la vista sin recalcular estadísticas.

## Templates

- Copiar los templates a `specs/<id>-<nombre>/` al iniciar una feature revisada.
- Completar y revisar cada etapa antes de avanzar.
- Las tareas pequeñas pueden referenciar una especificación existente.

1. [spec.md](specs/templates/spec.md): objetivo, alcance y aceptación.
2. [plan.md](specs/templates/plan.md): diseño, herramientas y validación.
3. [tasks.md](specs/templates/tasks.md): tareas y evidencia.

## Microservicios

- Una carpeta por servicio: `services/<nombre>/`.
- Código en `src/`, pruebas en `tests/` y configuración en la raíz de cada servicio.
- Dependencias propias por servicio.
- Instrucciones para ejecución local individual y conjunta.
- Comandos de inicio/parada, puertos y orden de arranque por definir.
- Crear las carpetas durante la implementación de cada feature revisada.

Estructura del servicio Python actual:

```text
services/propensity/
├── src/              # Código del EDA
├── tests/            # Subcarpetas por componente
├── pyproject.toml
├── uv.lock
└── .python-version
```
