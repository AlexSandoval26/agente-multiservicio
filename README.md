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
- Feature activa: [001 — Datos y etiqueta de aceptación](specs/001-datos-etiqueta/spec.md), en borrador y pendiente de recibir los datos.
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
- Revisar los datos antes de concretar el plan técnico del primer incremento.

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
