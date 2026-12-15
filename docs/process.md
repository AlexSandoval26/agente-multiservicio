# Proceso y resultados

El equipo usa **GPT-6.3 Astra Medium** en Codex para el desarrollo. Según la experiencia del equipo, responde más rápido y de forma más concreta.

## 001 · Análisis exploratorio cerrado

El objetivo es estimar la aceptación de opciones de pago durante el mes siguiente y determinar qué información puede consultar el agente. El equipo trabajó por incrementos con Codex y VS Code en Linux.

1. Definimos [alcance y reglas](product.md) y aprobamos el [plan del EDA](../specs/001-datos-etiqueta/plan.md).
2. Contrastamos seis CSV con el diccionario y comprobamos claves, duplicados y relaciones. Tres de doce cruces aumentan el número de filas.
3. Generamos 86 gráficos y tablas por fuente con descripciones. Verificamos los controles en Chromium.
4. Contrastamos la respuesta con los eventos, las fechas de corte y los campos disponibles para el agente.
5. Comparamos poblaciones y verificamos la correspondencia de enero con la plantilla de entrega.

### Decisiones para revisar antes del modelo

- **Etiqueta.** Hay 19.518 positivos de interés sin aceptación y 278.200 negativos con oferta desconocida. Mantuvimos los valores suministrados.
- **Tiempo.** Hay pagos fechados después del mes de corte. Verificar disponibilidad antes de construir variables.
- **Agente.** Hay 336 filas con más de tres opciones registradas. Aclarar el conteo y confirmar la fuente de elegibilidad y vigencia.
- **Entrega.** Los identificadores de enero coinciden con la plantilla en distinto orden. Vincular por clave.

[Pruebas y evidencia](../specs/001-datos-etiqueta/tasks.md) · [Propuestas para el modelo y el agente](recomendaciones.md)

## 002 · Preparación y validación de variables completadas

1. Tras una ejecución preliminar, pausamos el trabajo para revisar el plan. Se aprobó conservar las particiones por versión para comparar algoritmos sobre las mismas filas.
2. Conservamos la respuesta original y separamos entrenamiento, validación, evaluación y enero. Aplicamos el mismo cálculo histórico a los cuatro conjuntos.
3. Excluimos pagos con fechas posteriores al corte y meses con claves históricas ambiguas. Mantenemos las filas objetivo sin historial.
4. Repetimos la preparación con dos tamaños de bloque. Coincidieron el identificador y las huellas. Conciliamos los archivos con las fuentes originales.

La [evidencia de cierre](../specs/002-preparacion-datos/tasks.md) identifica la versión para experimentos. El corte mensual sigue siendo una aproximación a la disponibilidad real.

### Validación estadística antes del modelado

- Fijamos los intervalos sobre entrenamiento y contrastamos los resultados en noviembre. Reservamos diciembre para la evaluación final y estudiamos enero por separado.
- La frecuencia de pagos positivos en seis meses alcanzó el mayor IV en cada mes analizado. Las cuotas medias de tres y seis meses comparten información. Conviene comparar su aporte individual.
- Conservamos todos los predictores. La [matriz de recomendaciones y las pruebas](../specs/002-preparacion-datos/tasks.md#validación-estadística) orientan los experimentos sin anticipar su rendimiento.

## 003 · Componentes y seguimiento cerrados

- Vinculamos `cuotas-pagos:v1` a la publicación validada. Las tres carpetas locales contienen CSV idénticos según `cmp`, con manifiestos distintos. Conservamos su procedencia.
- Probamos las ocho recetas con datos sintéticos. Comprobamos la reutilización de intervalos entre One-Hot y WoE y la reproducción de scores tras recargar el modelo.
- Verificamos el historial de MLflow tras reiniciar. La [evidencia](../specs/003-componentes-experimentacion/tasks.md) distingue las pruebas técnicas de la comparación predictiva pendiente.
- Ampliamos la matriz a doce recetas. Contrastamos el WoE clásico con la tabla de entrenamiento de la Spec 002 y publicamos los mapas en las ejecuciones sintéticas. Las variantes de tabla completa pueden sobreajustar al incluir la etiqueta de cada fila.
- Separamos el perfil de población de las recetas. Con el ejemplo de muestreo por cliente, la [vista previa](../specs/003-componentes-experimentacion/tasks.md#selección-en-memoria) conservó el 20,16 % de las filas de entrenamiento. La proporción de etiqueta 1 pasó de 48,04 % a 48,16 %. Esta comparación describe la muestra y no mide el rendimiento del modelo.

### Primera ronda exploratoria

- Ejecutamos [ocho recetas](../specs/003-componentes-experimentacion/tasks.md#ronda-exploratoria) con una sola selección en memoria. Registramos modelos, reseñas y comparaciones locales en MLflow. Diciembre y enero quedaron reservados.
- LightGBM y CatBoost quedaron separados por 0,00027 de F1 en noviembre. Proponemos verificar la sensibilidad al muestreo antes de optimizar. Falta confirmar disponibilidad y maduración al corte.

### Brechas de generalización

- Completamos las [seis brechas](../specs/003-componentes-experimentacion/tasks.md#brechas-de-generalización) en las ocho ejecuciones a partir de agregados de MLflow. Verificamos que las métricas originales conservaran sus valores y marcas de tiempo.
- El corte seleccionado reduce la brecha de F1 observada en los cuatro modelos de árboles. Mantener las comparaciones a 0,5 y las métricas independientes del corte para interpretar el resultado.

### Cierre de la selección de variables

- [Seis validaciones](../specs/003-componentes-experimentacion/tasks.md#selección-de-variables-históricas) reprodujeron la referencia de LightGBM y contrastaron subconjuntos sobre las mismas filas. EXP-011 mantiene una ventana de seis meses, recencia y cuatro señales recientes.
- Conservamos EXP-011 como referencia de nueve variables. Falta verificar estabilidad fuera de noviembre. La congelación real y la prueba en diciembre quedan para el cierre del modelo.

## 004 · Perfil histórico y WoE

- Conservamos las huellas y el código de la ronda anterior. El cruce de perfiles históricos amplió la cobertura de noviembre del 23,85 % al 66,16 %. La cobertura del ratio fue del 62,98 %. La fuente empieza en julio y la longitud disponible cambia por mes.
- [Seis ejecuciones](../specs/004-ingenieria-variables/tasks.md) reprodujeron EXP-011 y contrastaron los dos predictores, tres políticas WoE y la disponibilidad por sí sola. Conservamos las nueve variables de EXP-011. EXP-015 quedó por debajo y no activó las retiradas individuales.
- Las mediciones siguen siendo exploratorias. Los intervalos mantienen los cortes elegidos en noviembre. La unidad monetaria común y la publicación al cierre requieren confirmación. El objetivo de F1 ≥ 0,715 se verifica externamente en enero.

### 004 · Comportamiento de pago

- Reprodujimos EXP-011 y ejecutamos [nueve contrastes individuales](../specs/004-ingenieria-variables/tasks.md#comparación-de-pagos). El F1 de noviembre pasó de 0,670444 a 0,673505 al añadir la proporción de cuotas cubiertas de otras obligaciones del cliente.
- EXP-028 mejora la precisión y reduce la sensibilidad. La brecha de F1 aumenta. La variable está disponible en el 54,88 % de filas. Antes de adoptar esta candidata conviene distinguir la presencia de otras obligaciones de su comportamiento de pago.
- La publicación de los históricos al cierre sigue siendo un supuesto. No se evaluó diciembre ni se generaron predicciones de enero.

### 004 · Aceptaciones y otras obligaciones

- Tras verificar el respaldo y ensayar la migración, copiamos 30 ejecuciones a cuatro experimentos. Verificamos la correspondencia en un segundo intento y la navegación mediante la API local. Los originales siguen accesibles.
- La comprobación estricta de pandas detectó una opción obsoleta antes del entrenamiento. Se sustituyó por la validación explícita de unicidad. Las [dos rondas](../specs/004-ingenieria-variables/tasks.md#decisión-del-incremento-43) completaron 17 ajustes. Se recargaron los candidatos y se conciliaron ambas tablas.
- Encontramos recurrencia de la aceptación entre clientes expuestos. La aceptación previa no mostró aporte adicional claro al incluir el número de meses expuestos. EXP-037 alcanzó 0,676945 en noviembre. La aplicación previa queda condicionada a confirmar su fecha efectiva. Se mantiene la reserva de diciembre y enero.

### 004 · Cierre de ingeniería de variables

- Auditamos 106 campos de cuatro fuentes y conciliamos 75 ejecuciones. La guía de MLflow documenta los contrastes y el inventario registra los campos excluidos y su motivo.
- [EXP-111](../specs/004-ingenieria-variables/tasks.md#decisión-del-incremento-44) combina producto histórico, mejor gestión y días de mora con la base de EXP-028. Logró 0,689420 en noviembre. Las tres retiradas redujeron el F1. El segmento del perfil quedó fuera de la candidata por aporte incierto.
- Retrasar la aplicación a M−2 redujo el F1. La selección de variables queda documentada. Falta confirmar disponibilidad y evaluar la receta congelada en diciembre. La meta de 0,715 corresponde al OOT de enero.

### 004 · Revisión del IV

- Corregimos la conversión de la máscara booleana de Arrow para reconstruir los históricos. El [mapa de IV y los contrastes](../specs/004-ingenieria-variables/tasks.md#resultados-del-incremento-45) dieron 71 variables y 11 ejecuciones verificadas.
- Se priorizó EXP-125 por F1 y se registró la menor brecha de EXP-124. El segmento de la obligación complementa al producto. Noviembre se usó tanto para comparar recetas como para seleccionar umbrales.

### 004 · Cierre de negocio

- Se verificaron las 14 señales de EXP-125 por mes y grupo, con una revisión de exposición, aceptación explícita, etiqueta suministrada y sensibilidad del F1. La [auditoría](../specs/004-ingenieria-variables/tasks.md#cierre-de-la-feature-004) confirmó la recurrencia de aceptación y detectó divergencias en cambio de cuota, cobertura y segmento.
- Se cierra la selección exploratoria con EXP-125 como candidata para el concurso. El objetivo de negocio y la disponibilidad efectiva de los campos requieren confirmación antes del uso operativo.

### 005 · Selección con noviembre

- Se reprodujeron los tres controles, se compararon tres algoritmos y se ajustaron doce variantes de LightGBM. Una incidencia de publicación de curvas se resolvió recuperando las nueve referencias sin repetir entrenamientos.
- Se confirmaron cinco configuraciones con agosto–octubre completos. La [decisión y evidencia](../specs/005-optimizacion-seleccion-modelo/tasks.md) identifican EXP-125 ajustada por su menor brecha entre las competitivas. EXP-125 base consiguió el máximo F1 y menor coste de inferencia.
- Se conciliaron 26 intentos y pasaron 184 pruebas. La revisión de negocio respalda recurrencia, pagos y mora. Persisten diferencias por oferta y segmento. Diciembre sigue reservado.

### 005 · Cierre y predicción de enero

- El recorrido de inferencia reprodujo exactamente las probabilidades reconstruidas de noviembre. Se registró EXP-125 ajustada como versión 1, sin reentrenar ni cambiar el umbral.
- El [cierre](../specs/005-optimizacion-seleccion-modelo/tasks.md#segundo-incremento--cierre-y-entrega) dejó una sola evaluación de diciembre con F1 de 0,673257 frente a 0,693456 en noviembre. Se conciliaron las 112.549 predicciones de enero y pasaron 187 pruebas.
- La entrega quedó local y fuera de Git. Siguen pendientes la calificación externa y las comprobaciones operativas de fuentes y etiqueta.

### 005 · Reajuste de enero

- Con la entrega original intacta, se incorporaron noviembre y diciembre al entrenamiento de v2. Se conservó el umbral tras revisar los dos meses fuera de sus respectivos ajustes. [Evidencia y comandos](../specs/005-optimizacion-seleccion-modelo/tasks.md#t07--r11--reajuste-para-enero).
- Se verificaron ambos CSV y pasaron 191 pruebas. Cambiaron 4.901 clases en enero. La dirección de la variación de F1 queda pendiente de la calificación externa.

## Próximos incrementos

- Incorporar la calificación externa cuando esté disponible y definir el monitoreo.
- Validar el prototipo conversacional y su integración con casos sintéticos. Revisar el alcance multiagente.
- Documentar operación, costes, riesgos y posibles datos adicionales por separado. Verificar al exportar el límite de 15 páginas de texto, sin anexos, imágenes ni tablas.

### 005 · Formato de Kaggle

Tras el rechazo por columnas se generaron [copias verificadas](../specs/005-optimizacion-seleccion-modelo/tasks.md#r10--copias-de-kaggle) con el nombre original y las columnas de la plantilla. Se conservaron los archivos completos.

### 006 · Diagnóstico y comparación retrospectiva

- Tras autorizarse la feature completa, se reprodujo v1 y se revisó la concentración de errores con exposición desconocida. Se comprobó que todos los positivos tenían exposición conocida antes de probar dos etapas.
- Se corrigieron el uso de etiquetas y meses en MLflow y tipos numéricos Arrow incompatibles con LightGBM. Los intentos fallidos quedaron separados de la ronda completada.
- [Resultados y decisión](../specs/006-mejora-predictiva/tasks.md#t06--r06--decisión) · La combinación de 31 variables mejoró el F1 de ambos meses frente al control con menor sensibilidad en diciembre. Se conservan las entregas anteriores. La calificación externa y los retrasos de disponibilidad siguen pendientes.

## 007 · Consulta local de obligaciones y propensión

- **Publicación.** Se eligió la entrega v1 por su trazabilidad y su evaluación independiente. Enero de 2024 define las obligaciones con score. La maestra de diciembre de 2023 aporta el producto observado. Las 195 obligaciones sin producto conservan su score. [Conciliación de la entrega](../specs/007-consulta-obligaciones-propension/tasks.md)
- **Servicio.** FastAPI y MCP comparten un proceso local y consultan el último lote publicado en SQLite. La importación manual es atómica y se puede repetir. Esto permite atender consultas con el modelo y MLflow detenidos. [Diseño y operación](tech.md#consulta-local--007)
- **Acceso.** La primera demostración vinculaba un token a un solo cliente. Se retiró esa configuración para permitir consultas por cliente desde la red habilitada. El servicio escucha en localhost. En un futuro despliegue, cualquier consumidor con acceso de red podrá consultar la cartera publicada.
- **Identificación.** Se conservó la clave de cliente, obligación original y obligación actual porque ambos números pueden repetirse. La consulta exacta recibe un único `obligacion_id`. Si el agente conoce uno de los números, puede buscarlo directamente. Ante varias coincidencias recibe `409 obligacion_ambigua` y las referencias candidatas para aclarar la elección. [Pruebas de los dos tipos de búsqueda](../specs/007-consulta-obligaciones-propension/tasks.md#t05--r09--consulta-por-número)
- **Monitoreo acordado.** El historial permite saber qué se consultó, por qué interfaz, qué estado devolvió y qué resultado recibió el consumidor. Al cambiar el lote se puede reconstruir la respuesta anterior. Los fallos de SQLite quedan en el registro técnico. [Pruebas del historial y reproducción](../specs/007-consulta-obligaciones-propension/tasks.md#reproducción)
- **Pendientes.** Quedaron para otro incremento el flujo conversacional, la plataforma de despliegue y la actualización automática de resultados al registrar un modelo.

## 008 · Dataset y validación inicial

- Se generó un JSON reproducible con 17 conversaciones sintéticas en siete familias. El contrato registra expectativas y criterios pendientes por turno.
- Pasaron nueve pruebas del dataset y del comparador con eventos de control. La [evidencia y los comandos](../specs/008-agente-conversacional/tasks.md) quedan vinculados a R01–R04.
- El siguiente incremento integrará el agente con el contrato de evaluación y deberá obtener evidencia de conversaciones ejecutadas.

## 008 · Primer flujo del agente

- El agente consulta saldos sintéticos y conserva la selección de obligación por sesión. Los eventos de LangGraph permiten contrastar los tres turnos de E05 con el dataset.
- Las pruebas locales verificaron el flujo con modelo simulado, los callbacks de Gradio, el aislamiento de sesiones y la repetición de turnos.
- Gemma 4 gratuito recibió HTTP 429 en los tres turnos de la ejecución con OpenRouter. La comparación de modelos queda pendiente. [Evidencia y reproducción](../specs/008-agente-conversacional/tasks.md#segundo-incremento--primer-flujo-del-agente)

## 008 · Decisión de cobranza y sondeo proactivo

- El dataset v2, el evaluador y la política sintética verifican E02, tres variantes de E03 y E05. Se corrigieron los falsos positivos por ofertas incorporadas solo al texto e importes o cortes alterados.
- La carga de contexto concilió las 112.549 claves de enero en una copia SQLite. Gradio verificó el sondeo por MCP y el traslado simulado tras priorizar una obligación distinta de la que tenía el score mayor.
- La [evidencia de reproducción](../specs/008-agente-conversacional/tasks.md#decisión-de-cobranza-y-sondeo-proactivo) conserva comandos y resultados. El corte operativo, la fuente de elegibilidad y la evaluación de modelos alojados siguen pendientes.

## 008 · Consulta histórica por MCP

- Gradio consulta por modalidad e ID enmascarado una publicación de enero de 2024. Los scores corresponden a v1 y los saldos de capital disponibles conservan su corte de diciembre. La aplicación usa una base de sesiones y conserva la evidencia de LangGraph y MCP.
- El recorrido integrado verificó selección entre varias obligaciones, saldo al corte, sondeo sin oferta vigente, cierre por rechazo, ID ausente y caída de MCP. Las pruebas sintéticas verificaron también la oferta vigente y el cierre tras confirmar el traslado local. [Ejecución y evidencia](../specs/008-agente-conversacional/tasks.md#verificar-la-consulta-histórica)
- Este incremento empezó con interpretación local. El incremento posterior conectó la orientación de Gradio a OpenRouter. La fuente de elegibilidad vigente y la publicación de v2 quedan pendientes.

## 008 · Interpretación con OpenRouter en Gradio

- El registro del incidente mostró que «Si transladame» quedó fuera de alcance por el clasificador local. MCP devolvió contexto y elegibilidad sin verificar. La sesión quedó abierta y sin comprobante.
- El nodo de orientación usa ahora OpenRouter con mensaje redactado, estados recientes y posiciones. LangGraph controla la autorización, el traslado y el cierre. Las ofertas siguen sujetas a evidencia de elegibilidad.
- Nemotron gratuito interpretó la frase del incidente en la prueba de Gradio con un cliente sintético. Se verificaron dos aceptaciones con comprobante, una negativa, una ambigüedad y un intento de manipulación. [Evidencia](../specs/008-agente-conversacional/tasks.md#validar-openrouter-en-gradio)

## 008 · Mensaje de apertura proactiva

- La apertura usa el tipo de obligación disponible y sus últimos cuatro dígitos. Si MCP confirma una opción, el mensaje incluye su estado y explica qué puede revisar el gestor. El chat omite los importes, las comparaciones de cuota y los códigos internos.
- Con elegibilidad sin verificar, la apertura invita a revisar las alternativas disponibles y pide autorización expresa para el traslado. El contexto disponible queda en el comprobante local.
- Pasaron 13 pruebas de conversación. Los recorridos de Gradio verificaron la [opción preaprobada sintética](../reports/008-agente-conversacional/sondeo-apertura-e2e.json) y el [sondeo histórico con OpenRouter](../reports/008-agente-conversacional/sondeo-apertura-historico.json).

## 009 · Evaluación con clientes preseleccionados

- Fijamos dos perfiles enmascarados de enero de 2024 y conservamos las 18 variantes de la 008. El control local pasó 15. Las tres pendientes corresponden a reglas de acuerdos, alternativas tras rechazo y recurrencia.
- El agente redacta con plantillas versionadas, valida la salida del LLM y resuelve localmente los marcadores. Gradio verificó el saldo al corte y la API verificó el traslado idempotente con comprobante de prueba.
- Con los reintentos, Nemotron completó los 15 casos ejecutables y pasó 14. El segundo turno de recuperación de E06 falló por interpretación. Gemma siguió limitado por HTTP 429. El enrutamiento gratuito de OpenRouter pasó 3 casos con modelos variables por llamada. [Evidencia y reproducción](../specs/009-cierre-evaluacion-agente/tasks.md).
- El [informe ejecutivo](../reports/009-cierre-evaluacion-agente/documento-tecnico.pdf) conecta la decisión de cobranza con las capacidades demostradas, sus resultados y las condiciones para un piloto. Se conciliaron los resultados por caso y se verificó la exportación en siete páginas de informe y tres anexos.

## 010 · Arranque de la demo

- Agregamos Compose y un script Bash para iniciar el agente y MCP con sus dependencias fijadas y sus bases SQLite en directorios locales.
- Bash verificó Gradio, las consultas MCP y la recuperación de la sesión tras reiniciar. Las pruebas confirmaron el arranque individual y el cierre de ambos procesos.
- En Compose se construyeron ambas imágenes y se verificaron Gradio, la consulta MCP y la recuperación de la sesión tras recrear los contenedores. Se verificó la configuración local del túnel SSH y queda pendiente el acceso mediante una instancia EC2. [Evidencia, reproducción y pendientes](../specs/010-arranque-servicios/tasks.md).

## 011 · Guía del repositorio y demo de cobranza

- El [README](../README.md) prioriza el arranque y los servicios. Los comandos de propensión y MLflow quedaron en la [guía de experimentación](experimentacion.md), con sus referencias actualizadas.
- La demo incorporó una paleta amarilla, negra y blanca, con controles de sesión y chat en su orden habitual. Se corrigió la activación del botón de inicio al cambiar el ID.
- Las pruebas verificaron escritorio y móvil, además de los flujos reactivo y proactivo con datos sintéticos. [Resultados y reproducción](../specs/011-readme-y-demo/tasks.md).

## 012 · Informe técnico de propensión y cobranza

- El [informe](informe-tecnico.md) sigue una obligación desde el CSV de enero hasta el comprobante simulado. La conciliación enlazó el score publicado, la selección del agente, las consultas MCP y el evento de traslado.
- Se reconstruyó el fallo de recuperación de E06 tras perder el contexto. La propuesta de evaluación distingue si el cliente ya había visto la lista de obligaciones.
- Pasaron 14 pruebas de conversación y 17 de evaluación. Se renderizaron nueve diagramas y dos gráficos. Queda pendiente la revisión de los lectores técnicos y de negocio. [Fuentes, comandos y resultados](../specs/012-informe-tecnico/tasks.md).

### 012 · Segunda edición centrada en opciones de pago

- La primera lectura independiente interpretó la priorización como propósito principal. La segunda edición presenta el método de desarrollo, explica el ajuste del modelo y distribuye la arquitectura en cinco vistas. Los flujos parten de la validación de opciones de pago.
- Un segundo lector sin contexto identificó el propósito y planteó una duda sobre la prioridad entre vigencia y propensión. El control sintético confirmó que una deuda con vigencia sin verificar puede ganar por puntuación frente a otra con opción vigente. Corresponde a negocio revisar esa prioridad.
- Se verificaron diez diagramas, dos gráficos y 45 referencias. Pasaron 31 pruebas. [Resultados de la segunda edición](../specs/012-informe-tecnico/tasks.md#segundo-incremento--resultados)

### 012 · Tercera edición con desarrollo del modelo

- Se reconstruyó el entrenamiento desde la muestra de 38.467 clientes hasta la confirmación con 192.336. La edición explica el propósito de las 14 variables y cómo se eligieron los hiperparámetros.
- El inventario de MLflow permitió distinguir las ejecuciones de selección, evaluación y diagnóstico. La comparación de noviembre muestra por qué se eligió la variante con menor brecha pese a su mayor tiempo de inferencia.
- Se verificaron las cifras originales, las figuras y el recorrido desde la entrega por lote hasta la consulta del agente. [Evidencia de la tercera edición](../specs/012-informe-tecnico/tasks.md#tercer-incremento--resultados)

## 013 · Optimización final y entrega v3 local

- La ronda seleccionó la familia `aumento` con cuatro señales relativas: crecimiento de cuota, relación con la mediana, salto frente al promedio y capacidad de pago. `lightgbm47` ganó a la combinada en noviembre y diciembre con intervalos pareados positivos.
- Se reconstruyó enero con las 31 variables 006 y las cuatro señales. El reajuste usó agosto–diciembre con 47 hojas, 200 árboles y tasa 0,05. El corte de noviembre quedó en 0,3386749881891881.
- La entrega local v3 conserva 112.549 IDs en el orden de la plantilla y contiene 79.619 clases positivas. La versión 3 quedó registrada en MLflow y se conciliaron las diferencias frente a v1 y v2.
- La disponibilidad efectiva de las entradas sigue pendiente de confirmación operativa. V3 no sustituye las entregas anteriores ni el lote publicado del agente.
- Pasaron 203 pruebas de propensión. [Comando, evidencia y pendientes](../specs/013-optimizacion-final-propension/tasks.md).

## 014 · Presentación final HTML

- Se aprobó una presentación de 14 diapositivas y 15 minutos. El bloque directivo ocupa 5 minutos y el técnico 10 minutos.
- El bloque directivo presenta las dos soluciones con qué se hizo, por qué se hizo y para qué sirve. El técnico conserva arquitectura, datos, modelo, agente, evaluación, operación y límites.
- El generador reutiliza los cuatro gráficos existentes y los incrusta en [docs/presentacion.html](presentacion.html). La salida queda accesible desde el repositorio.
- Pasaron la generación, la verificación de duración y contenido, y la renderización en Chromium sin desbordamiento.
- [Especificación, plan, tareas y evidencia](../specs/014-presentacion/tasks.md).
- En la revisión de contenido se distinguieron los cambios de distribución, la brecha de generalización y la caída de F1 en diciembre. Se documentaron los contratos entre servicios y los límites de los casos simulados.
- Se contrastaron cifras, se recalcularon métricas de diciembre y se comprobó la presentación en tres resoluciones. [Validación de la revisión](../specs/014-presentacion/tasks.md).
- La revisión narrativa parte de las tres obligaciones de la demo. La ambigüedad de la etiqueta y la vigencia sin verificar motivan la separación entre prioridad y acción. El bloque técnico reconstruye el traslado y distingue los controles sintéticos de las pruebas históricas.
- El verificador comprueba la ubicación de las evidencias por etapa. [Recorrido y validación](../specs/014-presentacion/tasks.md#recorrido-de-una-gestión-de-cobranza).
- Con el contexto de negocio confirmado, la apertura pasó a explicar la priorización por exposición y probabilidad de pago. El caso de tres obligaciones cierra el bloque ejecutivo y conecta con la arquitectura.
- Se distinguieron las reglas de opciones y acuerdos. La comparación de aceptaciones efectivas con igual volumen de gestiones se plantea para un piloto futuro. La demo no modifica la priorización del banco.
- El guion aprobado separa el valor para el gestor, la demostración de Gradio, el desarrollo guiado por especificaciones y la política del agente. La evidencia histórica se distingue de las capturas sintéticas.
- En la prueba local el agente consultó un saldo y completó un traslado proactivo simulado. El traslado reactivo sigue pendiente. [Guion, capturas y reproducción](../specs/014-presentacion/tasks.md#guion-y-demostración-de-gradio).
- En la 014 se separó la selección proactiva previa al turno de la interpretación del LLM, el enrutamiento de LangGraph y la ejecución del traslado por la aplicación. La presentación cierra con seis grupos de propuestas para el piloto. [Evidencia](../specs/014-presentacion/tasks.md#diagramas-y-propuestas-de-evolución).
