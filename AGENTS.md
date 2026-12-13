# Instrucciones para Codex

## Comunicación y documentación

- Trabajar en español y mantener el repositorio simple y fácil de leer.
- Preferir viñetas, frases cortas y una idea por punto, tanto en documentos como en respuestas.
- Usar secciones breves y evitar párrafos extensos y repeticiones.
- Usar tablas solo cuando faciliten una comparación.
- Distinguir requisitos confirmados, propuestas y pendientes.
- No inventar datos, reglas, umbrales ni resultados.

## Revisión y alcance

- Presentar los cambios al usuario antes de crear, modificar o eliminar archivos.
- Esperar su revisión y autorización.
- Una autorización explícita cubre los cambios necesarios dentro del alcance revisado. No pedirla de nuevo para ese mismo alcance.
- No agregar documentos, dependencias, servicios o features fuera del alcance autorizado.

## SDD incremental

- Leer README.md, docs/product.md, docs/tech.md y la especificación activa antes de trabajar.
- Usar specs/templates/: especificación, plan y tareas.
- Completar cada etapa progresivamente, sin anticipar decisiones.
- Interpretar indicaciones generales como «continuemos» o «continuemos con la implementación» como permiso para avanzar solo a la siguiente etapa pendiente. Si falta una aprobación, detenerse en esa revisión.
- Presentar el plan al usuario y esperar su aprobación explícita antes de escribir código, ejecutar tareas del plan o generar datos de la feature.
- La aprobación del plan cubre la implementación y las verificaciones previstas. Si cambia el alcance, presentar los cambios y esperar su aprobación antes de ejecutarlos.
- Vincular requisitos, tareas y evidencia de validación.
- Mantener el alcance en docs/product.md y el diseño vigente en docs/tech.md.
- Actualizar docs/process.md al cerrar un incremento relevante.
- Registrar pasos, hallazgos, decisiones, riesgos y evidencia; evitar duplicar logs.
- Limitar el informe final a 15 páginas de texto, excluyendo anexos, imágenes y tablas.
- Verificar la paginación al exportar.

## Desarrollo y validación

- Realizar las revisiones, análisis e implementaciones mediante código reproducible.
- Obtener hallazgos y conclusiones de los resultados de ejecutar ese código, no de la inspección manual o el criterio del agente por sí solos.
- Conservar el código y la evidencia de ejecución que sustentan cada conclusión; no presentar resultados sin ejecutar.
- Trabajar en Linux; los lenguajes y herramientas de ejecución siguen pendientes.
- Usar uv para gestionar dependencias y fijar versiones de los componentes Python.
- Mantener manifiestos y archivos de bloqueo bajo control de versiones cuando se implementen.
- Separar microservicios en services/<nombre>/, con configuración y dependencias propias.
- Agrupar el código por función en services/<nombre>/src/ y reflejar esas carpetas en services/<nombre>/tests/.
- Mantener los comandos de entrada en la raíz de src/ y las utilidades comunes en src/shared/. Crear carpetas solo cuando tengan contenido.
- Mantener configuración, manifiestos y archivos de bloqueo en la raíz de cada servicio.
- Contemplar ejecución local individual y conjunta.
- Crear carpetas al implementar la feature autorizada.
- Ejecutar verificaciones pertinentes y comunicar resultados y limitaciones.
- Mantener credenciales y datos personales fuera del repositorio.
