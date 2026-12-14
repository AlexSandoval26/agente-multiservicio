# Feature 004 — Ingeniería y selección de variables históricas

- **Estado** · Cerrada en ingeniería y selección exploratoria. [Auditoría de negocio y decisión](tasks.md#cierre-de-la-feature-004).
- **Componente** · Modelo de propensión en `services/propensity/`.

## Objetivo

Identificar qué señales históricas complementan el comportamiento reciente del cliente y cuáles pueden sustituir predictores actuales. Buscar un modelo parsimonioso, estable e interpretable. Cada componente debe responder una pregunta distinta y demostrar su aporte en las mismas filas.

## Punto de partida

La [selección de la 003](../003-componentes-experimentacion/tasks.md#selección-de-variables-históricas) deja como referencia LightGBM EXP-011. Su F1 de noviembre fue 0,670444 con nueve predictores.

| Dimensión | Variables de referencia |
| --- | --- |
| Nivel y cobertura en seis meses | Cuota media, pago medio y meses con pago observado |
| Regularidad y recencia | Frecuencia de pago positivo y meses desde el último pago positivo en seis meses |
| Comportamiento reciente | Cuota, pago, pago relativo y cambio de cuota del último mes |

La historia actual se calcula por cliente y obligación actual. Falta medir la información adicional que ofrecen las demás obligaciones del mismo cliente.

## Alcance propuesto

### Primer incremento completado · Perfil histórico y WoE

- Recuperar el último perfil comercial y financiero disponible antes del mes objetivo. Comparar su cobertura con la del mes anterior.
- El cruce de noviembre recuperó 27.945 perfiles por fila usando octubre y 77.508 considerando julio–octubre, sobre 117.146 filas. La [auditoría](tasks.md#cobertura) separa coincidencia de cliente y disponibilidad por campo.
- Separar ausencia de perfil, campo faltante, cero válido y categoría desconocida. Tratar los faltantes con WoE neutro como hipótesis principal.
- Comparar contra EXP-011, faltantes nativos, WoE observado y WoE regularizado. Medir el efecto en clientes con y sin perfil y el riesgo de que el modelo aprenda la disponibilidad.
- Mantener las nueve variables de referencia sin cambios durante el contraste. Antes de recomendar nuevas variables, medir si podemos reducir el bloque añadido.

### Segundo incremento completado · Comportamiento de pago

El [incremento 4.2](plan.md#incremento-42--comportamiento-histórico-de-pago) contrastó las siguientes señales con LightGBM. [Resultados](tasks.md#comparación-de-pagos).

- Retirar por separado cuota reciente y pago relativo. La 003 midió su retirada conjunta.
- Comparar frecuencia de pago positivo con cobertura total y parcial de cuotas usando montos del mismo periodo. Probar persistencia y regularidad por separado.
- Contrastar el último pago con su historia anterior, excluyendo el mes reciente de la referencia.
- Evaluar el comportamiento de otras obligaciones sin duplicar la obligación objetivo ni confundir una obligación única con historia ausente.

### Tercer incremento · Historial de aceptación y MLflow

- Separar experimentos por pregunta de investigación. Conservar las referencias originales y comprobar que los resultados sean comparables entre experimentos.
- Investigar si la aceptación explícita previa predice otra aceptación y si mejora el F1 de la etiqueta suministrada. Distinguir el efecto de contar con historial y ofertas previas.
- Partir de EXP-028 y mantener EXP-011 como control. Contrastar la historia del cliente con la de otras obligaciones. Evaluar también si el aporte de EXP-028 se explica por la presencia o cantidad de otras obligaciones.

### Cuarto incremento · Variables restantes

- Revisar mora, deterioro, saldos, capacidad financiera, perfil comercial, producto, segmento, gestión y ofertas anteriores. Auditar las probabilidades históricas y las marcas de la maestra de pagos.
- Documentar si cada campo queda contrastado, reutilizado, excluido por alcance o pendiente de evidencia temporal. Jerarquizar por aporte individual y probar combinaciones pequeñas.

### Qué dejar fuera por ahora

- Evitar nuevas ventanas y variantes de tendencia o volatilidad que repitan una señal ya cubierta. Revisarlas si aparece una hipótesis distinta.
- Excluir atributos sociodemográficos personales como género, edad, estado civil, ubicación y composición familiar. El [23,89 % inicial](../../docs/recomendaciones.md) corresponde al cruce del mes anterior en desarrollo.
- Condicionar el uso de probabilidades históricas a conocer su fecha de cálculo, entrenamiento y disponibilidad. Estudiarlas por separado si se puede descartar información futura.
- Excluir identificadores como predictores, información posterior al corte, ajuste de hiperparámetros, ensambles, congelación definitiva, evaluación de diciembre y entrega de enero.

## Entradas y salidas

- **Entradas** · `cuotas-pagos:v1`, fuentes históricas suministradas y perfil de población de la 003. Mantener inmutable la versión publicada.
- **Unidad y horizonte** · Cliente, obligación original, obligación actual y mes de gestión. Predecir `var_rpta_alt` del mes siguiente al corte. La etiqueta histórica no acredita por sí sola una aceptación.
- **Salidas** · Componentes versionados, recetas comparables y decisiones justificadas en MLflow. Registrar qué se conserva, qué se retira y qué queda sin evidencia concluyente.

## Requisitos y aceptación

| Requisito | Dado | Cuando | Entonces |
| --- | --- | --- | --- |
| R01 · Disponibilidad | Una fuente histórica | Se propone un predictor | Se documentan granularidad, clave, ventana y disponibilidad al corte. Se identifican supuestos y bloqueos. |
| R02 · Aislamiento | Una fila objetivo | Se alteran eventos del mes objetivo o posteriores | Los predictores previos permanecen idénticos. Las transformaciones aprendidas solo usan entrenamiento. |
| R03 · Integridad | Una población con varias obligaciones e historiales incompletos | Se incorpora una familia | Se conservan claves, orden y número de filas. Se distinguen ceros y ausencia. Se prueba el caso de una sola obligación. |
| R04 · Reutilización | Una receta con componentes versionados | Se activa, sustituye o retira un componente | Se registran columnas, parámetros y procedencia. Cambiar un subconjunto o muestra no duplica el dataset completo. |
| R05 · Aporte | Una referencia reproducida | Se cambia una señal o familia | Se comparan las mismas filas y la misma regla de umbral. Se documenta si el efecto es individual o conjunto. |
| R06 · Parsimonia | Dos alternativas comparables | Se recomienda una receta | Se justifican rendimiento, complejidad, cobertura, estabilidad mensual y coste de nuevas fuentes. Se admite conservar EXP-011. |
| R07 · Perfil histórico | Distintos cortes de un cliente | Se reconstruye su perfil para cada mes | Se elige solo un registro elegible previo, se mide su antigüedad y se distingue la cobertura del perfil de la de cada campo. |
| R08 · WoE por rama | Variables incompletas de perfil | Se ajusta una política de faltantes | La opción neutra aplica exactamente cero y conserva tasa observada, tasa de referencia y WoE aplicado. Las otras ramas permanecen iguales. |
| R09 · Generalización | Clientes con varias filas y meses | Se estima WoE para entrenamiento | Se excluyen todas las filas del cliente del ajuste de su mapa. Validación solo usa el mapa de entrenamiento completo. |
| R10 · Cobertura | Ejecuciones sobre la misma población | Se contrasta el resultado agregado | Se reportan métricas y tamaños por disponibilidad de perfil, con el mismo corte por receta para ambos grupos. |
| R11 · Simplificación | Las nueve columnas de EXP-011 | Se retira una señal reciente por vez | Se aísla la contribución de cuota y pago relativo con idénticas filas y parámetros. |
| R12 · Cobertura de cuota | Hasta seis meses anteriores de la obligación | Se clasifican montos comparables | Se distingue pago completo, parcial, cero y mes sin soporte. Se conservan sobrepagos y conteos de soporte. |
| R13 · Dinámica | Pagos ordenados por mes calendario | Se miden racha, regularidad y cambio | Los huecos no se convierten en impagos. El periodo reciente se excluye de su propia referencia. |
| R14 · Otras obligaciones | Varias obligaciones del cliente | Se agrega su comportamiento previo | Se excluye la obligación actual, se evita duplicar pares y se conserva a quienes no tienen otras obligaciones observables. |
| R15 · Decisión | Contrastes frente a EXP-011 | Se revisa el F1 y la incertidumbre | Se identifican cambios individuales, cobertura y coste en variables. Se puede mantener la referencia. |
| R16 · Organización | Una pregunta de investigación y una ronda | Se registra una ejecución | Queda en el experimento configurado con su código, ronda, origen y referencias verificables. |
| R17 · Historia de MLflow | Ejecuciones ya registradas | Se reorganizan los resultados | Los originales se conservan. Existe respaldo verificado, correspondencia de identificadores y comprobación de métricas y artefactos sin duplicar copias en reintentos. |
| R18 · Respuestas previas | Meses y obligaciones de un cliente | Se reconstruye su historia al corte | Solo se usan eventos disponibles de meses anteriores. Se distingue aceptación, aplicación, interés, rechazo, oferta desconocida y falta de historial. |
| R19 · Recurrencia | Varios eventos en un mes | Se estima la asociación histórica | Se informa unidad, denominador, soporte y desglose por mes y obligación. La etiqueta binaria y la aceptación explícita se reportan por separado. |
| R20 · Aporte incremental | EXP-028 reproducida | Se prueba el historial | Se distingue exposición, aceptación y cantidad de obligaciones. Se registran diferencias pareadas, incertidumbre y decisión de conservar o descartar señales. |

## Evaluación

- Repetir EXP-011 con el perfil de la 003 antes de atribuir cambios a variables. Usar el mismo muestreo de clientes y noviembre completo. Mantener fijos el algoritmo, la semilla y los hiperparámetros en cada contraste.
- Medir F1 de la clase 1 a 0,5 y al corte seleccionado en noviembre, brechas de generalización, ROC-AUC, precisión promedio, Brier y número de predictores. Revisar el resultado con historial completo e incompleto.
- Comparar estabilidad de distribuciones por mes y cobertura. Una ventana más larga puede mejorar la representación histórica y tener menos observaciones completas.
- Ante rendimiento equivalente, favorecer menos variables y fuentes. Preferir la representación histórica cuando estabilidad y cobertura lo respalden. Definir cómo evaluar equivalencia antes de seleccionar.
- **Objetivo global confirmado** · F1 ≥ 0,715 en OOT de enero. Solo la calificación externa puede verificarlo. Noviembre ya se utilizó para elegir recetas y cortes.

## Aceptación del cuarto incremento

| Requisito | Evidencia |
| --- | --- |
| R21 · Inventario completo | Cada campo de las cuatro fuentes tiene una decisión y los candidatos tienen cobertura por mes, variación y diagnóstico de deriva. |
| R22 · Aporte y parsimonia | Las variables elegibles se contrastan con EXP-028. Se cuantifica el efecto de la maduración en EXP-037 y el aporte incremental de combinaciones pequeñas. |

## Preguntas pendientes

- ¿Qué históricos estaban efectivamente disponibles y qué etiquetas habían madurado al cierre de cada mes?
- ¿Qué diferencia de F1 es material para el negocio? Hasta acordarla, presentar diferencias e incertidumbre sin declarar equivalencia.
- ¿Cómo interpretar interés sin aceptación y oferta desconocida para el uso de negocio?

## Incremento 4.5 · Mapa de IV y combinaciones

- R23 · Calcular IV sobre las señales elegibles de la 4.4 y las columnas de EXP-111, con intervalos aprendidos en entrenamiento. Mostrar soporte, separación, cobertura, evolución mensual y dependencia entre los campos en contraste.
- R24 · Comparar sustituciones y adiciones puntuales frente al control reproducido. Registrar F1 de entrenamiento y noviembre, brecha y diferencias pareadas en MLflow.

## Cierre de negocio

- R25 · Documentar el fundamento de las 14 señales de EXP-125, los cortes de información, el comportamiento observado, la estabilidad mensual y la dependencia predictiva. Registrar las condiciones para interpretar la candidata y los límites de las conclusiones.
