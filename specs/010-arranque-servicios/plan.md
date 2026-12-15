# Plan · Feature 010

- Estado · Aprobado.
- Documentos · [Especificación](spec.md) y [tareas](tasks.md).

## Diseño

- Añadir un `Dockerfile` y un archivo de exclusiones a cada servicio. Construir con Python 3.12 y los bloqueos actuales de `uv`.
- Usar Compose para conectar el agente al MCP y esperar a que este responda. Publicar Gradio en el puerto 8010 de la interfaz local.
- Añadir un script Bash que ejecute los mismos puntos de entrada. Escuchar en localhost en los puertos 8010 y 8011, arrancar MCP primero en el modo conjunto y detener los procesos al salir.
- Conservar la base de cobranza y el registro de consultas en un directorio del operador. Guardar las sesiones del agente en un directorio persistente aparte.

## Ejecución

- Docker Compose · `docker compose up --build`. Usar el nombre del servicio cuando se requiera un arranque individual.
- Bash · `bash iniciar-servicios.sh` o el mismo script con `mcp` o `agente`. El agente individual usa un MCP ya disponible.
- EC2 · Ejecutar el script con una cuenta de la instancia y abrir un túnel SSH para el puerto 8010. Registrar los pasos en el README.

## Validación

- R01 · Validar la configuración de Compose y ejecutar la prueba de integración con contenedores.
- R02 · Validar la sintaxis de Bash, ejecutar el arranque conjunto e individual y comprobar la parada.
- R03 · Usar el lote sintético de la 008 y comprobar la apertura de Gradio, la consulta vía MCP y la repetición de una apertura tras reiniciar. Revisar que el contexto de construcción excluya credenciales y datos.
- R04 · Verificar las interfaces de escucha y revisar las instrucciones del túnel contra la documentación de EC2.
