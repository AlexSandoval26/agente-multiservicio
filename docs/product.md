# Producto y alcance

- Estado del EDA inicial revisable en el informe local. Modelo y agente pendientes.
- Fuente: enunciado y acuerdos con el usuario.

## Primer incremento — EDA

- Explorar estructura, calidad, relaciones, distribuciones, respuesta y cobertura temporal.
- Identificar información disponible y faltante para contextualizar al agente.
- Generar código, tablas, gráficos y hallazgos reproducibles antes de desarrollar modelos y agente.
- Consultar descripciones, resúmenes, exclusiones y gráficos por fuente en secciones plegables.
- [Feature 001](../specs/001-datos-etiqueta/spec.md) ejecutada con limitaciones documentadas.

## Objetivo

- Apoyar la gestión de clientes en mora de Bancolombia.
- Estimar aceptación de opciones de pago.
- Analizar y explicar alternativas elegibles durante la conversación.

## Solución analítica

- Población: obligaciones en mora asignadas a gestión directa o de aliados.
- Unidad prevista: obligación y mes; verificar claves y granularidad con los datos.
- Objetivo: aceptación de alguna opción preaprobada durante el siguiente mes de gestión.
- Objetivo de negocio binario de aceptación. Confirmar cómo interpretar el interés sin aceptación y la oferta desconocida en la etiqueta suministrada.
- Pendiente: construcción temporal y tratamiento de observaciones incompletas.
- Salida: score por obligación y mes, versión del modelo y clasificación con umbral documentado.
- Uso: complementar la priorización por lotes existente y aportar contexto al agente.
- Métrica principal: F1; mínimo y protocolo pendientes.
- Datos: usar exclusivamente la información suministrada para desarrollar el modelo.
- Etapas: preparación, entrenamiento, evaluación e inferencia de un mes no visto.
- MLOps: versionamiento, despliegue continuo y monitoreo.

## Solución agéntica

- Un agente conversacional para consulta, análisis y explicación de alternativas.
- Contexto, score y propuestas accesibles mediante herramientas MCP.
- Flujos proactivos y reactivos; manejar rechazos y escalamiento humano.
- Validar elegibilidad y cálculos con herramientas deterministas.
- El score de aceptación no acredita elegibilidad ni equivale a probabilidad de pago.
- El enunciado solicita agentes coordinados; acordamos comenzar con uno para simplificar.
- Revisar la cobertura del requisito multiagente antes de entregar.
- Las herramientas MCP no se contarán como agentes.

## Reglas mínimas

- Ofrecer únicamente alternativas elegibles.
- Máximo tres opciones preaprobadas por obligación y mes.
- Tras aplicar una opción, esperar tres o cuatro meses según su tipo.
- Pendiente: mapa exacto de plazos por opción.
- Acuerdos: compromiso de pago dentro de los cinco días posteriores al contacto.
- Considerar perfil, estado de la obligación y restricciones.
- Recurrencia de acuerdos: condicionada a no haber aceptado una opción y a las restricciones aplicables.
- Pendiente: alcance y vigencia de esa condición.
- Distinguir aceptación, aplicación y cumplimiento.
- Ante información crítica incompleta, evitar ofertas no verificadas y escalar cuando corresponda.

## Entrega y evaluación

- Modelo E2E preparado para producción.
- Prototipo agéntico funcional integrado con resultados analíticos.
- Pruebas del agente: perfiles y conversaciones sintéticos identificados, sin información personal real.
- Producción del agente: proponer mecanismos sin implementarlos.
- Evaluar agente y flujo E2E: funcionamiento, integración, seguridad, robustez y calidad.
- Pendientes: métrica principal del agente y umbrales.
- Pendientes: fecha, plataforma, canal y alcance del despliegue demostrable del modelo.
