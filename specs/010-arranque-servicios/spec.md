# Feature 010 · Arranque de los servicios de cobranza

- Estado · Implementada y verificada en Linux. Prueba en EC2 pendiente.
- Componente · Sistema agéntico.
- Documentos · [Plan](plan.md) y [tareas](tasks.md).

## Objetivo

- Permitir que un operador abra la demo integrada con un solo comando en Linux o en una instancia EC2 existente.

## Alcance

- Ejecutar `collections-mcp` y `conversational-agent` juntos o por separado con Docker Compose o Bash.
- Reutilizar la publicación SQLite y guardar las sesiones en el sistema de archivos del operador.
- Mantener `propensity` como proceso por lotes. El aprovisionamiento de EC2 y la evaluación de modelos quedan fuera del incremento.

## Entradas y salidas

- Entradas · Repositorio, publicación SQLite de cobranza, configuración de OpenRouter y Docker Compose o `uv`.
- Salidas · Gradio disponible en el puerto 8010, comunicación interna con MCP y estado persistente en SQLite.

## Requisitos y aceptación

| ID | Dado | Cuando | Resultado verificable |
| --- | --- | --- | --- |
| R01 | Docker Compose y las entradas de la demo | Se ejecuta el comando de Compose | Gradio abre y el agente consulta el MCP de la red de Compose. MCP también puede arrancar por separado. |
| R02 | Linux con `uv` y las entradas de la demo | Se ejecuta el script Bash | Los servicios seleccionados arrancan en primer plano. Ctrl+C detiene los procesos del script. |
| R03 | Una publicación y una sesión existentes | Se reinician los servicios | Se puede consultar la misma publicación y recuperar la misma sesión. La clave de OpenRouter se suministra en la ejecución. |
| R04 | Una instancia EC2 con acceso SSH | El operador inicia la demo y abre un túnel | Gradio se puede alcanzar por el túnel. El arranque mantiene los puertos de la demo restringidos. |

## Evaluación

- Reutilizar los datos ficticios de la 008 con el contrato de publicación histórica y sin elegibilidad simulada. Abrir Gradio, crear una apertura proactiva mediante la API y repetirla tras reiniciar para verificar la sesión.
