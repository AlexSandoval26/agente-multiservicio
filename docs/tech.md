# Diseño técnico

- Estado: arquitectura inicial propuesta.
- Entorno del EDA preparado; modelo y servicios agénticos pendientes de implementación.

## EDA inicial

- Entrada `src/eda.py`; módulos del EDA en `services/propensity/src/`; fuentes originales en `data/raw/`.
- R01: CSV por bloques, contraste con Excel y huellas SHA-256; tipos inferidos sujetos a revisión.
- R02: conteos globales con Pandas y `Counter`; verificación literal de duplicados y cardinalidad sin materializar cruces completos.
- R03: `distributions.py` calcula estadísticas; `plots.py` y `src/report.html` generan el HTML desde agregados.
- Una tabla por fuente. Se usan comentarios de la hoja correspondiente solo si coincide la huella del Excel original. En caso contrario se muestra «Sin descripción».
- `--render-html` regenera solo la vista; sus metadatos incluyen huellas del contenido del informe y del código de presentación.
- Extremos IQR conservados; fechas, identificadores y respuesta excluidos de R03 de forma explícita.
- Cruces mensuales diagnósticos; disponibilidad temporal y reglas de limpieza pendientes.
- `--findings` verifica las huellas de las fuentes y los conteos de R01–R03. Genera `findings.md` y `findings.json` en `data/eda/`.
- R04–R06 usan `response.py` para cruces, `temporal.py` para fechas y `context.py` para contrastar campos del agente.
- Entorno validado: Python 3.12.16, uv 0.11.2, Pandas 3.1.2, openpyxl 3.1.5 y Plotly 7.2.0.
- Pruebas sintéticas con pytest 9.2.0 en `tests/<componente>/`.
- HTML comprobado en Chromium con `tests/distributions/check_report.cjs`; Playwright se usa como herramienta externa de validación.
- Detalle y validación: [plan del EDA](../specs/001-datos-etiqueta/plan.md).

## Desarrollo

- Método: SDD incremental; especificación, plan, tareas, implementación y evidencia.
- Revisión del usuario antes de aplicar cambios.
- Herramientas: Codex desde VS Code.
- Modelo de desarrollo: GPT-6.1 Sol, razonamiento High, según lo indicado por el usuario.
- Entorno: Linux.
- Gestor para componentes Python: [uv](https://docs.astral.sh/uv/concepts/projects/layout/).
- Declarar dependencias en `pyproject.toml` al implementar cada servicio Python.
- Conservar versiones resueltas en `uv.lock`; versionar ambos archivos con Git.
- Pendientes: lenguajes, frameworks, proveedor de IA del producto y nube.
- Sin framework SDD instalado.

- Estructura por servicio: código en `src/`, pruebas por componente en `tests/` y configuración en la raíz del servicio.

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
- Pendiente: almacenamiento de modelos, datasets y registros.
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
