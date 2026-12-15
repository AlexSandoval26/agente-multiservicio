# Feature 011 · Guía del repositorio y demo de cobranza

- Estado · Implementada y verificada localmente.
- Componente · Compartido.
- Documentos · [Plan](plan.md) y [tareas y evidencia](tasks.md).

## Objetivo

- Ayudar a quien abre el repositorio a iniciar la demo y encontrar la documentación de cada servicio.
- Dar a la demo de Gradio una identidad visual inspirada en Bancolombia y hacer más visibles sus acciones principales.

## Alcance

- Reorganizar el README y conservar las instrucciones detalladas de experimentación y sus referencias en una guía enlazada.
- Aplicar una paleta amarilla, negra y blanca, con una jerarquía visual clara para el encabezado, la configuración de sesión y la conversación.
- Conservar la ubicación actual de los botones. «Iniciar sesión» va debajo de la modalidad y el ID enmascarado. «Enviar» va debajo del campo de mensaje.
- Usar los componentes y flujos existentes de Gradio. La API, las reglas de cobranza, la persistencia de sesiones y el despliegue quedan fuera del incremento.

## Entradas y salidas

- Entradas · Documentación actual, configuración de la demo, modalidad Reactivo o Proactivo, ID enmascarado y mensajes del chat.
- Salidas · README reorganizado, guía de experimentación y presentación renovada de la demo en `/demo/`.

## Requisitos y aceptación

| ID | Dado | Cuando | Resultado verificable |
| --- | --- | --- | --- |
| R01 | Una persona abre el README | Busca cómo iniciar la demo | Encuentra el propósito, los requisitos, el arranque con Compose o Bash y el enlace a Gradio. |
| R02 | Una persona busca reproducir experimentos o consultar un servicio | Sigue un enlace del README o de una especificación | Llega a las instrucciones correspondientes y conserva acceso a los comandos y referencias existentes. |
| R03 | Una persona abre Gradio en escritorio o móvil | Revisa la configuración y el chat | Identifica el periodo cuando está disponible y distingue las acciones principales. Los botones conservan su posición relativa y sus estados habilitado, deshabilitado y de foco se distinguen visualmente. |
| R04 | Una persona inicia una sesión reactiva o proactiva | Envía mensajes o termina la gestión | Observa los estados correspondientes del chat y puede iniciar otra sesión desde el mismo control. |

## Evaluación

- R01 y R02 · Comprobar rutas, anclas e instrucciones de arranque frente a la [feature 010](../010-arranque-servicios/spec.md). Los informes locales conservan sus requisitos de reproducción.
- R03 · Comprobar la disposición y los estados visuales de los botones en escritorio y móvil.
- R04 · Reutilizar el [recorrido sintético integrado de la 008](../../services/conversational-agent/tests/conversation/check_demo.py) para verificar apertura, envío, cierre y nueva sesión.
