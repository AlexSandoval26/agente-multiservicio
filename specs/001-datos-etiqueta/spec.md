# Feature 001 — Análisis exploratorio de datos (EDA)

- Estado de R01–R06 ejecutado y validado con limitaciones. Pendiente revisión de los hallazgos con el usuario.
- Componente: compartido entre modelo y agente.

## Objetivo

- Problema: falta comprender los datos antes de diseñar el modelo y el agente.
- Usuario: equipo de desarrollo de la solución.
- Resultado: hallazgos reproducibles, limitaciones y preguntas para los siguientes incrementos.
- Referencia de alcance: [producto](../../docs/product.md).

## Alcance

- Incluye: estructura, calidad, relaciones, distribuciones, respuesta y cobertura temporal.
- Incluye: información disponible y faltante para contextualizar al agente.
- Fuera de alcance: entrenamiento, selección definitiva de variables, inferencia y despliegue.
- Fuera de alcance: implementación del agente y modificación de reglas de negocio.

## Entradas y salidas

- Entradas: archivos y diccionario suministrados en `data/raw/`.
- Salidas: código reproducible, tablas, gráficos e informe breve generado desde sus resultados.
- Unidad prevista: obligación y mes; verificar granularidad y claves mediante código.
- Respuesta: explorar la etiqueta suministrada frente al objetivo de aceptación del mes siguiente.
- Conservar originales y distinguir aceptación, aplicación y cumplimiento.

## Requisitos y aceptación

### R01 — Estructura

- Dado: las fuentes y su diccionario.
- Cuando: el código revise sus estructuras.
- Entonces: reportar archivos, columnas, tipos observados y diferencias con el diccionario.

### R02 — Calidad y relaciones

- Dado: las tablas y claves candidatas.
- Cuando: el código evalúe calidad y cruces.
- Entonces: medir faltantes, duplicados, inconsistencias, cobertura y cardinalidad de las relaciones.

### R03 — Distribuciones

- Dado: las variables numéricas y categóricas.
- Cuando: el código explore sus distribuciones.
- Entonces: generar resúmenes, frecuencias y gráficos, señalando extremos sin eliminarlos automáticamente.
- Entonces: mostrar una tabla plegable por fuente con descripciones y motivos de exclusión, incluso sin gráficos.
- Entonces: permitir expandir/contraer todas las fuentes y redimensionar gráficos al reabrirlas.

### R04 — Respuesta

- Dado: la etiqueta y los eventos documentados.
- Cuando: el código explore su distribución y asociaciones con otras variables.
- Entonces: reportar balance, cruces y ambigüedades, sin atribuir causalidad ni recodificar la etiqueta.

### R05 — Tiempo

- Dado: los periodos y fechas disponibles.
- Cuando: el código explore cobertura y cambios temporales.
- Entonces: documentar ventanas observadas, cambios y riesgos de fuga; dejar pendientes las disponibilidades no verificables.

### R06 — Información para el agente

- Dado: los campos documentados y las necesidades del agente en producto.
- Cuando: el código contraste cobertura de contexto, obligaciones y alternativas.
- Entonces: reportar información disponible, faltante o ambigua, sin deducir elegibilidad ni inventar reglas.

## Evaluación

- Aceptación: R01–R06 con evidencia ejecutada o limitaciones explícitas.
- Cada hallazgo: requisito, fuente, población analizada, código y salida que lo sustentan.
- Distinguir hechos calculados, hipótesis y decisiones pendientes.
- Documentar cualquier transformación o muestreo; conservar código, comando, versiones y huellas de fuentes.
- Baseline y F1: no aplican al EDA; no se entrena un modelo.
- Datos: fuentes suministradas; casos sintéticos para validar los cálculos.

## Preguntas pendientes

- Revisar con negocio los casos ambiguos de respuesta y la disponibilidad de las variables al corte.
- Aclarar con negocio lo que los datos no acrediten: eventos, disponibilidad temporal y reglas para el agente.
- Plan revisado: [plan.md](plan.md); avance y evidencia: [tasks.md](tasks.md).
