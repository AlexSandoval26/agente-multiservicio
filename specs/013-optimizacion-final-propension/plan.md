# Plan — 013 · Presión financiera y aceptación

- Estado · Alcance y plan aprobados. [Requisitos](spec.md) y [tareas](tasks.md).

## Diseño propuesto

- R01 · Reutilizar la reconstrucción y huellas de 006 sobre la población completa. Verificar combinada y compacta. Examinar errores según carga y cumplimiento anterior.
- R02 · Comparar la última cuota con media y mediana de M−2 a M−6, pagos habituales, esfuerzo reciente y obligaciones observadas. Cruzar mora y saldos previos con el último perfil admisible en seis meses. Distinguir cuotas de pagos y valores desconocidos. El 50 % es una hipótesis descriptiva. El ingreso es estimado. Analizar egresos más cuotas solo como escenario por posible doble conteo.
- R03 · Aplicar las estadísticas de 002 antes de ajustar variantes. Usar intervalos aprendidos en entrenamiento, analizar cobertura por mes y revisar asociaciones entre expuestos. Evitar seleccionar por un IV aislado.
- R04 · Mantener el protocolo de 006, WoE cruzado en cinco grupos por cliente, semilla 42. Explorar familias por separado. Elegir en noviembre entre adición, sustitución y reducción. Contrastar configuraciones de LightGBM, CatBoost y XGBoost, mayor peso reciente y promedio de probabilidades. Usar el mayor corte óptimo de noviembre y contrastar con el corte común. Diciembre solo contrasta las decisiones.
- R05 · Comparar con 1.000 remuestreos pareados por cliente al 95 %. Exigir límites inferiores positivos ambos meses y coherencia de negocio. Para añadir complejidad exigir respaldo también frente a la alternativa simple. Describir incertidumbre por búsqueda múltiple.
- R06 · Conservar entregas previas. Sin mejora respaldada o sin fechas y unidades verificables, omitir v3. Si procede, reajustar con agosto–diciembre y verificar la entrega según 005.

## Tecnologías y ejecución local

Linux, uv, dependencias bloqueadas en propensity. Comandos por lotes, sin servicios adicionales. Aislar componentes sin extensión como en 006. Registrar agregados y huellas en MLflow. Ver comandos en tareas.

## Validación y operación

Probar perturbaciones temporales, ausencias, denominadores, duplicados, usuarios con varias obligaciones y conciliación de las métricas. Detener ante diferencias de referencia. No publicar ni cambiar la demo. Registrar decisiones, limitaciones y evidencia por etapa.
