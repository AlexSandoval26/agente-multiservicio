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
- Lenguajes, frameworks y herramientas de ejecución pendientes.
- Sin features activas ni framework SDD instalado.
- Instrucciones para Codex: [AGENTS.md](AGENTS.md).

## Documentos

- [Producto](docs/product.md): objetivo, alcance y reglas.
- [Diseño técnico](docs/tech.md): servicios, integraciones, versiones y monitoreo.
- [Proceso y resultados](docs/process.md): recorrido e informe final, máximo 15 páginas de texto.

## Templates

- Copiar los templates a `specs/<id>-<nombre>/` al iniciar una feature revisada.
- Completar y revisar cada etapa antes de avanzar.
- Las tareas pequeñas pueden referenciar una especificación existente.

1. [spec.md](specs/templates/spec.md): objetivo, alcance y aceptación.
2. [plan.md](specs/templates/plan.md): diseño, herramientas y validación.
3. [tasks.md](specs/templates/tasks.md): tareas y evidencia.

## Microservicios

- Una carpeta por servicio: `services/<nombre>/`.
- Código, dependencias, configuración y pruebas propios.
- Instrucciones para ejecución local individual y conjunta.
- Comandos de inicio/parada, puertos y orden de arranque por definir.
- Crear las carpetas durante la implementación de cada feature revisada.
