# 001 · Análisis exploratorio de datos

**Cerrada.** Se cumplieron R01–R06 con las limitaciones registradas en [tareas y evidencia](tasks.md).

## Objetivo y alcance

Evaluar si las fuentes suministradas permiten estimar aceptación por obligación y mes y contextualizar al agente. Conservar los originales y distinguir aceptación, aplicación y cumplimiento.

El [plan](plan.md) transforma los CSV y el diccionario de `data/raw/` en informes agregados locales. La selección definitiva de variables, el entrenamiento, la inferencia y la implementación del agente quedan fuera de este incremento.

## Criterios de aceptación

| Requisito | Resultado exigido |
| --- | --- |
| R01 · Estructura | Inventariar archivos, columnas, tipos y diferencias con el diccionario. |
| R02 · Calidad | Medir faltantes, duplicados, inconsistencias, cobertura y cardinalidad de los cruces. |
| R03 · Distribuciones | Resumir frecuencias y extremos sin eliminarlos. Mostrar cada fuente, incluso sin gráficos, con descripciones y exclusiones. Permitir expandir y contraer todas las secciones y reajustar gráficos al reabrirlas. |
| R04 · Respuesta | Contrastar balance, asociaciones y ambigüedades sin recodificar ni atribuir causalidad. |
| R05 · Tiempo | Documentar cobertura, evolución, riesgos de fuga y disponibilidad por confirmar. |
| R06 · Agente | Contrastar campos y necesidades de producto sin deducir elegibilidad. |

## Evaluación y límites

Cada hallazgo debe poder rastrearse hasta su población, fuente, código y resultado. Validar cálculos con casos sintéticos y distinguir hechos de propuestas.

El cierre cubre el diagnóstico. Las [decisiones pendientes](../../docs/process.md) condicionan el uso posterior de los datos.
