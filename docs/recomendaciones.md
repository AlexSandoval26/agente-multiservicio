# Del EDA al modelo y al agente

**Propuesta inicial.** Predecir la etiqueta suministrada para cada obligación y mes con información disponible antes de iniciar ese mes. Mantener la población completa como referencia. El EDA permite elegir candidatos, pero su aporte al F1 sigue sin medirse.

## 1. Qué población conservar

Los escenarios cuentan filas originales y clientes distintos entre agosto y diciembre de 2023. Un cliente queda fuera solo si pierde todas sus filas. Los porcentajes corresponden a filas con etiqueta 1.

| Escenario | Filas | Clientes | Clientes fuera | % de 1 |
| --- | ---: | ---: | ---: | ---: |
| Etiqueta suministrada | 568.251 | 267.256 | 0 | 48,00% |
| Sin oferta desconocida | 290.051 | 161.941 | 105.315 | 94,04% |
| Aceptación o rechazo explícitos | 270.533 | 155.994 | 111.262 | 93,61% |

- **Referencia para F1.** Conservar los cinco tipos de respuesta. Hay 19.518 positivos de interés sin aceptación y 278.200 negativos sin oferta confirmada. El resultado estima la etiqueta histórica. Interpretarlo como aceptación de una oferta requiere aclarar ambos casos.
- **Sensibilidad.** Retirar primero `e_cero_tipo_2` y después también `c_uno_tipo_3`. El último escenario conserva aceptación con o sin aplicación y rechazo explícito. Cambia la población y el balance. Evitar comparar su F1 con el de la población completa como si fuera una mejora.
- **Excluir del ajuste** la plantilla de envío, enero de 2024 sin etiqueta y cualquier fila sin clave o respuesta válida. Conservar enero para inferencia. El tipo de respuesta solo se conoce después de la gestión y no sirve para filtrar clientes al predecir.
- **Conservar** clientes sin perfil, con poco historial, con varias obligaciones o con montos extremos. Medir resultados por cobertura. No usar género, edad, estado civil, ubicación ni atributos familiares para excluir personas o como predictores iniciales.
- **Resolver la unidad antes de unir.** Cliente, obligación actual y mes se repiten en 237 grupos de entrenamiento y 50 de enero. Al añadir la obligación original desaparecen las repeticiones en ambas bases. Ningún grupo de entrenamiento tiene etiquetas contradictorias. Conservar la clave ampliada para trazabilidad y confirmar la unidad de negocio antes de consolidar. Verificar que los cruces históricos no multipliquen filas.

## 2. Qué usar en el modelo

Para predecir enero, usar diciembre y meses anteriores solo si los registros ya estaban disponibles al cierre. Repetir el mismo corte en cada mes de entrenamiento. La cobertura indica coincidencia de claves, no disponibilidad efectiva.

| Fuente del mes anterior | Cobertura entrenamiento / enero | Uso propuesto |
| --- | --- | --- |
| Cuotas y pagos | 99,83 % / 99,83 % | Primera base con `producto`, `aplicativo`, `segmento`, `marca_pago`, `ajustes_banco`, `valor_cuota_mes` y `pago_total`. Usar la tabla histórica, incluso si el nombre también aparece en la base objetivo. |
| Probabilidades históricas | 99,67 % / 99,77 % | Probar por separado `lote`, `prob_propension`, `prob_alrt_temprana` y `prob_auto_cura`. Exigir fecha de cálculo y entrenamiento sin información futura. La propensión de pago mide otro evento. |
| Perfil del cliente | 23,89 % / 24,08 % | Dejar fuera de la primera versión. Evaluar después el aporte de `tipo_cli` y `segm` con y sin perfil disponible. |

### Transformaciones que conviene probar

1. **Comportamiento reciente.** Comparar el último mes con ventanas de tres y seis meses previos. Calcular meses observados, proporción de meses con pago positivo, tiempo desde el último pago y cambio de cuota. Distinguir falta de historial de pago cero.
2. **Pago relativo.** Calcular `pago_total / valor_cuota_mes` solo con cuota positiva. Marcar cuota cero o desconocida. Contrastar con `porc_pago` antes de usarlo por sus 3.773 representaciones numéricas por revisar. Conservar sobrepagos para validación.
3. **Montos y categorías.** Comparar montos originales con `log1p` en importes no negativos. Codificar categorías con un valor para desconocidas. Ajustar imputaciones y categorías exclusivamente con cada bloque de entrenamiento.
4. **Control temporal.** Hay 516 fechas mínimas y 661 máximas de pago posteriores al mes de corte. Los conteos pueden solaparse. Reconstruir los pagos al corte o dejar fuera importes y marcas afectados si no puede verificarse su fecha de disponibilidad.

**Excluir de los predictores** identificadores, etiqueta, tipo de respuesta y datos del mes objetivo como gestiones, mora al cierre, pagos, aplicación y alternativas. Enero solo trae identificadores y periodo. Usarlos para cruces y particiones.

### Cómo comprobar si mejoran los resultados

- Probar regresión logística como referencia y comparar con árboles potenciados por gradiente. Añadir un bloque de variables por vez sobre las mismas filas.
- Propuesta temporal si las etiquetas ya maduraron al corte de cada prueba. Entrenar con agosto–octubre, elegir modelo y umbral F1 en noviembre y reservar diciembre para evaluación final. Si hay retrasos, separar los periodos según la disponibilidad real.
- Comparar con predecir siempre 1. Reportar también precisión, exhaustividad y resultados con y sin historial. Enero carece de etiquetas para medir F1.

## 3. Predicción fuera de tiempo (OOT) · enero de 2024

**Verificado con `population.py`.** El archivo OOT trae el periodo y tres identificadores. Al leerlos como texto y unirlos en este orden se obtienen los 112.549 ID únicos de la plantilla.

```text
ID = nit_enmascarado + "#" + num_oblig_orig_enmascarado + "#" + num_oblig_enmascarado
```

**Las 112.549 posiciones difieren.** Una asignación por número de fila asociaría todas las predicciones a obligaciones equivocadas.

### Flujo propuesto para la primera versión

1. Conservar una fila por ID. Usar la misma función de construcción de variables para cada mes de entrenamiento, validación, evaluación e inferencia. Recibe las obligaciones y el mes objetivo, y consulta solo datos disponibles antes del inicio de ese mes.
2. Para enero, tomar de diciembre el pago, la cuota y las probabilidades verificadas. Calcular promedio y tendencia de pagos de octubre a diciembre, promedio y frecuencia de julio a diciembre y meses desde el último pago conocido. Registrar meses observados y distinguir ausencia de historial de pago cero.
3. Agregar los históricos a la granularidad de cada cruce antes de unirlos por la izquierda. Comprobar que se conservan todos los ID sin duplicarlos. Aplicar el tratamiento de faltantes ajustado en entrenamiento.
4. Aplicar las transformaciones y el modelo guardados. Convertir las probabilidades a clases con el umbral elegido en validación. Conservar probabilidades y versión para trazabilidad.
5. Cruzar por `ID` con `sample_submission.csv` uno a uno, preservar su orden y reemplazar `var_rpta_alt`. Antes de exportar `submission.csv`, exigir las dos columnas originales, 112.549 ID únicos y predicciones binarias completas. La plantilla solo define el formato.

## 4. Qué usar en el agente

| Necesidad | Información y acción propuestas |
| --- | --- |
| Identificar y contextualizar | Validar autorización y obligación mediante herramientas. Consultar saldo, mora, cuota y pagos con fecha de actualización. Mostrar solo los datos necesarios. |
| Priorizar | Usar el resultado del modelo internamente con versión y fecha de corte. Mantener separadas propensión, capacidad de pago y elegibilidad. |
| Ofrecer y simular | Obtener de una herramienta MCP las alternativas vigentes, restricciones, condiciones y cálculos validados. Presentar como máximo tres opciones elegibles. |
| Gestionar acuerdos | Consultar contacto, acuerdos y aplicaciones previas. Validar plazo de cinco días y espera por tipo de alternativa. Si faltan datos críticos, detener la oferta y escalar. |

Los históricos permiten diseñar casos sintéticos. Enero carece de las columnas de alternativas y 336 filas históricas registran más de tres opciones posibles. Aclarar cómo se cuentan. La búsqueda documental tampoco acreditó vigencia, restricciones ni fechas de contacto. Antes de operar, identificar la fuente que autoriza cada oferta.

## Evidencia reproducible

- [Hallazgos](../reports/001-eda/04-hallazgos/findings.md), [cruces](../reports/001-eda/02-calidad/quality.md) y [distribuciones](../reports/001-eda/03-distribuciones/distributions.html) generados con el [plan del EDA](../specs/001-datos-etiqueta/plan.md).
- Reproducir escenarios y claves desde la raíz con `uv run --locked --project services/propensity python services/propensity/src/population.py`.
