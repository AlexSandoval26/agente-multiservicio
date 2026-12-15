# Plan — Feature 006 · Mejora predictiva con comportamiento histórico

- **Estado** · Autorizado para la 006 completa. [Especificación y criterios](spec.md).
- **Decisión del usuario** · Ejecutar 6.1–6.7. Revisar la evidencia de 6.1 antes de entrenar.

## Diseño

### 6.1 · Diagnóstico reproducible de errores

**1. Reproducir el control (R01).** Cargar la versión 1 de `propensity-003`, ejecución `feac5d7256f14bbe9852ce899d50b68a`, con sus 14 variables y corte 0,3466357493298842. Verificar el manifiesto, las huellas de modelo y fuentes y la receta. Reutilizar la reconstrucción de [inferencia](../../services/propensity/src/finalize). El registro original conserva agregados. Regenerar probabilidades en memoria con el modelo fijo, sin ejecutar el comando de cierre ni crear otra prueba.

| Mes | Filas | VP | FP | FN | VN | F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Noviembre](../../reports/005-optimizacion/confirmation-v1-5c6f2a0d38ac4a139a847025aa6363c1/comparison.csv) | 117.146 | 49.501 | 35.994 | 7.770 | 23.881 | 0,693456 |
| [Diciembre](../../reports/005-optimizacion/final/evaluation.json) | 100.466 | 40.151 | 32.082 | 6.890 | 21.343 | 0,673257 |

Comparar con valores completos de los artefactos, incluida la huella de probabilidades de noviembre. En diciembre cotejar métricas y curva almacenadas. Interrumpir el diagnóstico ante diferencias. Mantener enero fuera de la lectura analítica.

**2. Explicar los errores (R02).** Separar las columnas disponibles para predecir de los eventos usados después para interpretar el resultado. Conciliar por ID y mes antes de agrupar.

- Comparar falsos positivos con verdaderos positivos y falsos negativos con verdaderos negativos. Separar falsos positivos por rechazo explícito y exposición desconocida. Entre positivos reales distinguir aceptación con aplicación, aceptación sin aplicación e interés.
- Desglosar por producto, segmento, mora, gestión previa, primera alternativa anterior, cobertura histórica y presencia de otras obligaciones. Usar intervalos de entrenamiento comunes. Mantener un grupo para ausencias y otro para niveles nuevos.
- Medir por grupo filas, clientes, fracción de errores del mes, FP entre negativos, FN entre positivos, precisión, sensibilidad, F1, exposición conocida y aceptación explícita entre expuestos. Dejar vacías tasas sin denominador.
- Graficar el volumen y la tasa de error por separado, la calibración y las distribuciones de probabilidad por resultado con el corte marcado. Examinar errores próximos al corte y errores de alta confianza sin seleccionar otro umbral.

**3. Priorizar hipótesis (R03).** Para cada dimensión, ponderar las matrices de diciembre por la distribución de grupos de noviembre y recalcular F1 desde los conteos ponderados. Comparar solo grupos con soporte común e informar la masa excluida en ambos meses. Evitar promediar F1 de grupos o sumar impactos de dimensiones solapadas. El contraste es descriptivo.

Ordenar oportunidades por volumen de errores alcanzables, persistencia entre meses, plausibilidad, cobertura y coste. Estimar cuántos aciertos se arriesgan al modificar cada grupo. Registrar también hipótesis descartadas. Elegir la primera familia o recomendar conservar el control. SHAP queda pendiente de justificar y aprobar.

### 6.2–6.7 · Experimentos sujetos al diagnóstico

| Prioridad propuesta | Experimento MLflow | Hipótesis y contraste mínimo |
| --- | --- | --- |
| 6.2 | `15-payment-dynamics` | Diferenciar deterioro sostenido y recuperación. Comparar pagos recientes con la ventana previa sin solapamiento, transiciones de incumplimiento y esfuerzo acumulado. Separar meses sin dato de pagos cero. |
| 6.3 | `16-customer-behavior` | Distinguir priorización de una deuda de deterioro general. Contrastar participación de cuota y pago y cumplimiento frente al resto del cliente. Excluir la obligación propia y distinguir clientes con una sola deuda. |
| 6.4 | `17-acceptance-dynamics` | Distinguir aceptación seguida de recuperación, reincidencia e interés. Exigir que tanto el evento como el pago posterior precedan a M. Comparar con la gestión previa de EXP-125 y medir pérdida de cobertura al aumentar el rezago. |
| 6.5 | `18-feature-interactions` | Probar mora por frecuencia de pago y cambio de cuota por tendencia. Contrastar sustitución frente a adición, WoE frente a categoría nativa y retirada conjunta de pago reciente y meses observados. |
| 6.6 | `19-two-stage-models` | Si los errores se concentran en exposición desconocida, contrastar el modelo directo con P(exposición conocida) × P(etiqueta positiva dado que la exposición es conocida). Comprobar antes que todo positivo tenga exposición conocida. |
| 6.7 | `20-final-challengers` | Comparar control, mejor familia, combinación y versión reducida. Documentar qué se pierde al retirar cada señal, coste de inferencia y decisión final. |

La [004](../004-ingenieria-variables/tasks.md) ya midió rachas, pagos parciales, conteos de obligaciones y aceptación histórica. Repetirlos solo con una hipótesis incremental explícita. La exposición conocida describe lo registrado por la política de gestión. Una exposición desconocida no demuestra ausencia de oferta. Revisar sesgo de selección y calibración del producto de probabilidades.

### Protocolo para R04–R06

- Explorar con el selector agrupado del 20 % de clientes y semilla 42. Confirmar con todas las filas. Reconstruir el control en cada escala y mantener noviembre y diciembre completos.
- Para cada receta ajustar agosto–octubre y puntuar noviembre. Elegir en noviembre el mayor umbral que maximice F1 y mantenerlo al contrastar diciembre. Comparar también a corte común de v1 para aislar el efecto de las señales. Separar cualquier reajuste hasta noviembre como análisis auxiliar.
- Ajustar intervalos y transformaciones solo en cada entrenamiento. WoE cruzado con cinco grupos por cliente, suavizado 0,5 y ausencias neutras en la referencia. Probar una familia por vez antes de combinar.
- Medir diferencias de F1 con 1.000 remuestreos pareados por cliente, semilla 42, intervalos del 95 % y cortes fijos. Informar discrepancias por mes, brecha y coste. Estos intervalos no corrigen búsqueda múltiple.
- Descartar fugas y contradicciones de negocio sin resolver. Si la ganancia es incierta, priorizar menos fuentes, variables y coste. Revisar presupuesto y reglas de avance antes de entrenar. El reajuste para enero y cualquier nueva entrega requieren una decisión posterior.

## Tecnologías y dependencias

- Linux, uv y entorno bloqueado de `services/propensity/`. Reutilizar pandas, scikit-learn, Plotly y MLflow local. Sin nuevas dependencias en 6.1.
- Comando en la raíz de `src/`, contratos en `src/contracts/`, reconstrucción en `src/preparation/` y diagnóstico en `src/evaluation/`. Pruebas equivalentes en `tests/`. Configuración en la raíz del servicio.
- El registro verifica todos los módulos Python al recargar el modelo. Antes de añadir módulos, comprobar la recarga desde el código archivado de v1 o aislar el comando como en la 005. Mantener las verificaciones de integridad de las versiones anteriores.
- Contrato de entrada · Versión del registro, huellas de datos y código, meses, esquema de predictores y corte. Salida · Tablas agregadas, gráficas, manifiesto de reproducción y decisiones por hipótesis. Las claves individuales permanecen en memoria.

## Ejecución local

Interfaz por lotes desde la raíz con el [entorno de LightGBM](../../docs/experimentacion.md#repetir-la-ronda-exploratoria), las fuentes locales y el registro de la 005.

```bash
uv run --locked --project services/propensity python services/propensity/src/error_analysis --model-version 1
```

Proceso por lotes. Finaliza tras publicar en `reports/006-mejora-predictiva/<ronda>/` y en `14-error-analysis`. La interfaz local de MLflow en el puerto 5000 es opcional. Sin arranque de nuevos servicios.

## Validación

| Requisito | Prueba reproducible | Evidencia prevista |
| --- | --- | --- |
| R01 | Alterar huellas, modelo, orden y esquema. Conciliar ambos meses reales. | `manifest.json`, `metrics.csv` |
| R02 | Simular clientes repetidos, grupos ausentes, interés, rechazo y falta de exposición conocida. Reconciliar cada partición con su matriz mensual. | `errors.csv`, `events.csv` |
| R03 | Probar cambios solo de composición, tasas constantes y grupos sin soporte común. | `mix.csv`, `dashboard.html`, `hypotheses.csv` |
| R04 | Perturbar eventos actuales y futuros y excluir la obligación propia. | Pruebas de corte por componente |
| R05 | Verificar aislamiento por cliente, cortes, pares y huellas de población. | Comparaciones y brechas en MLflow |
| R06 | Reproducir el descarte y la selección desde los registros. | Decisión y contrato de inferencia |

## Operación y decisiones pendientes

- Etiquetar ejecuciones con feature, ronda, versión, origen y etapa de diagnóstico. Registrar fallos. Permitir reintentos sin sobrescribir modelos, entregas ni la evaluación de diciembre.
- Cerrar tras una comparación final acotada o si el diagnóstico no justifica más complejidad. Entregar a la futura capa de inferencia la receta recomendada, esquema, cortes, tratamiento de ausencias y limitaciones.
- El diagnóstico justificó incluir las cinco familias. Ver [tareas y evidencia](tasks.md). Agentes y microservicios quedan para la etapa siguiente.

### Concreción de la ronda tras 6.1

- La exposición desconocida agrupó más errores que el rechazo en ambos meses. Contrastar también el producto de probabilidades, previa conciliación de todos los positivos.
- Presupuesto de esta ejecución · Un control y diez variantes por escala. Sin búsqueda de hiperparámetros. Mantener parámetros, particiones y semillas de v1.
- Comparar pagos, cliente, respuesta, adición, sustitución, categoría nativa, retirada conjunta, dos etapas, combinación completa y combinación reducida. Confirmar todas para poder medir cambios de orden.
- Criterio conservador de esta ronda · Recomendar una sustitución solo con diferencias positivas respaldadas por el intervalo pareado en ambos meses y revisión de negocio. Ordenar por la menor ganancia mensual y, en empate, por variables y tiempo. El criterio no define una meta comercial.
- No sumar mejoras de distintas familias. El diagnóstico describe poblaciones aproximadas, no identifica errores corregibles individualmente.
