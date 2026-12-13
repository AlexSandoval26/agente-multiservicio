# Feature 001 — Datos y etiqueta de aceptación

- Estado: borrador; incremento autorizado, definición pendiente de revisar con los datos.
- Componente: modelo.

## Objetivo

- Problema: falta verificar si los datos suministrados permiten construir la etiqueta de aceptación sin fuga temporal.
- Usuario: equipo que desarrolla y evalúa el modelo de propensión.
- Resultado: contrato de datos y definición temporal verificables, con limitaciones explícitas.
- Referencia de alcance: [producto](../../docs/product.md).

## Alcance

- Incluye: recepción local, inventario y revisión de los datos y su diccionario.
- Incluye: claves, granularidad, cobertura temporal, calidad y disponibilidad de variables al predecir.
- Incluye: definición de aceptación y tratamiento de observaciones incompletas.
- Fuera de alcance: entrenamiento, selección de modelos, inferencia, despliegue y servicios agénticos.
- El plan técnico y las tareas se elaborarán después de revisar esta especificación.

## Entradas y salidas

- Entradas: archivos suministrados por el usuario en `data/raw/`, con diccionario y descripción de eventos si están disponibles.
- Recepción: conservar los archivos originales sin modificarlos; contenido excluido de Git.
- Salidas: inventario, hallazgos de calidad, contrato propuesto y definición de etiqueta con evidencia agregada, sin datos personales.
- Unidad prevista: obligación y mes; claves y granularidad pendientes de verificar.
- Etiqueta confirmada: `1` si acepta alguna opción preaprobada durante el siguiente mes de gestión; `0` si no acepta.
- Pendiente: comprobar cómo los datos representan ese mes y cómo acreditar la ausencia de aceptación.
- Distinguir aceptación, aplicación y cumplimiento.

## Requisitos y aceptación

### R01 — Inventario y significado

- Dado: los archivos suministrados y la documentación disponible.
- Cuando: se revisen sus estructuras.
- Entonces: identificar archivos, formatos, columnas, tipos observados y periodos cubiertos.
- Entonces: distinguir significados confirmados de interpretaciones pendientes.

### R02 — Claves y granularidad

- Dado: las tablas y sus identificadores disponibles.
- Cuando: se evalúen las claves y relaciones propuestas.
- Entonces: documentar la unidad observada, duplicados y correspondencias entre tablas.
- Entonces: justificar si puede construirse una observación por obligación y mes.

### R03 — Etiqueta y observación completa

- Dado: los eventos y fechas disponibles.
- Cuando: se defina la aceptación durante el siguiente mes de gestión.
- Entonces: identificar el evento fuente, el periodo de referencia y la ventana del resultado.
- Entonces: documentar la distinción entre aceptación, aplicación y cumplimiento.
- Entonces: definir el tratamiento de registros incompletos; no asumir que una ausencia de información equivale a `0`.
- Entonces: registrar bloqueos cuando los datos no permitan establecer la etiqueta.

### R04 — Disponibilidad temporal

- Dado: las variables candidatas y sus fechas de disponibilidad conocidas.
- Cuando: se revise su uso para predecir.
- Entonces: documentar qué información estaría disponible al corte y qué variables podrían revelar el resultado futuro.
- Entonces: identificar periodos candidatos para evaluación temporal y mes no visto, sujetos a la cobertura real.
- Entonces: mantener pendientes las fechas o disponibilidades que no puedan verificarse.

### R05 — Calidad y trazabilidad

- Dado: las fuentes recibidas.
- Cuando: se evalúe su calidad.
- Entonces: registrar cantidades y tasas observadas de faltantes, duplicados e inconsistencias relevantes, sin inventar umbrales.
- Entonces: vincular cada hallazgo con su fuente y procedimiento de verificación.
- Entonces: conservar datos y muestras con información personal fuera del control de versiones.

## Evaluación

- Métrica del incremento: verificaciones de R01–R05 con evidencia reproducible; no aplica F1 en esta etapa.
- Baseline: no aplica; no se entrena un modelo.
- Aceptación: cada requisito debe tener evidencia; los bloqueos deben quedar explícitos y resolverse antes de las tareas que dependan de ellos.
- Datos o casos: pendientes de transferencia del usuario.
- F1 del modelo: métrica confirmada para una etapa posterior; mínimo y protocolo pendientes.

## Preguntas pendientes

- ¿Qué archivos, periodos y diccionario se suministrarán?
- ¿Qué campos identifican una obligación y cómo se relacionan las tablas?
- ¿Qué evento y fecha acreditan la aceptación de una opción preaprobada?
- ¿Cómo se identifica el mes de gestión y cuándo se considera observado por completo?
- ¿Qué fecha de corte y disponibilidad histórica tienen las variables?
- ¿Qué limitaciones de calidad o cobertura condicionan la etiqueta y la evaluación temporal?
