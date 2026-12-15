# Producto y alcance

[EDA](../specs/001-datos-etiqueta/spec.md), [preparación y validación estadística](../specs/002-preparacion-datos/spec.md) completados. [Experimentación reproducible](../specs/003-componentes-experimentacion/spec.md) cerrada en su alcance técnico. [Ingeniería de variables](../specs/004-ingenieria-variables/spec.md) cerrada con [auditoría de negocio](../specs/004-ingenieria-variables/tasks.md#cierre-de-la-feature-004). EXP-125 es candidata para la etiqueta suministrada, que incluye interés. La [005](../specs/005-optimizacion-seleccion-modelo/spec.md) compara tres algoritmos y confirma la selección en noviembre. La coherencia con aceptación, pagos y mora condiciona la recomendación. La [versión 1](../specs/005-optimizacion-seleccion-modelo/tasks.md#cierre-de-la-005) quedó congelada y evaluada en diciembre. Se generaron dos entregas de enero. V2 conserva la receta y el umbral de v1 y reajusta el modelo con agosto–diciembre. Solo v1 cuenta con prueba local independiente. Calificación externa y agente pendientes.

## Objetivo

- Apoyar la gestión de clientes en mora de Bancolombia.
- Estimar aceptación de opciones de pago.
- Analizar y explicar alternativas elegibles durante la conversación.

## Solución analítica

- Población: obligaciones en mora asignadas a gestión directa o de aliados.
- Unidad técnica de los experimentos por cliente, obligación original, obligación actual y mes. Confirmar la unidad de negocio antes de consolidar.
- Objetivo: aceptación de alguna opción preaprobada durante el siguiente mes de gestión.
- Objetivo de negocio binario de aceptación. Confirmar cómo interpretar el interés sin aceptación y la oferta desconocida en la etiqueta suministrada.
- Se conserva la etiqueta histórica y se versionan cuatro particiones temporales. Enero de 2024 queda reservado para inferencia sin etiqueta.
- Las recetas comparten una [selección en memoria](experimentacion.md#seleccionar-la-población-en-memoria) reproducible. Cambiar muestras o pliegues conserva la versión de datos. La validación interna es opcional y se limita al entrenamiento.
- Se conservan las obligaciones sin historial. Queda pendiente confirmar la disponibilidad efectiva de datos y etiquetas al corte.
- Antes de entrenar, evaluar variación mensual, estabilidad, asociación con la etiqueta y redundancia de las variables. Reservar diciembre para evaluación final.
- Salida: score por obligación y mes, versión del modelo y clasificación con umbral documentado.
- Uso: complementar la priorización por lotes existente y aportar contexto al agente.
- Métrica principal de los experimentos: F1 de la clase 1. **Objetivo confirmado de F1 ≥ 0,715 en OOT de enero de 2024**, verificable mediante calificación externa. Noviembre guía la selección y diciembre queda reservado para evaluar el candidato congelado. El [protocolo temporal](../specs/003-componentes-experimentacion/spec.md#protocolo-temporal-propuesto) depende de la disponibilidad al corte.
- La [ronda exploratoria](../specs/003-componentes-experimentacion/spec.md#comparación-de-ocho-recetas) compara ocho recetas sobre una muestra por cliente y noviembre completo. La etiqueta original puede incluir interés sin aceptación y oferta desconocida. La disponibilidad al corte se asume provisionalmente.
- Comparar las [brechas de generalización](experimentacion.md#comparar-brechas-de-generalización) de las recetas en validación externa. La selección del umbral y la comparación usan noviembre. La estimación independiente sigue pendiente.
- Favorecer un conjunto reducido de variables interpretables. Ante resultados equivalentes, preferir históricos estables con cobertura suficiente. [EXP-011](../specs/003-componentes-experimentacion/tasks.md#selección-de-variables-históricas) es la referencia exploratoria.
- El primer incremento de la [004](../specs/004-ingenieria-variables/plan.md) evalúa antigüedad y egresos sobre ingresos, conservando clientes sin perfil. Los atributos sociodemográficos están excluidos de estos ensayos. La publicación al cierre y la unidad monetaria común son supuestos exploratorios.
- El [segundo incremento de la 004](../specs/004-ingenieria-variables/plan.md#incremento-42--comportamiento-histórico-de-pago) compara cobertura de cuota, regularidad, cambios recientes y comportamiento de otras obligaciones. El pago mensual permite contrastar importes, sin acreditar puntualidad ni mora contractual.
- El [tercer incremento](../specs/004-ingenieria-variables/tasks.md#incremento-43--aceptación-previa-y-organización-de-mlflow) separa la aceptación explícita, la exposición y la cantidad de otras obligaciones. El objetivo sigue siendo la etiqueta suministrada. La fecha efectiva de disponibilidad de las respuestas requiere confirmación.
- El [cuarto incremento](../specs/004-ingenieria-variables/plan.md#incremento-44--evaluación-de-variables-restantes) cierra los contrastes de ingeniería de variables con mora, saldos, perfil comercial y financiero, gestión y ofertas previas. Los resultados orientan la selección de una receta parsimoniosa.
- El [mapa de IV](../specs/004-ingenieria-variables/spec.md#incremento-45--mapa-de-iv-y-combinaciones) orienta contrastes de sustitución y adición. La decisión combina aporte al F1 de noviembre, incertidumbre y número de variables.
- Datos: usar exclusivamente la información suministrada para desarrollar el modelo.
- Etapas: preparación, entrenamiento, evaluación e inferencia de un mes no visto.
- MLOps: versionamiento, despliegue continuo y monitoreo.

## Solución agéntica

- La [especificación 008](../specs/008-agente-conversacional/spec.md) está en curso. El primer incremento cubre los casos sintéticos y su validación inicial.
- Definir primero casos JSON sintéticos con recorridos y respuestas esperados para E01–E07. Contrastar después los eventos de ejecución y las respuestas del agente con esos casos.
- Gradio recibe la modalidad y el ID enmascarado. El flujo consulta por ID la publicación de enero de 2024. OpenRouter propone la siguiente acción del turno y LangGraph aplica los controles de negocio y registra la ejecución.
- La [demo de cobranza](../specs/011-readme-y-demo/spec.md) muestra el periodo de consulta, la configuración de sesión y el chat. El [README](../README.md#por-dónde-empezar) enlaza el arranque y la guía de experimentación.
- OpenRouter mediante LiteLLM permitirá configurar y comparar distintos modelos. Se priorizará la exploración de modelos gratuitos y se evaluará su cumplimiento con los mismos escenarios.
- El sistema determina la siguiente mejor acción de cobranza y la comunica o ejecuta según el contexto, la elegibilidad vigente y las reglas de negocio.
- Contexto, score y propuestas accesibles mediante herramientas MCP.
- Flujos proactivos y reactivos; manejar rechazos y escalamiento humano.
- Validar elegibilidad y cálculos con herramientas deterministas.
- El score de aceptación no acredita elegibilidad ni equivale a probabilidad de pago.
- La gestión proactiva compara las obligaciones del cliente y prioriza la de mayor propensión entre las que permiten sondeo. La apertura en Gradio puede iniciar una conversación simulada con datos históricos. Con elegibilidad sin verificar, el sondeo pregunta por una revisión con un gestor. Una revisión solicitada por el gestor devuelve una recomendación interna. El cliente puede iniciar una consulta reactiva aunque la política proactiva se abstenga. [Diseño del flujo](../specs/008-agente-conversacional/flujo-agentico.md#gestión-reactiva-y-proactiva)
- El siguiente incremento propone un agente con nodos de LangGraph y contratos explícitos para clasificar, verificar, decidir y responder. [Flujo de decisión](../specs/008-agente-conversacional/flujo-agentico.md)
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
- La [feature 010](../specs/010-arranque-servicios/spec.md) añade dos formas de abrir el prototipo integrado, con Compose o con Bash en Linux y EC2.
- La [evaluación 009](../specs/009-cierre-evaluacion-agente/spec.md) usa clientes preseleccionados de la publicación histórica enmascarada. Los diálogos y efectos de negocio se simulan y los vínculos a clientes quedan en evidencia local.
- Producción del agente: proponer mecanismos sin implementarlos.
- Evaluar agente y flujo E2E: funcionamiento, integración, seguridad, robustez y calidad.
- Medir casos exitosos sobre el total definido por modelo. Verificar el recorrido, la decisión, los efectos y la respuesta entregada. Informar individualmente las ofertas indebidas.
- Pendiente · Umbral de aceptación operativo del agente.
- Pendientes: fecha, plataforma, canal y alcance del despliegue demostrable del modelo.

## Mejora predictiva · 006

- [Alcance](../specs/006-mejora-predictiva/spec.md) · Diagnosticar errores de v1 y contrastar dinámica de pagos, otras obligaciones, respuesta histórica, interacciones y exposición en dos etapas. Cerrar con una recomendación verificable.
- Mantener la etiqueta suministrada, incluido el interés. La exposición desconocida refleja información incompleta. No permite afirmar que el cliente rechazó una alternativa.
- Noviembre y diciembre ya fueron observados. Los contrastes son retrospectivos. El envío de enero, la sustitución del modelo y el despliegue quedan fuera del incremento.

## Consulta local de obligaciones y propensión · 007

- El agente puede listar las obligaciones puntuadas por cliente y consultar la propensión con un solo identificador de obligación.
- La primera publicación usa enero de 2024 y el producto observado en diciembre de 2023. Una obligación con producto desconocido sigue disponible.
- La respuesta identifica el periodo servido. El operador puede reconstruir una consulta por su identificador. [Contrato y aceptación](../specs/007-consulta-obligaciones-propension/spec.md).

- Si conoce un número actual u original, el agente puede pedir la propensión directamente. Ante varias coincidencias recibe referencias para aclarar cuál desea el cliente.

## Presión financiera y aceptación · 013

- [Alcance experimental](../specs/013-optimizacion-final-propension/spec.md) · Evaluar si un cambio de cuota frente a lo habitual o una carga alta respecto al ingreso estimado aporta información adicional al historial de pagos.
- El 50 % delimita un contraste descriptivo. No determina elegibilidad ni capacidad de pago. La aceptación explícita entre ofertas conocidas y la etiqueta suministrada tienen denominadores distintos.
- Mantener la referencia de la 006 si las mejoras no se sostienen en ambos meses. Cualquier entrega nueva exige acreditar disponibilidad y unidades de las fuentes.
- La familia `aumento` añadió crecimiento de cuota, relación con la mediana, salto frente al promedio y capacidad de pago. `lightgbm47` ganó en noviembre y diciembre frente a la combinada. La entrega v3 local conserva esa selección, pero la disponibilidad efectiva de las entradas sigue pendiente.

## Presentación final · 014

- La [feature 014](../specs/014-presentacion/spec.md) genera una presentación HTML autónoma de máximo 15 minutos.
- El bloque inicial reserva 5 minutos para un equipo directivo y presenta las dos soluciones con qué se hizo, por qué se hizo y para qué sirve.
- El bloque técnico desarrolla arquitectura, datos, modelo, agente, evaluación, operación y límites.
- El [HTML final](presentacion.html) queda accesible desde el repositorio.
