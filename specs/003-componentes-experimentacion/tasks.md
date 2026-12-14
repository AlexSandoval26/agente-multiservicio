# Tareas — Feature 003

[Requisitos](spec.md) · [Plan aprobado](plan.md)

## Trabajo

- [x] T01 · R01–R02. Resolver el catálogo y comprobar las cuatro huellas.
- [x] T02 · R03–R04. Validar contratos, recetas, columnas y alineación.
- [x] T03 · R05–R07. Ajustar intervalos y codificaciones sin fuga de etiquetas.
- [x] T04 · R08. Comparar ejecución completa y reutilización de pasos.
- [x] T05 · R09–R10. Conservar ejecuciones, fallos y reseñas en MLflow.
- [x] T06 · R11–R12. Probar comparación, recarga y evaluación aislada con datos sintéticos.
- [ ] T07 · R11. Comparar candidatos y variables sobre noviembre con disponibilidad confirmada.
- [ ] T08 · R12. Congelar el candidato y evaluar diciembre.
- [x] T09 · R13. Comparar tres estrategias WoE con intervalos comunes y entrenamiento aislado.
- [x] T10 · R14. Verificar las tablas agregadas y reseñas en MLflow.
- [x] T11 · R19–R20. Resolver periodos y seleccionar filas o clientes en memoria.
- [x] T12 · R21. Separar validación interna, externa y prueba.
- [x] T13 · R22. Comprobar reproducción, aislamiento de caché y trazabilidad en MLflow.

## Evidencia

Desde la raíz, con el entorno bloqueado y los [comandos de la guía](plan.md#ejecución-local).

- **T01** · `catalog cuotas-pagos:v1` verificó los cuatro CSV y los 14 predictores. Las ocho recetas iniciales pasaron la validación de esquema sobre el catálogo local.
- **T02–T04** · Las [pruebas de composición](../../services/propensity/tests/pipelines/test_build.py) cubren unión, orden, aislamiento de particiones, corrupción de caché y cambios de población, semilla y suavizado. Los [casos de WoE](../../services/propensity/tests/transformations/test_encoders.py) verifican la exclusión del cliente completo.
- **T05** · La [prueba de seguimiento](../../services/propensity/tests/tracking/test_runs.py) registró inicialmente tres validaciones, un fallo intencional y una evaluación final sintética. La interfaz respondió por HTTP y la API recuperó los mismos cinco identificadores iniciales tras reiniciar. El servidor emitió una advertencia de obsolescencia de Starlette.
- **T06** · Las [doce recetas](../../services/propensity/tests/modeling/test_models.py) generaron scores finitos sobre el ejemplo sintético. El flujo de MLflow comprobó igualdad exacta de scores al recargar y conservó el umbral al evaluar el candidato congelado.
- **Conjunto del servicio** · 137 pruebas aprobadas con `pytest` y advertencias tratadas como errores. El servidor se comprueba por separado, con dos puertos locales temporales.

Para repetir la prueba de interfaz tras ejecutar pytest, localizar la carpeta temporal `test_lifecycle0/tracking` de esa ejecución y sustituir la ruta en el comando. La base de prueba queda separada de los experimentos reales.

```bash
uv run --locked --project services/propensity python services/propensity/tests/tracking/check_ui.py '<ruta>/test_lifecycle0/tracking'
```

### Ampliación WoE

- **T09 · R13** · [Conciliación con la Spec 002](../../services/propensity/tests/transformations/check_woe.py) sobre 350.639 filas de entrenamiento. Coincidieron cortes, conteos, 146 pesos finitos y el IV de las 14 variables. Ocho categorías sin soporte recibieron peso neutro. La lectura de filas se limitó a entrenamiento.
- **T10 · R14** · La [demostración actualizada](../../README.md#revisar-resultados-en-mlflow) contiene ocho validaciones completadas, un fallo intencional y una evaluación final sintética. La API de MLflow confirmó siete artefactos `woe.csv`. Las pruebas comprobaron las reseñas, la separación de clases, los mapas de cada grupo y la reutilización de intervalos.
- Para repetir la conciliación desde la raíz con la versión validada y su informe local, ejecutar el siguiente comando.

```bash
uv run --locked --project services/propensity python services/propensity/tests/transformations/check_woe.py
```

### Selección en memoria

- **T11 · R19–R20** · [Contratos](../../services/propensity/tests/contracts/test_population_profile.py) y [selección](../../services/propensity/tests/sampling/test_selection.py). La [vista previa](../../README.md#seleccionar-la-población-en-memoria) sobre `cuotas-pagos:v1` con el perfil de ejemplo y semilla 42 seleccionó 38.467 de 192.336 clientes. Conservó 70.696 de 350.639 filas, con 34.048 positivos. Noviembre conservó sus 117.146 filas. Solo se consultaron agregados, sin entrenar modelos reales.
- **T12 · R21** · [Pliegues sintéticos](../../services/propensity/tests/sampling/test_folds.py). Los cinco modos internos se ejecutaron sin cargar la partición externa. Se verificó la separación por cliente en los modos agrupados y el orden cronológico en el temporal.
- **T13 · R22** · [Ejecución y MLflow](../../services/propensity/tests/sampling/test_execution.py). Dos recetas compartieron selección y transformaciones en memoria. Al cambiar la semilla de muestreo cambió la clave de ajuste. Al cambiar las filas de evaluación se omitió la diferencia de F1. La semilla del estimador no cambió la selección.
- Las doce recetas se probaron con una selección sintética con ambas clases por intervalo. En el ejemplo sintético del 20 % quedaron cinco clientes y se detectó separación en WoE clásico. La prueba conserva este caso como fallo esperado.

## Cierre pendiente

- **T07–T08** · Confirmar unidad, interpretación de la etiqueta, disponibilidad al corte y maduración antes de la evaluación real. Acordar el F1 mínimo de negocio.
- Las pruebas sintéticas comprueban el funcionamiento. La mejora predictiva de cada receta queda por medir.
