"""Genera la presentación HTML autónoma de la Feature 014."""

import base64
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
FIGURES = ROOT / "docs" / "figuras"
OUTPUT = ROOT / "docs" / "presentacion.html"


def chart(name):
    data = (FIGURES / name).read_bytes()
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def table(header, *rows):
    def row(values, tag):
        return "<tr>" + "".join(f"<{tag}>{v}</{tag}>" for v in values) + "</tr>"

    return ("<table><thead>" + row(header, "th") + "</thead><tbody>"
            + "".join(row(values, "td") for values in rows) + "</tbody></table>")


def metrics(*items):
    return '<div class="metrics">' + "".join(
        f"<div><strong>{value}</strong>{label}</div>" for value, label in items
    ) + "</div>"


def flow(*items):
    return '<div class="flow">' + "".join(
        f"<div><b>{title}</b>{detail}</div>" for title, detail in items
    ) + "</div>"


def figure(name, description):
    return (f'<figure class="chart" data-chart="{name}">'
            f'<img src="{chart(name)}" alt="{description}"></figure>')


def split(left, right):
    return f'<div class="split"><div>{left}</div><div>{right}</div></div>'


def diagram(key, label, parts, width=1200, height=372):
    return (
        f'<figure class="diagram" data-map="{key}"><svg role="img" aria-label="{label}" '
        f'viewBox="0 0 {width} {height}"><defs>'
        f'<marker id="arrow-{key}" markerWidth="6" markerHeight="6" refX="5" refY="3" '
        'orient="auto-start-reverse"><path fill="#39736e" d="M0 0L6 3L0 6Z"/></marker>'
        f'</defs>{"".join(parts)}</svg></figure>'
    )


def label(x, y, text, size=17, bold=False):
    weight = 700 if bold else 400
    return (f'<text x="{x}" y="{y}" text-anchor="middle" dominant-baseline="central" '
            f'font-size="{size}" font-weight="{weight}">{text}</text>')


def box(x, y, width, height, title, detail="", style="light"):
    center = x + width / 2
    middle = y + height / 2
    return (f'<g class="{style}"><rect x="{x}" y="{y}" width="{width}" height="{height}" rx="9"/>'
            + label(center, middle - (11 if detail else 0), title, 18, True)
            + (label(center, middle + 12, detail, 16) if detail else "") + "</g>")


def link(key, path, both=False, dashed=False):
    arrow = f'url(#arrow-{key})'
    start = f' marker-start="{arrow}"' if both else ""
    dash = ' stroke-dasharray="6 4"' if dashed else ""
    return (f'<path d="{path}" fill="none" stroke="#39736e" stroke-width="2.2" '
            f'marker-end="{arrow}"{start}{dash}/>')


def conversations():
    pro = diagram("pro", "Flujo proactivo desde el filtro hasta el traslado o el cierre", [
        box(4, 2, 572, 43, "Proactivo · El agente inicia el sondeo", style="dark"),
        link("pro", "M290 45V65"),
        box(55, 67, 470, 56, "Filtrar por propensión y restricciones", "Elegir la mayor puntuación entre las permitidas"),
        link("pro", "M70 123V161"),
        link("pro", "M295 123V161"),
        label(158, 142, "Sin prioridad única", 16),
        label(407, 142, "Una prioridad clara", 16),
        box(4, 163, 239, 56, "Abstenerse", "Admitir consultas", "gray"),
        box(261, 163, 315, 56, "Abrir conversación", "Verificar vigencia antes de ofertar", "teal"),
        link("pro", "M419 219V246H86V268"),
        link("pro", "M290 246V268"),
        link("pro", "M419 246H491V268"),
        box(4, 270, 164, 56, "Rechazo", "Cerrar sondeo", "gray"),
        box(181, 270, 214, 56, "Interés", "Pedir autorización", "gold"),
        box(408, 270, 168, 56, "Autoriza", "Trasladar al gestor", "teal"),
        link("pro", "M288 326V351H175V248", dashed=True),
        label(382, 352, "Esperar respuesta", 16, True),
    ], 580)
    reactive = diagram("react", "Flujo reactivo desde la solicitud hasta el siguiente turno", [
        box(4, 2, 572, 43, "Reactivo · El cliente inicia la consulta", style="dark"),
        link("react", "M290 45V65"),
        box(55, 67, 470, 56, "Interpretar la solicitud", "Identificar la obligación a la que se refiere"),
        link("react", "M70 123V161"),
        link("react", "M312 123V161"),
        label(164, 142, "Referencia ambigua", 16),
        label(416, 142, "Deuda identificada", 16),
        box(37, 163, 224, 56, "Pedir aclaración", "Esperar la selección", "gold"),
        box(282, 163, 294, 56, "Consultar contexto", "Recuperar datos de la obligación", "teal"),
        link("react", "M37 191H16V95H53", dashed=True),
        link("react", "M429 219V245H159V268"),
        link("react", "M429 245V268"),
        box(38, 270, 234, 56, "Consulta de saldo", "Indicar importe y corte"),
        box(285, 270, 291, 56, "Solicitud de alternativas", "Verificar elegibilidad y restricciones"),
        link("react", "M155 326V336H16V191", dashed=True),
        link("react", "M430 326V336H16V191", dashed=True),
        label(289, 355, "Validar, responder y esperar el siguiente turno", 16, True),
    ], 580)
    return f'<div class="cycles">{pro}{reactive}</div>'


def architecture():
    return diagram("system", "Cálculo mensual, publicación y consultas durante la conversación", [
        box(5, 6, 286, 65, "Fuentes históricas", "Pagos, cartera y respuestas", "gray"),
        box(455, 6, 285, 65, "Gradio / API", "Cliente o evaluador", "gray"),
        box(900, 6, 294, 65, "OpenRouter · LLM", "Interpreta la intención", "gold"),
        link("system", "M148 71V141"),
        link("system", "M740 39H835V113H960V141", both=True),
        link("system", "M1080 71V141", both=True),
        label(210, 106, "Historial", 16),
        label(894, 94, "3 · Mensaje", 16, True),
        label(1136, 106, "LiteLLM", 16),
        box(5, 143, 286, 82, "1 · Propensity", "LightGBM puntúa por obligación", "dark"),
        box(455, 143, 285, 82, "2 · Collections MCP", "FastAPI y herramientas MCP", "dark"),
        box(900, 143, 294, 82, "4 · Agente conversacional", "LangGraph dirige cada turno", "teal"),
        link("system", "M291 184H453"),
        label(373, 160, "CSV versionado", 16, True),
        label(373, 205, "Carga por lote", 16),
        link("system", "M898 184H742", both=True),
        label(820, 160, "MCP por HTTP", 16, True),
        label(820, 205, "Consulta y datos", 16),
        link("system", "M148 225V294"),
        link("system", "M598 227V294", both=True),
        link("system", "M1047 227V294", both=True),
        label(218, 260, "Registro", 16),
        label(661, 260, "Lote", 16),
        label(1114, 260, "Estado", 16),
        box(5, 296, 286, 68, "MLflow", "Receta, métricas y versión"),
        box(455, 296, 285, 68, "SQLite de cartera", "Puntuaciones, contexto y consultas"),
        box(900, 296, 294, 68, "SQLite del agente", "Sesiones, eventos y comprobantes"),
    ])


def turn_graph():
    return diagram("turn", "Rutas de LangGraph para un turno de la conversación", [
        box(4, 4, 1192, 52, "LiteLLM conecta con OpenRouter · El LLM devuelve una intención y, si corresponde, la posición de la deuda", style="gold"),
        link("turn", "M297 58V95", both=True),
        box(4, 97, 141, 62, "Recibir", "Mensaje", "dark"),
        link("turn", "M145 128H190"),
        box(192, 97, 211, 62, "Orientar", "Interpretar el turno", "teal"),
        link("turn", "M403 128H475"),
        box(477, 97, 202, 62, "Identificar", "Resolver la deuda", "teal"),
        link("turn", "M679 128H751"),
        box(753, 97, 182, 62, "Contexto", "Consultar MCP", "teal"),
        link("turn", "M935 128H1016"),
        label(976, 107, "Negociar", 15, True),
        box(1018, 97, 178, 62, "Evaluar", "Elegibilidad", "teal"),
        link("turn", "M297 159V239H810V281"),
        label(438, 215, "Sondeo o intención resuelta", 16, True),
        link("turn", "M578 159V226H846V281"),
        label(686, 206, "Falta aclaración", 16, True),
        link("turn", "M880 159V281"),
        label(923, 205, "Saldo", 16, True),
        link("turn", "M1107 159V314H983"),
        box(737, 283, 244, 62, "Preparar", "Generar respuesta"),
        link("turn", "M737 314H650"),
        box(416, 283, 232, 62, "Validar", "Comprobar evidencia"),
        link("turn", "M416 314H329"),
        box(95, 283, 232, 62, "Esperar", "Fin del turno", "dark"),
        link("turn", "M95 314H36V161", dashed=True),
        label(121, 245, "Nuevo turno", 16, True),
        label(121, 264, "si sigue abierta", 15),
    ])


def proposals():
    topics = [
        ("Negocio y modelo", "Confirmar la etiqueta, la disponibilidad efectiva de datos y la calificación externa de enero.", "Medir aceptación y recaudo al sumar la propensión al lote actual."),
        ("Software y MLOps", "Refactorizar con análisis estático.", "Automatizar pruebas y despliegues con CI/CD. Ensayar la reversión."),
        ("IA y AgentOps", "Completar el traslado reactivo y probar caídas.", "Evaluar claridad, tono, fidelidad y utilidad con supervisores."),
        ("Infraestructura y seguridad", "Migrar a una red privada en la nube con infraestructura como código.", "Autenticar, autorizar por cliente y proteger secretos."),
        ("Observabilidad", "Comparar Datadog y otras plataformas con trazas por turno.", "Alertar ante fallos y degradación del modelo."),
        ("Persistencia y auditoría", "Separar eventos en una base no relacional y definir su retención.", "Reconstruir turnos y verificar un único comprobante."),
    ]
    return '<div class="proposals">' + "".join(
        f'<section><h2><span>{i:02d}</span>{title}</h2><ul><li>{first}</li><li>{second}</li></ul></section>'
        for i, (title, first, second) in enumerate(topics, 1)
    ) + "</div>"


def route(number):
    stages = ("Problema", "Valor", "Modelo", "Agente", "Demo")
    index = number - 1
    if number > 5:
        stages = ("Método", "Arquitectura", "Datos", "Modelo", "Agente", "Piloto")
        index = (0, 1, 2, 2, 3, 3, 4, 4, 5)[number - 6]
    labels = [f'<mark>{name}</mark>' if i == index else name for i, name in enumerate(stages)]
    return '<span class="route">' + " › ".join(labels) + "</span>"


def slides():
    pages = []

    def add(seconds, section, title, content, conclusion, source):
        number = len(pages) + 1
        block = "directivo" if number <= 5 else "tecnico"
        pages.append(
            f'<article class="slide" data-slide="{number}" data-block="{block}" '
            f'data-duration="{seconds}"><header>{number:02d} &nbsp; / &nbsp; {section}'
            f'{route(number)}</header><h1>{title}</h1><div class="body">{content}</div>'
            f'<aside>{conclusion}</aside><small>{source}</small></article>'
        )

    add(60, "Bancolombia · Cartera en mora", "Anticipar la aceptación de opciones de pago",
        '<p class="intro">Desde el primer día de mora, Bancolombia busca frenar el atraso y reducir el riesgo de judicialización, castigo y pérdida de capital.</p>'
        + '<div class="signals"><div><h2>Priorización por lotes actual</h2>'
          '<p>Exposición de la deuda <span>+</span> probabilidad de pago</p></div>'
          '<span>+</span><div><h2>Señal propuesta</h2>'
          '<p>Propensión a aceptar una opción de pago el mes siguiente, por obligación</p></div></div>',
        "El objetivo es concentrar la gestión en quienes tienen mayor propensión a aceptar una alternativa y contribuir a frenar el crecimiento de la cartera vencida.",
        "Objetivo de negocio · La integración con el sistema del banco es una propuesta. El impacto en cartera sigue sin medirse.")

    add(60, "Propuesta de valor", "De la lista de prioridades a una gestión personalizada",
        "<p>La exposición y la probabilidad de pago orientan la gestión actual. El modelo de propensión añade una estimación de la respuesta a las alternativas de pago. El agente conversacional la utiliza durante la atención.</p>"
        + flow(("Planificar el lote", "El equipo podría concentrar los contactos en obligaciones con mayor propensión a aceptar una opción."),
               ("Atender al cliente", "El agente identifica la deuda, consulta el saldo y verifica qué alternativas puede comunicar."),
               ("Preparar la revisión", "Cuando el cliente autoriza el traslado, el gestor recibe el contexto y la solicitud para revisar el caso."))
        + "<p><b>Control de la gestión.</b> Cada consulta y decisión deja un registro para comprobar qué información respaldó la respuesta.</p>",
        "Proponemos medir si se consiguen más aceptaciones con el mismo número de gestiones. Primero validamos la señal que usaría el equipo.",
        "Valor esperado · La integración con la priorización del banco y la atención por un gestor real siguen pendientes")

    add(60, "Modelo de propensión", "El modelo detectó el 85,35 % de las respuestas positivas",
        "<p>Analizamos 568.251 registros históricos. Con 14 variables de pagos, mora, producto y gestión estimamos la respuesta por obligación para el mes siguiente.</p>"
        + metrics(("55,59 %", "precisión en diciembre"), ("0,673257", "F1 en diciembre"),
                  ("112.549", "obligaciones puntuadas en enero"))
        + split("<h2>Uso en la gestión</h2><p>En el caso histórico, las tres obligaciones admitían sondeo. El agente seleccionó A por su mayor puntuación.</p>",
                table(("Obligación", "Propensión", "Orden"),
                      ("A", "0,78280", "Primera"),
                      ("B y C", "0,77963", "Empatadas"))),
        "La etiqueta incluye interés sin aceptación. En el caso de A, la vigencia de la oferta era incierta. El agente pidió permiso para una revisión humana.",
        "005 y 012 · Prueba de diciembre de 2023 sobre 100.466 obligaciones · Ejemplo histórico de enero de 2024")

    add(60, "Agente conversacional", "Dos formas de iniciar la gestión de cobranza",
        conversations(),
        "Si falta confirmar la vigencia, el agente propone una revisión sin anunciar una oferta. Solo el sondeo proactivo permite el traslado simulado con autorización.",
        "008 · El traslado reactivo está pendiente. Las flechas discontinuas indican un nuevo turno. Clic en cada flujo para ampliar.")

    add(60, "Demostración integrada", "Así se resuelven una consulta y un traslado en Gradio",
        '<div class="screens">'
        + figure("gradio-reactivo.png", "Reactivo · El cliente pregunta por el saldo y recibe el importe y el corte.")
        + figure("gradio-proactivo.png", "Proactivo · El cliente autoriza el traslado y recibe la confirmación.")
        + '<div><h2>Consulta reactiva</h2><p>«¿Cuánto debo?» El agente consulta la obligación por MCP y muestra el saldo de capital de 75.000 al 31 de diciembre de 2023.</p>'
          '<h2>Sondeo proactivo</h2><p>El agente identifica una opción preaprobada y pide permiso. Tras «Sí autorizo», confirma la recepción por el gestor simulado y cierra el chat.</p></div></div>',
        "En la evaluación histórica con Nemotron, el agente superó 14 de 15 casos evaluables. La recuperación tras una caída requiere corrección.",
        "Capturas ampliables · Prueba local con datos sintéticos e intérprete local    /    009 · Evaluación histórica separada")

    add(60, "Método · Codex y revisión humana", "Desarrollo agéntico guiado por especificaciones",
        "<p>Con el desarrollo guiado por especificaciones (SDD), organizamos el trabajo en incrementos verificables. AGENTS.md definió las convenciones, los límites de actuación de Codex y los puntos de revisión humana.</p>"
        + flow(("Especificar", "El equipo define la necesidad y revisa con Codex los requisitos y los casos de prueba."),
               ("Aprobar", "Codex propone el plan. El equipo revisa el diseño y aprueba el alcance antes de implementar."),
               ("Ejecutar", "Codex implementa las tareas, ejecuta las pruebas y conserva el código y la evidencia."),
               ("Revisar", "El equipo contrasta resultados, registra decisiones y límites, y define el siguiente incremento."))
        + metrics(("14", "incrementos funcionales y documentales"),
                  ("3", "microservicios desarrollados"),
                  ("20", "grupos de experimentos"),
                  ("187", "ejecuciones registradas en MLflow")),
        "Cada incremento vinculó requisitos, tareas y resultados reproducibles. El equipo mantuvo el control de las decisiones técnicas y de negocio.",
        "Evidencia · spec.md, plan.md y tasks.md por incremento · docs/process.md · MLflow incluye repeticiones de controles")

    add(60, "Arquitectura integral", "Del cálculo mensual a la consulta por obligación",
        architecture(),
        "El agente consulta por obligación el lote publicado, sin volver a ejecutar el modelo. Las referencias de consulta permiten reconstruir qué información respaldó la respuesta.",
        "007–010 · Las flechas dobles indican intercambio. El agente pide contexto, saldo o elegibilidad a Collections MCP. Gradio recibe la respuesta.")

    add(75, "Calidad y preparación", "La clave y la etiqueta definieron la población",
        "<p>Auditamos seis fuentes. Tres de doce cruces multiplicaban filas. Fijamos la clave cliente, obligación original, obligación actual y mes. Excluimos del historial los pagos posteriores al corte y los meses ambiguos.</p>"
        + split(table(("Población", "Registros", "Positivos"),
                      ("Etiqueta suministrada", "568.251", "48,00 %"),
                      ("Respuesta explícita", "270.533", "93,61 %")),
                "<p>Encontramos <b>19.518</b> positivos por interés sin aceptación y <b>278.200</b> negativos con oferta desconocida. Filtrar habría cambiado la población.</p>")
        + flow(("Ago–oct 2023", "350.639 filas para entrenar"),
               ("Noviembre", "117.146 para seleccionar"),
               ("Diciembre", "100.466 para evaluar v1"),
               ("Enero 2024", "112.549 para inferencia")),
        "Conservamos la etiqueta y las obligaciones sin historial. Para evitar usar información futura, calculamos las variables con datos anteriores al mes de gestión.",
        "001–002 · Una opción modifica las condiciones del crédito. Un acuerdo compromete un pago dentro de los cinco días tras el contacto.")

    add(75, "Estabilidad e ingeniería de variables", "Las otras deudas aportaron señal sobre la respuesta",
        "<p>La frecuencia de pagos positivos lideró el IV cada mes. En noviembre la tasa positiva fue 30,30 % sin pagos positivos y 62,17 % con pagos positivos en todos los meses observados.</p>"
        + split(figure("variables.png", "Cambio en F1 de cada incorporación respecto a su control")
                + "<p>Para el pago relativo a un mes observamos el mayor cambio frente al entrenamiento. PSI 0,01569 y Jensen-Shannon 0,00282 bits, sin umbral de alerta.</p>",
                table(("Variables acumuladas", "F1 nov."),
                      ("9 de pagos y cuotas", "0,670444"),
                      ("+ Cobertura de otras deudas", "0,673505"),
                      ("+ Producto, gestión y mora", "0,689420"),
                      ("+ Segmento de la obligación", "0,691743"))
                + "<p>Cuotas medias a 3 y 6 meses · Pearson 0,9699 y Spearman 0,9792. VIF sobre 322.218 filas completas (91,89 %).</p>"),
        "Descartamos la frecuencia de pagos parciales y la racha sin cubrir la cuota porque los intervalos del 95 % de la diferencia de F1 incluían cero. La receta con segmento pasó a selección con 14 variables.",
        "002–004 · IV y WoE · Exploración sobre el 20 % de clientes de entrenamiento con umbral propio por configuración")

    add(75, "Experimentación y selección", "La menor brecha de F1 inclinó la decisión",
        "<p>Comparamos LightGBM, CatBoost y XGBoost en 9 referencias. Tras 12 ajustes, reentrenamos 5 finalistas con 350.639 filas de agosto a octubre y validamos con 117.146 de noviembre.</p>"
        + split(figure("algoritmos.png", "Exploración inicial de ocho configuraciones con dos umbrales"),
                "<h2>LightGBM · 14 variables</h2>"
                + table(("Árboles", "F1 nov.", "Brecha"),
                        ("100", "0,693590", "0,001316"),
                        ("300", "0,693456", "0,000592"))
                + "<p>La ventaja de 0,000134 de la base fue incierta. En 1.000 remuestreos por cliente, el IC del 95 % fue de −0,000675 a +0,000881.</p>"),
        "Aceptamos mayor tiempo de inferencia (1,92 s frente a 0,49 s) por la menor brecha. Congelamos 31 hojas, 300 árboles, tasa 0,03 y umbral 0,346636.",
        "003 · Exploración inicial en la figura    /    005 · Confirmación en la tabla · Brecha absoluta entre entrenamiento y noviembre")

    add(75, "MLOps y prueba temporal", "Congelamos v1 antes de evaluar diciembre",
        "<p>El F1 pasó de 0,694049 en entrenamiento a 0,693456 en noviembre. En diciembre cayó 0,0202 hasta 0,673257. El ROC-AUC fue 0,719236.</p>"
        + split(figure("propension.png", "F1 de las variantes de LightGBM en selección y evaluación")
                + "<p>El corte de 0,346636 superó al de 0,5 por 0,051666 de F1 en diciembre (0,673257 frente a 0,621591).</p>",
                "<h2>Diciembre · 100.466 obligaciones</h2>"
                + table(("Predicción", "Positivo real", "Negativo real"),
                        ("Positiva", "40.151", "32.082"),
                        ("Negativa", "6.890", "21.343"))
                + "<p>De las 72.233 predicciones positivas, el 55,59 % coincidió con la etiqueta.</p>")
        + "<p>MLflow registró 187 ejecuciones en 20 grupos. Reprodujimos las probabilidades de noviembre y conciliamos las 112.549 claves de enero antes de servirlas por MCP.</p>",
        "Publicamos v1 por su prueba independiente. v2 se reajustó hasta diciembre y cambió 4.901 clases. v3 añadió presión financiera y mejoró en meses ya observados.",
        "005–007 y 013 · La meta de F1 de 0,715 en enero sigue pendiente de calificación externa")

    add(75, "Decisiones del agente", "LangGraph elige la ruta según la intención y el estado",
        turn_graph(),
        "Ante «quiero saber más», el agente pide autorización. Con autorización expresa, la aplicación intenta el traslado. Si recibe el comprobante, cierra la sesión. Si falla, permite reintentar.",
        "008 · Filtro previo al turno en la prueba sintética · 0,92 excluida por restricción · 0,81 seleccionada · 0,50 por debajo del corte de 0,70")

    add(60, "AgentOps y validación", "Evaluamos decisiones, mensajes y efectos del agente",
        split(figure("casos.png", "Resultados de los 18 escenarios por modelo y control local"),
              "<p>Contrastamos acciones, efectos y mensajes con 18 escenarios sobre dos perfiles enmascarados. El control local pasó los 15 evaluables.</p>"
              "<p><b>Nemotron pasó 14 de 15.</b> En E06 interpretó mal el segundo turno tras la caída.</p>"
              "<p><b>Gemma</b> registró 14 fallos HTTP 429. La ruta gratuita logró 3 éxitos con modelos variables.</p>"
              "<p>La API confirmó que repetir un traslado conservaba un único efecto simulado.</p>"),
        "Antes del piloto debemos repetir E06 y actualizar E02 para el traslado reactivo. Tres casos esperan reglas sobre acuerdos, alternativas tras rechazo y recurrencia.",
        "009 · Criterios originales y reintentos    /    012 · Efectos simulados y revisión de E02")

    add(45, "Conclusiones y evolución", "Seis propuestas para avanzar hacia el piloto",
        proposals(),
        "La demo conectó la predicción con una gestión trazable. Proponemos un piloto con revisión humana para comparar las aceptaciones con y sin la nueva señal, a igual volumen de gestiones.",
        "Informe técnico · Evolución futura · Las prioridades, la infraestructura y las herramientas de monitoreo quedan por acordar.")

    return "\n".join(pages)


CSS = """
:root { --ink:#102d37; --teal:#006d68; --gold:#ffd246; --line:#cdddda; }
* { box-sizing:border-box }
body { margin:0; background:#081f2a; font:1.52em/1.3 Arial,sans-serif; color:var(--ink);
       height:100dvh; display:grid; place-items:center; font-variant-numeric:tabular-nums }
.presentation { width:min(100vw,177.777dvh); aspect-ratio:16/9; container-type:size;
                background:#f8faf8; position:relative }
.topbar,.bottombar { height:5cqh; padding:0 4cqw; background:var(--ink); color:white;
                     display:flex; align-items:center; justify-content:space-between; font-size:1.15cqw }
.timer { color:var(--gold); font-weight:bold }
.progress { height:.6cqh; background:#29525c }
.progress__bar { height:100%; background:var(--gold) }
main { height:89.4cqh }
.slide { display:none; height:100%; padding:3.6cqh 4cqw 2cqh; font-size:1.49cqw }
.is-active { display:flex; flex-direction:column; gap:1.4cqh }
.slide header { color:var(--teal); text-transform:uppercase; font-size:1.14cqw;
                letter-spacing:.12em; font-weight:bold }
h1,h2,p,figure { margin:0 }
h1 { font-size:3.05cqw; letter-spacing:-.035em; line-height:1.1 }
h2 { font-size:1.8cqw }
.body,.split>div { display:flex; flex-direction:column; justify-content:space-evenly; gap:1.5cqh }
.body { flex:1 }
.metrics,.flow,.split { display:flex; gap:2cqw }
.metrics>div,.flow>div { flex:1 }
strong { display:block; font-size:3.7cqw; letter-spacing:-.04em; color:var(--teal) }
.flow>div { position:relative; padding:.9cqw; border-top:.32cqw solid var(--teal);
            background:#e5efec; font-size:1.38cqw }
.flow b { display:block; font-size:1.6cqw; margin-bottom:.5cqw }
.flow>div+div::before { content:"→"; position:absolute; left:-2cqw; top:36%; font-size:2cqw }
table { border-collapse:collapse; width:100%; font-size:1.39cqw; line-height:1.26 }
td,th { text-align:left; padding:.78cqw; border-bottom:1px solid var(--line) }
th { background:var(--ink); color:white; font-weight:500 }
td:first-child { font-weight:bold; color:var(--teal); min-width:13cqw }
tr:nth-child(even) { background:#eef4f1 }
aside { background:#dff2ea; border-left:.5cqw solid var(--teal); padding:.9cqw 1.3cqw; font-weight:bold }
small { font-size:1.06cqw; color:#49636a; white-space:pre-wrap }
.split { align-items:center; font-size:1.4cqw }
.split>div:first-child { width:55% }
.split>div+div { flex:1 }
.split td:first-child { min-width:0 }
.split td,.split th { padding:.62cqw }
img { display:block; width:100%; object-fit:contain; max-height:48cqh; cursor:zoom-in }
.chart.large { position:absolute; inset:0; z-index:2; background:white; display:grid; place-items:center }
.chart.large img { max-height:98cqh; cursor:zoom-out }
[data-slide="1"] { background:var(--ink); color:white }
[data-slide="1"] h1 { font-size:3.8cqw; text-wrap:balance }
[data-slide="1"] header,[data-slide="1"] strong { color:var(--gold) }
.route { float:right; font-size:1.12cqw; font-weight:normal; letter-spacing:.02em; text-transform:none; word-spacing:.45cqw }
mark { background:var(--gold); color:var(--ink); padding:.24cqw .6cqw; font-weight:bold }
.signals { display:grid; grid-template-columns:1fr auto 1fr; align-items:center; gap:2cqw }
.signals div { align-self:stretch; padding:1.5cqw; background:#1b3d49; border-top:.3cqw solid #82c9c1 }
.signals div:last-child { border-color:var(--gold) }
.signals h2 { color:#a6e3db; margin-bottom:1cqw; font-size:1.5cqw }
.signals div:last-child h2,.signals span { color:var(--gold) }
.signals p { font-size:1.88cqw }
.signals>span { font-size:3cqw }
.cycles { display:grid; grid-template-columns:1fr 1fr; gap:2cqw }
.diagram { cursor:zoom-in }
.diagram svg { display:block; width:100%; height:50cqh; fill:var(--ink) }
.diagram .dark rect { fill:var(--ink) }
.diagram .teal rect { fill:var(--teal) }
.diagram .dark text,.diagram .teal text { fill:white }
.diagram .gray rect { fill:#e2e9ee }
.diagram .gold rect { fill:#ffdf77 }
.diagram .light rect { fill:#d7efe9 }
.diagram.large { position:absolute; inset:0; z-index:2; background:#f8faf8; padding:2cqh; cursor:zoom-out }
.diagram.large svg { height:96cqh }
.proposals { display:grid; grid-template-columns:repeat(3,1fr); gap:1.2cqw }
.proposals section { padding:1.15cqw; background:white; border-top:.3cqw solid var(--teal) }
.proposals h2 { display:flex; gap:.65cqw; align-items:center; font-size:1.56cqw; letter-spacing:-.028em }
.proposals span { background:var(--gold); padding:.2cqw .4cqw; font-size:1.2cqw; border-radius:.25cqw }
.proposals ul { margin:.6cqw 0 0; padding-left:1.32cqw; font-size:1.34cqw }
.proposals li+li { margin-top:.4cqw }
.proposals li::marker { color:var(--teal) }
.screens { display:grid; gap:2cqw; align-items:center }
.screens { grid-template-columns:1fr 1fr 1.3fr }
.screens img { border:1px solid var(--line); background:white }
.screens h2 { color:var(--teal); margin:.8cqw 0 .5cqw }
[data-slide="9"] img { max-height:21cqh }
[data-slide="9"] .split>div:first-child { width:49% }
[data-slide="9"] .split { font-size:1.31cqw }
[data-slide="9"] td { padding:.42cqw }
[data-slide="11"] .split>div:first-child { width:48% }
[data-slide="11"] th { white-space:nowrap }
[data-slide="10"] img { max-height:38cqh }
[data-slide="8"] td, [data-slide="9"] td, [data-slide="11"] td { padding:.46cqw }
.intro { max-width:79cqw; font-size:1.95cqw }
[data-slide="1"] small { color:#c0dad8 }
[data-slide="1"] aside { background:#22444e; border-color:var(--gold) }
"""
JS = """
const slides = [...document.querySelectorAll(".slide")];
const timer = document.querySelector("#timer");
const slideNumber = document.querySelector("#slide-number");
const blockName = document.querySelector("#block-name");
const planned = document.querySelector("#planned");
const progress = document.querySelector("#progress");
let current = 0;
let startedAt = null;
let slideStartedAt = null;
let interval = null;

function format(seconds) {
  const value = Math.max(0, Math.ceil(seconds));
  return `${String(Math.floor(value / 60)).padStart(2,"0")}:${String(value % 60).padStart(2,"0")}`;
}

function show(index) {
  current = Math.max(0, Math.min(slides.length - 1, index));
  slides.forEach((slide, position) => slide.classList.toggle("is-active", position === current));
  slideNumber.textContent = `${current + 1} / ${slides.length}`;
  blockName.textContent = slides[current].dataset.block === "directivo" ? "Bloque directivo" : "Bloque técnico";
  planned.textContent = `${format(Number(slides[current].dataset.duration))} planificados`;
  progress.style.width = `${((current + 1) / slides.length) * 100}%`;
  slideStartedAt = startedAt ? performance.now() : null;
}

function start() {
  if (startedAt) return;
  startedAt = performance.now();
  slideStartedAt = startedAt;
  interval = setInterval(update, 250);
}

function update() {
  if (!startedAt) {
    timer.textContent = "15:00";
    return;
  }
  const elapsed = (performance.now() - startedAt) / 1000;
  timer.textContent = format(900 - elapsed);
  const slideElapsed = (performance.now() - slideStartedAt) / 1000;
  const duration = Number(slides[current].dataset.duration);
  planned.textContent = `${format(duration - slideElapsed)} de ${format(duration)}`;
}

function navigate(delta) {
  start();
  show(current + delta);
}

document.addEventListener("keydown", event => {
  const large = document.querySelector(".large");
  if (large) { large.classList.remove("large"); return; }
  if (["ArrowRight", "PageDown", " "].includes(event.key)) {
    event.preventDefault();
    navigate(1);
  }
  if (["ArrowLeft", "PageUp"].includes(event.key)) {
    event.preventDefault();
    navigate(-1);
  }
  if (event.key === "Home") { event.preventDefault(); start(); show(0); }
  if (event.key === "End") { event.preventDefault(); start(); show(slides.length - 1); }
});
document.addEventListener("click", event => {
  const figure = event.target.closest(".chart, .diagram");
  if (figure) figure.classList.toggle("large");
  else navigate(1);
});
show(0);
update();
"""


def main():
    html = (
        "<!doctype html><html lang=\"es\"><head><meta charset=\"utf-8\">"
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Presentación final · Propensión y cobranza</title>"
        f"<style>{CSS}</style></head><body>"
        '<div class="presentation">'
        '<header class="topbar"><b>Propensión y cobranza</b>'
        '<span id="block-name">Bloque directivo</span>'
        f'<span class="timer" id="timer">15:00</span></header>'
        '<div class="progress"><div class="progress__bar" id="progress"></div></div>'
        f"<main>{slides()}</main>"
        '<footer class="bottombar"><span id="slide-number">1 / 14</span><span>← → Navegar · Clic en gráfico para ampliar · Esc para cerrar</span>'
        '<span id="planned">1:00 planificados</span></footer>'
        "</div>"
        f"<script>{JS}</script>"
        "</body></html>"
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(html, encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
