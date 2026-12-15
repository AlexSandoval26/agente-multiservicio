# Plan · Feature 011

- Estado · Aprobado.
- Documentos · [Especificación](spec.md) y [tareas](tasks.md).

## Diseño

- Priorizar en el README el propósito del proyecto, los arranques con Compose y Bash y los puntos de entrada de cada servicio.
- Trasladar a `docs/experimentacion.md` los comandos y referencias para reproducir los experimentos de propensión. Actualizar las rutas y anclas internas afectadas.
- Aplicar estilos locales a los componentes existentes de Gradio. Mantener la posición de «Iniciar sesión» y «Enviar» y destacar los estados activo, desactivado y de foco.
- Conservar las rutas de la API y los eventos de Gradio que usan los recorridos sintéticos. Usar las dependencias bloqueadas del servicio.

## Ejecución local

- Abrir la demo con [Bash o Docker Compose](../../README.md#abrir-los-microservicios-con-docker-o-bash).
- Ejecutar las pruebas de integración con una publicación sintética y bases SQLite temporales.

## Validación

- R01 y R02 · Verificar enlaces, anclas y comandos conservados. Comprobar los pasos de arranque frente a la configuración existente.
- R03 · Comprobar en navegador la disposición y el foco de teclado en escritorio y móvil.
- R04 · Ejecutar el verificador de conversación de la 008 y las pruebas del agente. Confirmar apertura, envío, cierre y nueva sesión.
