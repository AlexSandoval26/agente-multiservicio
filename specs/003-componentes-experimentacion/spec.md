# Feature 003 — Componentes reutilizables y experimentación reproducible

- **Estado** · Cierre técnico completado. [Resultados y decisiones](tasks.md#selección-de-variables-históricas). Diciembre se reserva para el modelo definitivo.
- **Componente** · Modelo de propensión en `services/propensity/`.

## Objetivo

Permitir que el equipo de modelado combine componentes en recetas, cambie una etapa y mida su aporte al F1. Cada resultado debe poder explicarse y reproducirse desde la versión de datos, la receta y la ejecución registradas.

## Alcance

- Identificar los datos por nombre y versión. Conservar las huellas de integridad y la procedencia de la [Spec 002](../002-preparacion-datos/tasks.md#evidencia-de-preparación).
- Definir contratos en Python para seleccionar, transformar, entrenar, predecir y evaluar. Componer pasos sucesivos y ramas por grupos de variables.
- Ejecutar recetas locales, reutilizar resultados compatibles y registrar desde el primer experimento las ejecuciones y sus reseñas en MLflow.
- Comparar regresión logística y XGBoost. Seleccionar una referencia exploratoria y verificar con datos sintéticos el registro del modelo, las transformaciones y el umbral.
- **Fuera de alcance** · Despliegue, diseñador visual, infraestructura de Azure, entrega de predicciones de enero y agente conversacional.

## Entradas y salidas

- **Datos** · Versión validada de las cuatro particiones y los 14 predictores del manifiesto. Referencia `cuotas-pagos:v1`. La carpeta `preliminar/` queda excluida.
- **Unidad** · Cliente, obligación original, obligación actual y mes de gestión. Conservar las filas sin historial. Reservar ID y periodo para trazabilidad.
- **Respuesta** · Predecir `var_rpta_alt` del siguiente mes de gestión. Mantener la etiqueta histórica mientras se aclara su interpretación como aceptación.
- **Receta** · Nombre, versión, datos, componentes y sus versiones, conexiones, columnas, parámetros y semillas aplicables.
- **Resultados** · Transformaciones ajustadas, modelo, scores por fila para evaluación local, umbral, métricas agregadas, reseña y referencias a la evidencia.

## Requisitos y aceptación

### Catálogo y composición

| Requisito | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| R01 · Catálogo | Una versión publicada | Se consulta por nombre y versión | Se muestran descripción, periodos, predictores y referencia al manifiesto. La referencia es inmutable y las rutas históricas siguen funcionando. |
| R02 · Integridad | Una receta con una versión explícita | Se resuelven los datos | Se comprueban manifiesto y huellas de los cuatro archivos. Una versión ausente, ambigua o alterada detiene la ejecución antes del ajuste. |
| R03 · Contratos Python | Componentes con entradas, salidas y parámetros declarados | Se valida una receta | Se rechazan conexiones incompatibles, ciclos, columnas ausentes y parámetros inválidos. El error identifica el paso y el motivo. |
| R04 · Composición | Una receta con ramas por grupos de variables | Se cambia un transformador o estimador compatible | Los demás componentes siguen funcionando sin modificar su código. Al unir ramas se conservan las claves, el orden y el número de filas. |

### Transformaciones y reutilización

| Requisito | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| R05 · Ajuste | Una transformación que aprende parámetros | Se ajusta y aplica a otra partición | Solo aprende del entrenamiento autorizado. Guarda el estado y el esquema de salida. Aplica ese estado sin exigir la etiqueta de destino. |
| R06 · Categorización | Ceros, faltantes, extremos y valores nuevos | Se aplican los intervalos aprendidos | Se distinguen cero y ausencia. Cada valor recibe el tratamiento declarado. Los mismos intervalos pueden alimentar One-Hot o WoE. |
| R07 · WoE por grupos | Una codificación que usa la respuesta | Se generan valores de entrenamiento y validación | Se evita que la propia etiqueta determine la codificación de la fila. Se documentan el ajuste, el suavizado y los casos sin soporte. Cambiar las etiquetas de validación conserva las transformaciones y los scores. |
| R08 · Reutilización | Un resultado intermedio determinista | Otra receta solicita el mismo paso | Se verifica su integridad y la coincidencia de entradas, población de ajuste, código, entorno, parámetros y semilla. Un cambio invalida el paso y sus dependientes. Se identifica el origen de cada resultado reutilizado. |

### Seguimiento y selección

| Requisito | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| R09 · Ejecuciones | Una receta nueva o repetida | Se inicia un experimento | MLflow asigna un identificador único. Registra receta, versión y huellas de datos, código, entorno, pasos ejecutados o reutilizados, duración y estado. Se conserva el historial, incluidos los fallos. |
| R10 · Reseña | Una hipótesis y una referencia | Se revisa una ejecución | Se puede consultar qué cambió, resultados o motivo de fallo, limitaciones y decisión. La comparación enlaza las ejecuciones y distingue cambios de población. |
| R11 · Evaluación | Candidatos sobre las mismas filas | Se comparan en noviembre | Se registran F1, precisión, exhaustividad, umbral, curva precisión-exhaustividad, matriz de confusión y resultados por cobertura histórica. Se identifica la regla de selección. |
| R12 · Modelo | Receta, transformaciones, modelo y umbral congelados | Se simula la recarga y la evaluación de diciembre con datos sintéticos | Se verifica la reproducción de scores y clases. La evaluación final queda separada de la selección y vinculada a la versión del modelo en MLflow Model Registry. |

Mantener fuera de Git los datos y artefactos locales. Excluir de MLflow identificadores de clientes, filas individuales, credenciales y predicciones por obligación, incluso en errores y ejemplos.

## Evaluación

### Protocolo temporal propuesto

Sujeto a confirmar la disponibilidad real de históricos y etiquetas al corte, según las [reglas del producto](../../docs/product.md).

- **Agosto–octubre de 2023** · Ajustar transformaciones y modelos.
- **Noviembre de 2023** · Comparar recetas, hiperparámetros y umbrales por F1 de la clase 1. Documentar el riesgo de seleccionar con un solo mes.
- **Diciembre de 2023** · Reservar para la evaluación final. Excluir sus filas de toda decisión de selección.
- **Enero de 2024** · Reservar para inferencia posterior. Sin etiqueta para medir F1.

### Comparaciones propuestas

Comenzar con los 14 predictores y la misma población. Registrar cada variante por separado.

| Referencia o modelo | Variantes | Pregunta |
| --- | --- | --- |
| Predecir siempre 1 | Población completa | ¿Qué F1 alcanza la referencia constante? |
| Regresión logística | Originales con imputación y escalamiento, montos transformados, intervalos con One-Hot, intervalos con WoE | ¿Qué aporta transformar los montos, agrupar valores o usar la respuesta al codificar? |
| XGBoost | Originales, intervalos, intervalos con WoE | ¿Qué aporta cada representación frente a los valores originales? |

Para los candidatos seleccionados, contrastar los 14 predictores con los 11 recomendados y comparar las ventanas históricas de tres y seis meses con las mismas cuatro medidas. Usar la [evidencia estadística](../002-preparacion-datos/tasks.md#validación-estadística) para formular hipótesis.

### Evidencia esperada

- Casos sintéticos para contratos, alineación de filas, aislamiento de la etiqueta, categorías nuevas e invalidación de resultados.
- Dos recetas que compartan la categorización y cambien la codificación. Comparar la ejecución con reutilización frente al cálculo completo.
- Repetición de una receta y recarga del modelo. Vincular cada comprobación con su requisito y los identificadores de ejecución.

## Ampliación WoE aprobada

Conservar la categorización previa y comparar tres formas de asignar el WoE por categoría. La variante por grupos mantiene R07. Las dos variantes de tabla completa son controles experimentales que tienen una excepción aprobada al aislamiento de la propia etiqueta dentro de entrenamiento.

| Requisito | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| R13 · Variantes | Los mismos intervalos y filas de entrenamiento | Se elige WoE clásico, suavizado o por grupos | Cada receta identifica su estrategia. Solo entrenamiento define los cortes y mapas. Validación y prueba reciben el mapa completo de entrenamiento sin aportar etiquetas. |
| R14 · Tabla | Una ejecución WoE | Se revisan sus artefactos en MLflow | Se distinguen el mapa completo y, cuando corresponda, los mapas por grupo. Se pueden verificar límites, frecuencias, clases, tasa, WoE, IV y tratamiento de ausencias sin datos individuales. |

## Selección en memoria

**R19–R22 · Antes de experimentar.** Compartir una configuración de población entre recetas. Cambiar periodos, fracción, semilla o validación interna conserva la versión publicada de los datos. Los índices de la selección viven en memoria durante la ejecución.

| Requisito | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| R19 · Particiones | Un dataset verificado y un perfil de población | Se asignan meses a cada uso | Se rechazan periodos ausentes, repetidos, solapados o fuera de orden. Solo la evaluación final puede leer filas de diciembre. Enero se reserva para inferencia. |
| R20 · Muestreo | Una partición habilitada | Se aplica una estrategia con semilla propia | Se conservan alineadas claves, variables y etiquetas. En muestreo por cliente se incluyen todas sus obligaciones y meses de la partición. Se informa la fracción efectiva de clientes y filas. |
| R21 · Validación interna | Una selección de entrenamiento | Se activa o desactiva la validación cruzada | Los pliegues se generan exclusivamente dentro de entrenamiento. Cada ajuste aprende sus transformaciones de nuevo. En modos agrupados ningún cliente aparece en ambos lados de un pliegue. |
| R22 · Reproducción | Dos recetas con el mismo perfil y datos | Se repite la selección | Coinciden las filas ordenadas y los pliegues aunque cambie el estimador. Se registran configuración, huellas y agregados. No se generan CSV, listas persistentes de índices ni versiones adicionales de datos. |

## Comparación de ocho recetas

**Ronda exploratoria aprobada** · Sustituye la propuesta de 18 recetas.

- R15 · Comparar constante positiva, logística base, logística WoE clásica y con ajuste cruzado por cliente, XGBoost, LightGBM, CatBoost y Random Forest. Los árboles reciben valores originales.
- R16 · Registrar F1 a 0,5 y al umbral de máximo F1 de noviembre. Aplicar el mismo corte en entrenamiento. Comparar brecha, precisión, sensibilidad, ROC-AUC, AP, Brier y tiempos.
- R17 · Compartir los 14 predictores de `cuotas-pagos:v1` y el perfil en memoria. Entrenar con 20 % de clientes de agosto a octubre, semilla 42. Validar en noviembre completo. Reservar diciembre y enero.
- R18 · Reseñar cada ejecución en MLflow, comparar con la constante y recomendar la siguiente ronda. Sin validación cruzada externa, ajuste de hiperparámetros ni congelación.

Se admite provisionalmente la unidad cliente original, obligación actual y mes, la etiqueta original `var_rpta_alt` y la disponibilidad y maduración al corte. Falta confirmar estos supuestos. La etiqueta no acredita aceptación.

## Brechas de generalización

- R23 · En validación externa comparar F1 al mismo corte elegido en validación y a 0,5, F1 relativo, ROC-AUC, precisión promedio y Brier. Una brecha positiva indica deterioro en validación.
- R24 · Publicar cuatro vistas comparativas y las métricas derivadas en las ocho ejecuciones y en futuras rondas comparables. Conservar las métricas y artefactos previos. Sin reentrenar ni inferir enero.

## Selección de variables históricas

- R25 · Comparar LightGBM con las 14 variables, las 11 propuestas en la 002, dos ventanas históricas comparables, una combinación con señales recientes y una selección reducida. Repetir población, estimador, semilla y regla de umbral.
- R26 · Documentar número de variables, cobertura y estabilidad mensual junto al desempeño. Preferir historia estable ante resultados equivalentes. Conservar la evidencia por receta y separar la prueba definitiva de este cierre técnico.

## Preguntas pendientes

- ¿Cómo interpretar el interés sin aceptación y la oferta desconocida? ¿Cuál es la unidad definitiva de negocio?
- ¿Cuándo se publican los históricos y maduran las etiquetas?
- ¿Qué diferencia entre candidatos se considerará equivalente para elegir el modelo definitivo? El objetivo externo es F1 ≥ 0,715 en enero.
