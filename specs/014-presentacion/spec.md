# Feature 014 — Presentación final HTML

- Estado · Aprobada para implementación.
- Componente · Compartido.

## Objetivo

- Presentar en máximo 15 minutos la solución integral de propensión y cobranza.
- Reservar exactamente 5 minutos para explicar a un equipo directivo, sin conocimiento técnico, qué se hizo, por qué se hizo y para qué sirve.
- Mostrar después los detalles importantes de implementación para la sustentación técnica.

## Alcance

- Incluye:
  - Una presentación HTML autónoma y navegable.
  - 14 diapositivas con un bloque directivo de 5 minutos y un bloque técnico de 10 minutos.
  - Dos soluciones complementarias: modelo de propensión y agente conversacional.
  - Arquitectura, datos, preparación, experimentación, variables, evaluación, agente, demo, operación y límites.
  - Los cuatro gráficos existentes, dos capturas de Gradio con datos sintéticos y diagramas en HTML.
  - Flujos proactivo y reactivo, decisiones del agente y límites del traslado.
  - Desarrollo asistido por Codex, revisión humana y evidencia de un cambio de diseño.
- Fuera de alcance:
  - Despliegue productivo.
  - Calificación externa de enero.
  - Datos personales, credenciales o recursos externos.
  - Entrega del HTML junto con la prueba.

## Entradas y salidas

- Entradas:
  - `docs/product.md`, `docs/tech.md`, `docs/process.md` y `README.md`.
  - Especificaciones, tareas, código y evidencia de las features 001–013.
  - `docs/figuras/algoritmos.png`, `variables.png`, `propension.png` y `casos.png`.
- Salidas:
  - Generador versionado en `specs/014-presentacion/generar.py`.
  - HTML final versionado en `docs/presentacion.html`.
  - Verificaciones versionadas para contenido y renderización.

## Requisitos y aceptación

| ID | Dado | Cuando | Evidencia verificable |
| --- | --- | --- | --- |
| R01 | Una sesión de sustentación | Se abre la presentación | Hay 14 diapositivas y el tiempo planificado suma 900 segundos. |
| R02 | Un equipo directivo sin conocimiento técnico | Se presenta el bloque inicial | Cinco minutos explican las dos soluciones con qué se hizo, por qué y para qué sirve. |
| R03 | Una solicitud de aprobación | Se muestran resultados | El modelo y el agente se presentan por separado y como solución integrada, sin prometer pago ni elegibilidad. |
| R04 | Un lector técnico | Se recorre el bloque técnico | Se explican arquitectura, datos, preparación, experimentación, variables, evaluación, agente, demo y operación. |
| R05 | Una cifra o resultado | Se muestra en la presentación | Coincide con la evidencia del repositorio y se distingue selección, evaluación posterior, simulación y pendiente. |
| R06 | Una presentación local | Se abre el HTML | No necesita red, datos personales ni credenciales; los gráficos quedan incrustados. |
| R07 | Una verificación de la feature | Se ejecuta el generador y el verificador | Se confirma duración, navegación, gráficos, contenido requerido y ausencia de recursos externos. |

## Evaluación

- Duración: 900 segundos totales; 300 segundos directivos y 600 técnicos.
- Contenido: 14 diapositivas, cinco del bloque directivo y nueve del bloque técnico.
- Evidencia: cifras conciliadas con las figuras existentes y las tareas del repositorio.
- Navegación: flechas, Espacio, Inicio, Fin y temporizador visible.
- Entrega: el HTML final queda local y fuera de Git.

## Preguntas pendientes

- Ninguna para iniciar la implementación.

