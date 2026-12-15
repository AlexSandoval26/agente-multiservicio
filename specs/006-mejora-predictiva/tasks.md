# Tareas — 006 · Mejora predictiva

Autorización del usuario para la 006 completa. Revisar los resultados de cada etapa antes de avanzar.

- [x] T01 / R01 · Reproducir v1 y conciliar huellas, matrices y métricas.
- [x] T02 / R02 · Conciliar errores por dimensión, exposición y evento.
- [x] T03 / R03 · Separar composición y desempeño. Priorizar hipótesis.
- [x] T04 / R04 · Probar señales de pago, cliente, respuesta e interacciones con corte temporal.
- [x] T05 / R05 · Contrastar familias y evaluar la condición del modelo en dos etapas.
- [x] T06 / R06 · Confirmar, simplificar y documentar decisión y límites.

## Evidencia de diagnóstico

- T01 / R01 · [Ronda 25636ae0](../../reports/006-mejora-predictiva/25636ae0dad741e09c63ab8669f777f7/manifest.json). La huella de probabilidades de noviembre y la curva de diciembre concilian. F1 de 0,693456 y 0,673257 al corte de v1. Las pruebas sintéticas rechazan alteraciones de orden y puntuación.
- T02 / R02 · [Eventos](../../reports/006-mejora-predictiva/25636ae0dad741e09c63ab8669f777f7/events.csv). Entre falsos positivos se registran 32.883 y 29.600 exposiciones desconocidas frente a 3.111 y 2.482 rechazos. Entre falsos negativos hay 1.137 y 735 intereses. En el decil más próximo al corte hay 5.467 y 5.035 errores.
- T03 / R03 · [Mezcla](../../reports/006-mejora-predictiva/25636ae0dad741e09c63ab8669f777f7/mix.csv). El F1 ajustado de diciembre queda entre 0,672016 y 0,673613. Ninguna dimensión aislada recupera el F1 de noviembre. No se infiere causalidad.
- [Hipótesis](../../reports/006-mejora-predictiva/25636ae0dad741e09c63ab8669f777f7/hypotheses.csv) · Primero pagos por cobertura. Evaluar exposición por la concentración de errores y cliente por la sensibilidad del control a las demás deudas. La gestión anterior aproxima la población de respuesta. No sumar volúmenes ni interpretarlos como ganancia garantizada. Descartar cambios de umbral sobre diciembre y repetición de los conteos de la 004 sin contraste nuevo.

## Contrastes y cierre

- T04 / R04 · [Cobertura](../../reports/006-mejora-predictiva/a56e0e6d9758414e8a929f62524e4bda/coverage.csv). La tendencia cubre 92,87 % y 90,99 % en noviembre y diciembre. La prioridad frente a otras obligaciones cubre 51,77 % y 50,87 %. La respuesta conocida M−2 solo tiene soporte en octubre dentro del entrenamiento (5,25 %). Excluir M−3 por falta de soporte. Las pruebas perturban meses actuales y futuros, huecos y duplicados. Verifican igualdad de señales. No se reentrenó con fuentes reales perturbadas.
- T05 / R05 · [Comparación](../../reports/006-mejora-predictiva/a56e0e6d9758414e8a929f62524e4bda/comparison.csv). Once diseños en muestra agrupada de 70.696 filas y 350.639 filas completas. Ajustar agosto–octubre, elegir corte en noviembre y trasladarlo a diciembre. [Calibración](../../reports/006-mejora-predictiva/a56e0e6d9758414e8a929f62524e4bda/calibration.csv) del control y del producto de probabilidades.

| Diseño completo | F1 noviembre | F1 diciembre | Lectura |
| --- | ---: | ---: | --- |
| Control | 0,693456 | 0,673257 | EXP-125 reproducida |
| 6.2 · Pagos | 0,694235 | 0,673820 | Ganancia incierta en ambos meses |
| 6.3 · Cliente | 0,695054 | 0,674372 | Mejor familia aislada por ganancia mínima. Incierta en diciembre |
| 6.4 · Respuesta | 0,695140 | 0,673565 | Poco soporte y ganancia incierta en diciembre |
| 6.5 · Adición | 0,693310 | 0,673149 | Sin mejora aislada |
| Sustitución | 0,692055 | 0,670207 | Retirar frecuencia y cambio de cuota perjudica diciembre |
| Categorías nativas | 0,693788 | 0,673717 | Mantener WoE por incertidumbre |
| Retirada conjunta | 0,693914 | 0,673060 | Resultado mixto |
| 6.6 · Dos etapas | 0,693466 | 0,672813 | Brier de diciembre 0,211817 frente a 0,211776 y mayor coste |
| 6.7 · Combinada | 0,697573 | 0,675597 | Mayor ganancia mínima |
| Compacta | 0,697258 | 0,675492 | Alternativa con dos variables menos |

### T06 / R06 · Decisión

- [Recomendar la combinada](../../reports/006-mejora-predictiva/a56e0e6d9758414e8a929f62524e4bda/decision.json) para validación posterior. Diferencia de F1 frente al control e intervalo del 95 % por 1.000 remuestreos de clientes con semilla 42, noviembre +0,004116 [0,002476, 0,005797] y diciembre +0,002340 [0,000755, 0,003924]. Al corte común obtiene 0,697233 y 0,675387.
- En diciembre evita 964 falsos positivos y suma 281 falsos negativos. Entre positivos predichos con exposición conocida la aceptación explícita pasa de 89,24 % a 89,34 %. La brecha F1 de la combinada es −0,000673 en noviembre y +0,021303 en diciembre.
- Conservar las 14 señales de v1 y añadir los cuatro indicadores de pagos, cuatro de prioridad, siete de respuesta y dos interacciones como conjunto. La combinación mide el aporte conjunto. No identifica el efecto marginal de cada columna. Retirar pago anterior y meses observados reduce el F1 en 0,000315 y 0,000105. Los intervalos frente al control no demuestran superioridad sobre la compacta.
- La predicción sobre ambas matrices tardó 7,72 s frente a 3,56 s del control y 7,59 s de la compacta. Son tiempos de una ejecución local, sin preparación. Noviembre intervino en selección y diciembre ya se conocía. Los intervalos no corrigen comparaciones múltiples.
- [Contrato de entrada](../../reports/003-experimentos/artifacts/e585cd54a3f740518ce0c5a16ec77450/artifacts/design.json) · Respetar las 31 columnas y el orden. Usar una fila por ID y mes, [reglas temporales](../../docs/tech.md#diagnóstico-y-contrastes-de-la-006), ausencias numéricas nativas, WoE neutro y parámetros congelados de LightGBM. Clasificar con probabilidad ≥ 0,3439648750719342. Registrar disponibilidad efectiva antes de plantear un reajuste. La ronda conserva receta y evidencia agregada, sin publicar otro modelo.
- Pendiente externo · F1 de enero y confirmación de disponibilidad de las fuentes. La 006 no crea una entrega.

### Verificación

- [Comandos](../../docs/experimentacion.md#mejora-predictiva--006) · El verificador contrastó huellas de código, entregas v1 y v2, desgloses, 22 ejecuciones y 44 filas de métricas con MLflow.
- `uv run --locked --project services/propensity pytest services/propensity/tests -q -W error` · 199 pruebas superadas.
