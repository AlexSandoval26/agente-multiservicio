# Proceso de construcción y resultados

- EDA inicial ejecutado. Modelo y agente pendientes.
- Documento vivo: completar al ejecutar cada incremento, con referencias a evidencia.
- Máximo: **15 páginas de texto**, excluyendo anexos, imágenes y tablas.
- Verificar la paginación al exportar.
- Mantener síntesis y no completar secciones con resultados supuestos.

## 1. Problema y alcance

- Apoyar la cobranza con un modelo de aceptación de opciones para el mes siguiente.
- Integrar sus resultados con un prototipo agéntico.
- Alcance vigente: [product.md](product.md).

## 2. Método y herramientas

- Método: SDD incremental con especificación, plan y tareas por feature.
- Implementar y validar cada incremento con evidencia.
- Herramientas: Codex y VS Code.
- Modelo de desarrollo: GPT-6.1 Sol, razonamiento High, según lo indicado por el usuario.
- Entorno: Linux.
- Paquetes Python: uv para gestionar dependencias y fijar versiones.
- Configurar cada servicio durante su implementación.
- Revisión del usuario antes de aplicar cambios.
- Documentos cortos; cada servicio con `src/` para código, `tests/` por componente y ejecución local.
- Codex apoya la construcción; proveedor de IA del producto pendiente.

## 3. Recorrido hasta ahora

1. Revisamos el enunciado y definimos la aceptación como objetivo de negocio.
2. Acordamos F1 para el modelo; métrica principal del agente pendiente.
3. Simplificamos el repositorio y conservamos los templates SDD.
4. Concentramos conversación y análisis en un agente; propusimos herramientas MCP.
5. Incluimos versionamiento, trazabilidad y monitoreo en el diseño.
6. Acordamos comenzar con un EDA y documentamos su alcance, plan y tareas preliminares.
7. Aprobamos las herramientas y validamos el entorno con datos sintéticos; evidencia en [T02](../specs/001-datos-etiqueta/tasks.md).
8. Ejecutamos el inventario R01 y sus pruebas con pytest; evidencia en [T03](../specs/001-datos-etiqueta/tasks.md).
9. Ejecutamos calidad y cruces candidatos R02; evidencia y pendientes de interpretación en [T04](../specs/001-datos-etiqueta/tasks.md).
10. Generamos estadísticas y gráficos R03 sobre todas las filas, sin deduplicación; evidencia en [T05](../specs/001-datos-etiqueta/tasks.md).
11. Consolidamos el HTML en una tabla por fuente con descripciones del diccionario. Validación en Chromium y evidencia en T05.

12. Completamos T06–T10 con `--findings`. El [informe local](../data/eda/findings.md) enlaza los resultados por etapa.
- Limpieza: eliminados el borrador temporal anterior y el marcador de transferencia de Windows; conservadas las fuentes originales.
- Referencia: [Feature 001](../specs/001-datos-etiqueta/spec.md).

- Propuestas técnicas: [tech.md](tech.md).
- Python seleccionado para EDA; herramientas de los demás componentes pendientes.

## 4. Solución analítica

- EDA ejecutado sobre las fuentes originales, sin recodificar la respuesta ni deduplicar filas.
- Datos: fuentes, calidad, granularidad, etiqueta, corte temporal y prevención de fuga.
- Entrenamiento: baseline, transformaciones, candidatos, parámetros y reproducibilidad.
- Evaluación: particiones, umbral, F1, precisión/recall, comparación y limitaciones.
- Inferencia: calificación del mes no visto, validación de salida y versión utilizada.
- MLOps: registro, productización, despliegue continuo, monitoreo y reversión.
- Completar con evidencia de cada feature.

## 5. Solución agéntica y coordinación

- Estado: implementación pendiente.
- Documentar arquitectura, responsabilidad del agente y coordinación con herramientas MCP.
- Explicar integración con el modelo, flujos proactivos/reactivos, elegibilidad y escalamiento.
- El enunciado solicita una solución multiagente; el diseño inicial acordado usa un agente conversacional.
- Revisar y justificar esa cobertura antes de entregar.
- Una herramienta MCP no equivale a un agente adicional.

## 6. Pruebas y resultados

- Pasaron 28 pruebas sintéticas del EDA. Pruebas del modelo, agente y E2E pendientes.
- Describir perfiles sintéticos, casos, protocolo, métricas y umbrales.
- Incluir resultados del agente y del sistema E2E.
- Cubrir funcionamiento, integración, seguridad, robustez y calidad.
- Registrar fallos y oportunidades de mejora.

## 7. Hallazgos, decisiones y supuestos

- Hallazgo del enunciado: aceptación, aplicación y cumplimiento son eventos diferentes.
- Distinguir esos eventos en datos y reglas.
- Decisiones: SDD incremental, F1, servicios separados y un agente conversacional inicial.
- Propuestas: herramientas MCP y registros correlacionados de interacciones y versiones.
- Supuesto por verificar: datos suficientes para construir etiquetas temporales.
- Supuesto por verificar: estado disponible para validar elegibilidad.
- R04. De 568.251 filas, 19.518 tienen etiqueta 1 e interés sin aceptación y 278.200 tienen 0 con oferta desconocida.
- R05. Se observaron fechas de pago posteriores al mes de corte. Verificar la disponibilidad antes de usar los históricos.
- R06. Hay 336 filas con más de tres opciones registradas. Falta aclarar su relación con el límite de ofertas.
- Evidencia reproducible en `findings.json` y [T06–T10](../specs/001-datos-etiqueta/tasks.md).

## 8. Riesgos y límites

- Fuga temporal y etiquetas incompletas.
- Reglas de espera ambiguas y ofertas no autorizadas.
- Exposición de información y cobertura del requisito multiagente.
- Datos, plataforma y umbrales aún pendientes.
- Rendimiento y preparación operativa sin demostrar.

## 9. Operación en producción

- Estado: pendiente.
- Proponer acceso, despliegue, escalabilidad y monitoreo.
- Incluir alertas, gestión de incidentes y recuperación.
- Para el agente: documentar mecanismos sin implementarlos, conforme al enunciado.

## 10. Conclusiones

- Alcance inicial y método incremental definidos.
- Calidad, impacto, coste y viabilidad de producción pendientes de evidencia.

## 11. Datos adicionales — opcional

- Estado: pendiente.
- Proponer atributos, beneficio esperado, fuente, disponibilidad y coste de obtención.
- Explicar restricciones de uso y viabilidad.
- Mantener esta propuesta separada del modelo, limitado a los datos suministrados.
