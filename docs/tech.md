# Diseño técnico

## Implementado

- EDA local por lotes en Linux con Python, Pandas, openpyxl y Plotly. [Método, pruebas y ejecución](../specs/001-datos-etiqueta/plan.md).
- Código en `services/propensity/src/`, pruebas en `tests/` y dependencias gestionadas por uv en el servicio.
- [Preparación por lotes](../specs/002-preparacion-datos/plan.md) a partir de los originales. Entrenamiento e inferencia pendientes.

## Datos para modelado

- `prepare.py` valida claves y etiquetas, separa periodos y alinea enero con la plantilla por ID. Los identificadores se leen como texto.
- `features.py` calcula las mismas 14 variables sobre los seis meses anteriores. Omite claves históricas ambiguas y conserva vacíos los valores desconocidos.
- Las cuatro particiones comparten un identificador y un manifiesto en `data/prepared/<version>/`. La publicación local conserva las versiones anteriores.
- En cada experimento, verificar la versión por SHA-256 y seleccionar solo las columnas de `predictors`. Reservar ID y periodo para trazabilidad.
- Ajustar las transformaciones aprendidas únicamente en entrenamiento. Reservar diciembre para la evaluación final y enero para inferencia.

## Servicios propuestos

- `services/propensity/`: preparación, entrenamiento, evaluación y scoring.
- `services/conversational-agent/`: conversación, análisis de propuestas y cliente MCP.
- `services/collections-mcp/`: consultas de contexto, score, elegibilidad y simulaciones.
- Configuración y dependencias propias por servicio.
- Crear carpetas al implementar cada incremento autorizado.

## Ejecución local

- Definir inicio/parada, puertos y dependencias de arranque por servicio.
- Contemplar ejecución individual y conjunta.
- Concretar los comandos en la feature correspondiente.

## Integración MCP

- Herramientas iniciales: `consultar_obligacion`, `consultar_propension`, `listar_alternativas_elegibles` y `simular_alternativa`.
- Empezar por consultas y simulaciones con datos de prueba.
- Evaluar Streamable HTTP para comunicar servicios independientes.
- Contratos: entradas, salidas, vigencia, errores y manejo de indisponibilidad.
- Verificar autorización por cliente y obligación.
- Validar reglas antes de presentar o registrar una alternativa.

## Versionamiento

- Modelo: datos referenciados, código, transformaciones, parámetros, entorno, artefacto, umbral y F1.
- Agente: código, instrucciones, identificador/configuración del LLM, herramientas, reglas y casos de evaluación.
- Entrega integrada: versiones compatibles, resultados de validación y referencia para reversión.
- Git: código, documentos, manifiestos y archivos de bloqueo.
- Pendiente el almacenamiento compartido de modelos, datasets y registros.
- Mantener datos sensibles y artefactos grandes fuera del repositorio.

## Registros y monitoreo

- Conversación, estado y eventos de negocio: almacenamiento persistente de la aplicación.
- Llamadas LLM/MCP, errores, tiempos y consumo: backend de trazas con interfaz de consulta.
- Experimentos, F1, modelos, prompts y evaluaciones: plataforma de experimentación y registro.
- Propuesta: una traza por turno, vinculada a la conversación y propagada entre servicios.
- Registrar versiones utilizadas, motivos verificables y resultados.
- Conservar eventos de negocio independientemente del muestreo de trazas.
- Monitorear errores, latencia, consumo, herramientas fallidas, ofertas inválidas y escalamiento.
- Modelo: calidad/frescura de entradas, distribución de scores y F1 cuando maduren las etiquetas.
- Definir ventanas, umbrales, responsables y acciones antes de operar.

## Candidatas de observabilidad

- [OpenTelemetry](https://opentelemetry.io/docs/concepts/signals/): instrumentación.
- [MLflow Tracing](https://mlflow.org/docs/latest/genai/tracing/): trazas del agente; evaluar MLflow también para experimentación y registro.
- [Prompt Registry](https://mlflow.org/docs/latest/genai/prompt-registry/): versiones de prompts.
- Adopción pendiente de verificar integración, persistencia y coste con el stack elegido.

## Seguridad y pendientes

- Usar datos de prueba identificados y minimizar el contenido registrado.
- Definir acceso, anonimización, retención y persistencia tras reinicios.
- Definir respuesta ante fallos del sistema de registro.
- MCP no sustituye autorización ni reglas de negocio.
- Pendientes de definición de negocio, tecnología y contratos.
- Pendientes: esquema de almacenamiento, plataforma de observabilidad y condiciones de despliegue.
