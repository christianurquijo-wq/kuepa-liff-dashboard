"""
Guía paso a paso de Operaciones (nov-2026) · para personas sin conocimientos de Excel, Python, scripts ni GitHub.

Una sola fuente de contenido para dos salidas:
  * el Manual del dashboard (pages/ops/0_Manual.py › «📖 Guía paso a paso»), y
  * el PDF para imprimir (scripts/ops_guia_pdf.py → assets/Guia_operaciones_STC_TCF10.pdf).
Si cambias un texto aquí, vuelve a generar el PDF (ver docstring de scripts/ops_guia_pdf.py).

Cada sección es una lista de bloques:
  ("md", texto)                      Markdown normal
  ("fig", svg, pie)                  ilustración (SVG con colores fijos; se ve igual en tema claro u oscuro)
  ("caja", tipo, titulo, texto_md)   recuadro: tipo = ok | ojo | no | info
  ("pasos", [(titulo, texto_md), …]) pasos numerados
  ("tabla", encabezados, filas)      tabla simple (celdas en Markdown)
  ("codigo", texto)                  texto para copiar y pegar (comandos)
  ("proceso", dict)                  ficha de un proceso automático (ver PROCESOS)
  ("planb", filas)                   comandos para copiar del Plan B (ver PLAN_B)
Sin Streamlit: se puede importar desde el script del PDF.
"""
from __future__ import annotations

NARANJA, AZUL, VERDE, AMARILLO, ROJO, GRIS, TINTA = "#FD531E", "#1E88E5", "#2E9E5B", "#E8A317", "#D64535", "#8C8C8C", "#1F2430"
FUENTE = "font-family:Inter,Segoe UI,Arial,sans-serif"


# ------------------------------------------------------------------ utilidades SVG
def _svg(ancho: int, alto: int, contenido: str, titulo: str) -> str:
    return (f'<svg viewBox="0 0 {ancho} {alto}" width="100%" role="img" aria-label="{titulo}" '
            f'xmlns="http://www.w3.org/2000/svg" style="{FUENTE};max-width:{ancho}px;display:block;margin:auto">'
            f'<title>{titulo}</title><rect width="{ancho}" height="{alto}" rx="16" fill="#FFFFFF"/>{contenido}</svg>')


def _caja(x, y, w, h, fondo, borde, radio=12, grosor=2):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radio}" fill="{fondo}" stroke="{borde}" stroke-width="{grosor}"/>'


def _texto(x, y, t, tam=15, color=TINTA, peso=400, ancla="middle"):
    return (f'<text x="{x}" y="{y}" font-size="{tam}" fill="{color}" font-weight="{peso}" '
            f'text-anchor="{ancla}">{t}</text>')


def _lineas(x, y, lineas, tam=13, color=TINTA, peso=400, ancla="middle", alto=18):
    return "".join(_texto(x, y + i * alto, t, tam, color, peso, ancla) for i, t in enumerate(lineas))


def _flecha(x1, y1, x2, y2, color=GRIS, grosor=2.5, punta="fl"):
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{grosor}" '
            f'marker-end="url(#{punta})"/>')


def _defs(*colores):
    m = "".join(f'<marker id="fl{i or ""}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
                f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{c}"/></marker>'
                for i, c in enumerate(colores or (GRIS,)))
    return f"<defs>{m}</defs>"


def _numero(x, y, n, color=NARANJA):
    return (f'<circle cx="{x}" cy="{y}" r="14" fill="{color}"/>'
            f'<text x="{x}" y="{y + 5}" font-size="15" font-weight="700" fill="#fff" text-anchor="middle">{n}</text>')


# ------------------------------------------------------------------ ilustraciones
def fig_piezas() -> str:
    c = _defs(GRIS)
    # panel arriba
    c += _caja(250, 18, 400, 54, "#FFF3EE", NARANJA)
    c += _texto(450, 42, "🎛️ PANEL DE CONTROL", 16, NARANJA, 700)
    c += _texto(450, 62, "aquí ves cómo van los robots y los pones a correr", 13, TINTA)
    c += _flecha(450, 74, 450, 104)
    cols = [
        (15, "1. LAS FUENTES", "#EEF5FF", AZUL, ["📗 Hojas de Google", "🗂️ CRM", "🎓 Plataforma (SIS)", "📝 Formularios"],
         "lo que el equipo y los participantes llenan"),
        (320, "2. LOS ROBOTS", "#FFF3EE", NARANJA, ["🤖 Robot de Python (GitHub)", "🔀 Robot de flujos (n8n)",
                                                    "📨 Robot del formulario (Google)", "⏰ Corren solos con horario"],
         "leen, calculan y copian"),
        (625, "3. LOS RESULTADOS", "#EEF8F1", VERDE, ["📗 Hojas actualizadas", "🗄️ BigQuery (base de datos)",
                                                      "📊 Tableros (Streamlit, Looker)", "✉️ Correos y PDF"],
         "lo que tú consultas"),
    ]
    for x, titulo, fondo, borde, items, pie in cols:
        c += _caja(x, 110, 260, 250, fondo, borde)
        c += _texto(x + 130, 140, titulo, 16, borde, 700)
        c += _lineas(x + 18, 178, items, 14, TINTA, 400, "start", 38)
        c += _texto(x + 130, 345, pie, 12, GRIS)
    c += _flecha(277, 235, 316, 235) + _flecha(582, 235, 621, 235)
    c += _texto(450, 392, "Si un robot falla, las fuentes y los resultados de la corrida anterior SIGUEN AHÍ: no se pierde nada.",
                13, TINTA, 600)
    return _svg(900, 410, c, "Las tres piezas: fuentes, robots y resultados")


def fig_semaforo() -> str:
    filas = [("✔ EXITOSO", VERDE, "Terminó bien.", "Nada."),
             ("⟳ EN CURSO", AZUL, "Está corriendo ahora.", "Espera. Toca ↻ Actualizar en unos minutos."),
             ("⏱ TIMEOUT", AMARILLO, "Se pasó de su tiempo máximo y se detuvo.", "Espera 10 min y ▶ Ejecutar UNA vez."),
             ("✖ FALLIDO", ROJO, "Terminó con error.", "Abre «¿Por qué falló?» y sigue el árbol."),
             ("– SIN DATOS", GRIS, "Aún no hay ejecuciones registradas.", "Normal si es nueva o manual.")]
    c = _texto(30, 38, "Los 5 estados que verás en cada tarjeta", 17, TINTA, 700, "start")
    c += _texto(250, 70, "Qué significa", 13, GRIS, 700, "start") + _texto(560, 70, "Qué haces tú", 13, GRIS, 700, "start")
    for i, (et, col, sig, haz) in enumerate(filas):
        y = 88 + i * 52
        c += f'<rect x="30" y="{y}" width="190" height="36" rx="18" fill="{col}"/>'
        c += _texto(125, y + 24, et, 15, "#FFFFFF", 700)
        c += _texto(250, y + 24, sig, 14, TINTA, 400, "start")
        c += _texto(560, y + 24, haz, 14, TINTA, 600, "start")
    return _svg(900, 360, c, "Semáforo de estados del panel")


def fig_tarjeta() -> str:
    c = _defs(NARANJA)
    c += _texto(30, 36, "Así se ve una automatización en el Panel de control", 17, TINTA, 700, "start")
    # ventana
    c += _caja(30, 56, 600, 300, "#16181D", "#2B2F36", 14)
    c += _texto(56, 92, "Panel de control", 20, "#FFFFFF", 700, "start")
    c += f'<rect x="510" y="72" width="100" height="30" rx="8" fill="#2B2F36"/>' + _texto(560, 92, "↻ Actualizar", 13, "#FFFFFF")
    c += f'<rect x="56" y="112" width="68" height="24" rx="6" fill="#2B2F36"/>' + _texto(90, 129, "STC", 12, "#FFFFFF", 700)
    c += _texto(150, 129, "TCF-10     EFE     512", 12, "#9AA0AA", 400, "start")
    # tarjeta
    c += _caja(56, 150, 548, 186, "#1E2128", "#3A3F48", 10, 1.5)
    c += _texto(76, 182, "Seguimiento General STC", 16, "#FFFFFF", 700, "start")
    c += f'<rect x="320" y="166" width="104" height="24" rx="12" fill="{ROJO}"/>' + _texto(372, 183, "✖ FALLIDO", 12, "#fff", 700)
    c += _texto(76, 208, "Reconstruye la hoja, la formación y la tabla del tablero.", 12, "#B8BEC8", 400, "start")
    c += _texto(76, 228, "Hace 25 min · cada 2 h (L-V)", 12, "#8C93A0", 400, "start")
    c += _caja(76, 244, 300, 34, "#262A32", "#3A3F48", 8, 1)
    c += _texto(90, 266, "▸ ¿Por qué falló?", 13, "#FFFFFF", 600, "start")
    c += f'<rect x="440" y="290" width="144" height="34" rx="8" fill="{NARANJA}"/>' + _texto(512, 312, "▶ Ejecutar", 14, "#fff", 700)
    # llamadas
    notas = [(1, 660, 112, "Pestañas por proyecto: elige STC o TCF-10.", (124, 110)),
             (2, 660, 170, "Estado de la última ejecución (ver semáforo).", (424, 178)),
             (3, 660, 220, "Cuándo corrió y cada cuánto corre sola.", (300, 224)),
             (4, 660, 268, "Ábrelo si está en rojo: explica el error en", (376, 261)),
             (None, 660, 286, "lenguaje sencillo y tiene el botón 📨 Reportar.", None),
             (5, 660, 330, "Vuelve a correrla (algunas piden PIN 🔒).", (584, 307))]
    for n, x, y, t, destino in notas:
        if n is not None:
            c += _numero(x, y - 5, n)
            if destino:
                c += f'<line x1="{x - 14}" y1="{y - 5}" x2="{destino[0]}" y2="{destino[1]}" stroke="{NARANJA}" stroke-width="1.5" stroke-dasharray="4 3"/>'
        c += _texto(x + 22, y, t, 13, TINTA, 400, "start")
    c += _texto(30, 384, "Arriba del panel también está «Seguimiento en vivo»: después de ▶ Ejecutar, ahí ves si ya terminó.",
                13, GRIS, 400, "start")
    return _svg(1000, 400, c, "Partes de una tarjeta del Panel de control")


def fig_dia() -> str:
    x0, x1 = 70, 900
    horas = list(range(6, 19))
    px = lambda h: x0 + (h - 6) / 12 * (x1 - x0)  # noqa: E731
    c = _texto(30, 36, "Un día normal: cuándo corren solos los robots de STC y TCF-10", 17, TINTA, 700, "start")
    c += f'<line x1="{x0}" y1="200" x2="{x1}" y2="200" stroke="#C9CED6" stroke-width="2"/>'
    for h in horas:
        etiqueta = f"{h if h <= 12 else h - 12}{' a. m.' if h < 12 else ' m.' if h == 12 else ' p. m.'}"
        c += f'<line x1="{px(h)}" y1="194" x2="{px(h)}" y2="206" stroke="#C9CED6" stroke-width="2"/>'
        c += _texto(px(h), 226, etiqueta, 11, GRIS)
    # STC cada 2 h
    for h in (6, 8, 10, 12, 14, 16, 18):
        c += f'<rect x="{px(h) - 9}" y="120" width="40" height="64" rx="8" fill="#FFF3EE" stroke="{NARANJA}" stroke-width="1.5"/>'
        c += _texto(px(h) + 11, 146, "STC", 11, NARANJA, 700) + _texto(px(h) + 11, 166, "SG", 10, TINTA)
    c += _texto(30, 100, "🤝 STC · lunes a viernes, cada 2 horas (6:05, 8:05 … 6:05 p. m.): formación → Seguimiento General → tablero",
                13, TINTA, 600, "start")
    # TCF10 7:05
    c += f'<rect x="{px(7) - 9}" y="250" width="64" height="44" rx="8" fill="#EEF5FF" stroke="{AZUL}" stroke-width="1.5"/>'
    c += _texto(px(7) + 23, 277, "TCF-10", 12, AZUL, 700)
    c += _texto(30, 320, "🎓 TCF-10 · lunes a sábado, 7:05 a. m.: DB Formación y tablas del Looker", 13, TINTA, 600, "start")
    c += _texto(30, 346, "📨 Formulario de documentos de STC: trabaja todo el día; cada hora envía recordatorios de firma y reintenta "
                "correos que fallaron.", 13, TINTA, 400, "start")
    c += _texto(30, 368, "📊 Los tableros leen los datos en vivo (con hasta 10 min de retraso).", 13, TINTA, 400, "start")
    return _svg(960, 390, c, "Horario de las automatizaciones de STC y TCF-10")


def fig_arbol() -> str:
    c = _defs(GRIS, VERDE, ROJO)

    def nodo(x, y, w, h, lineas, fondo, borde, tam=13, peso=400):
        return _caja(x, y, w, h, fondo, borde, 10) + _lineas(x + w / 2, y + 22, lineas, tam, TINTA, peso, "middle", 17)

    c += nodo(330, 16, 340, 46, ["¿Qué estado ves en la tarjeta?"], "#FFF3EE", NARANJA, 15, 700)
    ramas = [(20, "⏱ TIMEOUT", AMARILLO), (275, "✖ FALLIDO", ROJO), (530, "⟳ EN CURSO hace +1 h", AZUL),
             (785, "– SIN DATOS", GRIS)]
    for x, t, col in ramas:
        c += _flecha(500, 62, x + 100, 92)
        c += f'<rect x="{x}" y="94" width="200" height="34" rx="17" fill="{col}"/>' + _texto(x + 100, 116, t, 13, "#fff", 700)
    # TIMEOUT
    c += _flecha(120, 128, 120, 150)
    c += nodo(20, 152, 200, 62, ["Espera 10 minutos", "y toca ▶ Ejecutar", "UNA sola vez."], "#FFF8E6", AMARILLO)
    c += _flecha(120, 214, 120, 236)
    c += nodo(20, 238, 200, 44, ["¿Volvió a fallar?"], "#FFFFFF", GRIS, 13, 700)
    c += _flecha(80, 282, 80, 314, VERDE, punta="fl1") + _texto(66, 302, "No", 12, VERDE, 700, "end")
    c += nodo(20, 316, 120, 44, ["✔ Listo"], "#EEF8F1", VERDE, 13, 700)
    c += _flecha(170, 282, 170, 384, ROJO, punta="fl2") + _texto(180, 302, "Sí", 12, ROJO, 700, "start")
    # FALLIDO
    c += _flecha(375, 128, 375, 150)
    c += nodo(265, 152, 220, 62, ["Abre «¿Por qué falló?»", "y lee el título del", "mensaje:"], "#FFF0EE", ROJO)
    subs = [(250, 236, ["«n8n caído o", "saturado» (502/503)"], ["Espera 15 min,", "reintenta 1 vez."]),
            (250, 330, ["«Falló un paso", "de n8n» (Nodo «…»)"], ["Reintenta 1 vez;", "si repite → reporta."]),
            (250, 424, ["«Permiso vencido»,", "«columnas», «pestaña»"], ["NO reintentes:", "→ reporta."])]
    for x, y, a, b in subs:
        c += _flecha(375, 214 if y == 236 else y - 50, 375, y)
        c += nodo(x + 5, y, 125, 54, a, "#FFFFFF", GRIS, 12)
        c += _flecha(x + 130, y + 27, x + 150, y + 27)
        c += nodo(x + 152, y, 118, 54, b, "#FFF8E6", AMARILLO, 12, 600)
    # EN CURSO
    c += _flecha(630, 128, 630, 150)
    c += nodo(530, 152, 200, 80, ["Toca ↻ Actualizar.", "Si sigue «en curso» más", "de su tiempo máximo,", "se volverá TIMEOUT solo."],
              "#EEF5FF", AZUL)
    c += _flecha(630, 232, 630, 254)
    c += nodo(530, 256, 200, 44, ["Sigue el camino de ⏱"], "#FFFFFF", GRIS, 12, 600)
    # SIN DATOS
    c += _flecha(885, 128, 885, 150)
    c += nodo(785, 152, 200, 80, ["Si es nueva o es manual:", "es normal.", "Si debía correr hoy", "por horario: reporta."],
              "#F4F5F7", GRIS)
    # reportar
    c += nodo(20, 386, 200, 108, ["📨 REPORTA", "(botón «Reportar» en", "el mensaje). La próxima", "corrida automática lo", "vuelve a intentar."],
              "#FFF0EE", ROJO, 12, 600)
    c += nodo(560, 330, 420, 164, ["🆘 En cualquier camino: ¿es urgente y lleva",
                                   "2 corridas fallando?",
                                   "(por ejemplo: hoy hay entrega y el tablero",
                                   "no se ha actualizado)",
                                   "→ Usa el PLAN B: correrlo desde el PC",
                                   "de Christian (pestaña «Plan B»)."],
              "#FFF3EE", NARANJA, 13, 600)
    return _svg(1000, 512, c, "Árbol de decisión: qué hacer cuando algo falla")


def fig_pc() -> str:
    pasos = [("🖥️", "Enciende el PC", "e inicia sesión"), ("🔎", "Abre «PowerShell»", "desde el menú Inicio"),
             ("📋", "Pega la línea 1", "(entra a la carpeta)"), ("📋", "Pega la línea 2", "(corre el robot)"),
             ("⏳", "Espera sin cerrar", "hasta que termine"), ("✅", "Revisa el final", "y el tablero")]
    c = _texto(30, 36, "Plan B en 6 pasos", 17, TINTA, 700, "start")
    for i, (ic, a, b) in enumerate(pasos):
        x = 30 + i * 155
        c += _caja(x, 56, 140, 120, "#FFF3EE" if i in (2, 3) else "#F6F7F9", NARANJA if i in (2, 3) else "#D5D9E0")
        c += _numero(x + 20, 76, i + 1)
        c += _texto(x + 70, 112, ic, 26) + _texto(x + 70, 144, a, 12, TINTA, 700) + _texto(x + 70, 162, b, 11, GRIS)
    # terminal
    c += _caja(30, 196, 920, 214, "#0F1115", "#2B2F36", 12)
    c += '<circle cx="54" cy="216" r="6" fill="#FF5F56"/><circle cx="74" cy="216" r="6" fill="#FFBD2E"/>' \
         '<circle cx="94" cy="216" r="6" fill="#27C93F"/>'
    c += _texto(120, 221, "Windows PowerShell", 12, "#9AA0AA", 400, "start")
    lineas = [("PS C:\\Users\\Usuario50&gt; ", "cd C:\\Users\\Usuario50\\OneDrive\\VSC\\KuepaProyects\\STC", "#E6E6E6"),
              ("PS ...\\STC&gt; ", "C:\\venvs\\stc\\Scripts\\python.exe Seguimiento_general\\reconstruir_seguimiento_real.py", "#E6E6E6"),
              ("", "[seguimiento] Actualizando formación …", "#9AA0AA"),
              ("", "[seguimiento] Cargando BigQuery …", "#9AA0AA"),
              ("", "[seguimiento] BigQuery actualizado: el Streamlit verá los datos nuevos", "#5BD38A")]
    for i, (p, t, col) in enumerate(lineas):
        y = 254 + i * 26
        c += (f'<text x="50" y="{y}" font-size="13" font-family="Consolas,monospace">'
              f'<tspan fill="#5BA8FF">{p}</tspan><tspan fill="{col}">{t}</tspan></text>')
    c += _texto(50, 396, "Si al final ves texto ROJO o la palabra «Traceback»: toma una foto de la pantalla y repórtalo.",
                12, "#FFB4A8", 600, "start")
    return _svg(980, 424, c, "Plan B: correr un robot desde el PC")


# ------------------------------------------------------------------ procesos de STC y TCF-10
PROCESOS = {
    "STC": [
        dict(nombre="Seguimiento General STC (reconstrucción)", robot="🤖 Robot de Python (GitHub)",
             cuando="Solo, de lunes a viernes cada 2 horas (6:05 a. m. a 6:05 p. m.). También con ▶ Ejecutar en el Panel.",
             que_hace=["1️⃣ Actualiza el **seguimiento de formación** (asistencia, avance en plataforma, certificados) en la "
                       "hoja «Seguimiento Formación STC 3.0».",
                       "2️⃣ Reconstruye la hoja **SEGUIMIENTO GENERAL** (estados del proceso, hito de pago, bajas del CRM…).",
                       "3️⃣ Carga la tabla de **BigQuery** que alimenta el tablero de STC 3.0."],
             funciono="Tarjeta en ✔ EXITOSO. En el tablero de STC los datos cambian (puede tardar hasta 10 min).",
             si_falla=["**⏱ TIMEOUT** (máximo 45 min): reintenta una vez; si vuelve, deja que la siguiente corrida (2 h "
                       "después) lo intente.",
                       "**«la actualización de formación falló»**: el Seguimiento General SÍ quedó actualizado; solo la "
                       "formación quedó con los datos anteriores.",
                       "**«la carga a BigQuery falló»**: la hoja SÍ quedó; el tablero se actualizará en la siguiente corrida.",
                       "**Falló 2 corridas seguidas y es urgente** → Plan B."],
             no_hacer="No cambies nombres de pestañas ni encabezados del SEGUIMIENTO GENERAL ni del CONSOLIDADO de formación."),
        dict(nombre="Base de entrega Kuepa empleo (Anexo 4)", robot="🤖 Robot de Python (GitHub) · 🔒 pide PIN",
             cuando="Solo cuando se necesita: ▶ Ejecutar en el Panel.",
             que_hace=["Toma los últimos archivos **PROFILE, OFERTAS y LOCALIDADES** de la carpeta de insumos de Kuepa empleo.",
                       "Arma el CSV «AAAAMMDD Anexo No. 4 Base exportable plataforma de empleo Kuepa».",
                       "Lo deja en la **carpeta de entregas** de la unidad compartida (si ya existía ese día, lo reemplaza)."],
             funciono="Tarjeta en ✔ EXITOSO y el CSV del día aparece en la carpeta de entregas de Drive.",
             si_falla=["**«Faltan insumos»**: sube los 3 archivos del día (sus nombres deben decir PROFILE, OFERTAS y "
                       "LOCALIDADES) y vuelve a ejecutar.",
                       "**«no pudo listar» / permiso**: la carpeta dejó de estar compartida con el robot → reporta.",
                       "Otro error: reintenta una vez; si repite, reporta."],
             no_hacer="No renombres los archivos de insumos quitándoles PROFILE / OFERTAS / LOCALIDADES."),
        dict(nombre="Remisiones (correos + PDF)", robot="🔀 Robot de flujos (n8n) + servicio de PDF",
             cuando="▶ Ejecutar en el Panel cuando hay remisiones para enviar.",
             que_hace=["Abre por unos minutos el servicio que convierte los correos en PDF.",
                       "Dispara el flujo de n8n que envía los correos de remisión y guarda su PDF."],
             funciono="Tarjeta en ✔ EXITOSO; los correos salen y los PDF quedan guardados.",
             si_falla=["**«El servicio que arma los PDF no estaba disponible»**: reintenta una vez en 10 minutos.",
                       "**«Venció el permiso…» / «authorization grant… invalid»** en el nodo «Correo»: la cuenta de "
                       "correo de n8n perdió su permiso. Reintentar no sirve → reporta (hay que reconectarla en n8n).",
                       "**«Falló un paso de n8n»**: mira el nombre del paso; reintenta una vez; si repite, reporta."],
             no_hacer="No ejecutes varias veces seguidas: podrías enviar correos repetidos."),
        dict(nombre="Encuestas de cierre (especializados)", robot="🔀 Robot de flujos (n8n)",
             cuando="▶ Ejecutar en el Panel cuando hay personas por encuestar.",
             que_hace=["Envía la encuesta de cierre a quienes terminaron formación especializada y marca el envío."],
             funciono="Tarjeta en ✔ EXITOSO; en el seguimiento de formación sube «Encuesta de cierre enviada».",
             si_falla=["**n8n caído (502/503)**: espera 15 min y reintenta una vez.",
                       "**Paso en rojo**: reintenta una vez; si repite en el mismo paso, reporta."],
             no_hacer="No la ejecutes dos veces el mismo día."),
        dict(nombre="Formulario de documentos y firma por correo", robot="📨 Robot del formulario (Google Apps Script)",
             cuando="Siempre activo. Cada hora: recordatorios a quien no ha firmado y reintento de correos fallidos.",
             que_hace=["La persona llena el formulario y sube su documento (2 fotos o 1 archivo).",
                       "Le llega por correo la declaración juramentada con el botón «Firmar».",
                       "Al firmar, el PDF firmado queda en su carpeta y en la hoja de revisión cambia a «Firmada»."],
             funciono="En la hoja «STC 3.0 · Revisión de documentos de leads» aparece la fila con «Estado de firma».",
             si_falla=["**Alguien dice que no le llegó el correo**: que revise Spam o Promociones y use «Reenviar el "
                       "correo» en la pantalla final, o que vuelva a llenar el formulario con el correo correcto.",
                       "**«Error de correo»** en la hoja: se reintenta solo cada hora (hasta 3 veces).",
                       "**El formulario dice «No pudimos guardar tus documentos»**: reporta con la hora exacta."],
             no_hacer="No borres ni reordenes columnas de la hoja de revisión; no edites las columnas ocultas."),
        dict(nombre="Tablero STC 3.0 y Asistente de datos", robot="📊 Tablero (Streamlit)",
             cuando="Siempre disponible. Lee la tabla de BigQuery y las hojas (hasta 10 min de retraso).",
             que_hace=["Muestra el embudo, la formación, las alertas y la gestión diaria.",
                       "Botón «💬 Asistente de datos»: listas y cifras con CSV para descargar."],
             funciono="El tablero abre y las cifras cambian después de cada reconstrucción.",
             si_falla=["**Cifras viejas**: revisa en el Panel si la última reconstrucción está ✔.",
                       "**Pantalla de error o «Oh no»**: recarga la página en 1 minuto; si sigue, reporta."],
             no_hacer="No compartas listas descargadas fuera del equipo: tienen datos personales."),
    ],
    "TCF-10": [
        dict(nombre="DB Formación TCF-10 y tablas del Looker", robot="🤖 Robot de Python (GitHub)",
             cuando="Solo, de lunes a sábado a las 7:05 a. m. También con ▶ Ejecutar en el Panel.",
             que_hace=["Calcula asistencia, horas, avance y estado de cada participante desde la plataforma.",
                       "Actualiza la hoja **DB Formación TCF10** y las pestañas que lee el **Looker** de Atenea."],
             funciono="Tarjeta en ✔ EXITOSO; la DB Formación y el Looker muestran la fecha de hoy.",
             si_falla=["**⏱ TIMEOUT** (máximo 25 min): reintenta una vez.",
                       "**Error de hoja (pestaña / columnas)**: alguien cambió la DB Formación → no reintentes, reporta.",
                       "**Falló y hoy hay reporte a Atenea** → Plan B."],
             no_hacer="No cambies encabezados ni nombres de pestañas de la DB Formación ni de la hoja del Looker."),
        dict(nombre="App Talento Capital F10 (vista Atenea y vista interna)", robot="📊 Tablero (Streamlit)",
             cuando="Siempre disponible. Lee la plataforma y la base de Formalización en vivo.",
             que_hace=["Vista Atenea: resumen, asistencia, progreso, participantes y ficha.",
                       "Vista interna: metas, casos críticos, feedbacks y el botón «Asistente de datos» (CSV)."],
             funciono="La app abre; la banda muestra «Datos al …» con la fecha de hoy.",
             si_falla=["**Cifras viejas**: toca «Actualizar» en la banda.",
                       "**Pantalla de error**: recarga en 1 minuto; si sigue, reporta con una foto."],
             no_hacer="Los archivos descargados son confidenciales: no los reenvíes fuera del equipo."),
        dict(nombre="Correos de bienvenida e inducción TC10", robot="🔀 Robot de flujos (n8n)",
             cuando="Según su programación en el Panel o con ▶ Ejecutar.",
             que_hace=["Envía los correos de bienvenida y de invitación a la inducción a los nuevos participantes."],
             funciono="Tarjeta en ✔ EXITOSO.",
             si_falla=["**n8n caído**: espera 15 min y reintenta una vez.",
                       "**Paso en rojo con «credential» o «authorization»**: permiso vencido → reporta."],
             no_hacer="No la ejecutes varias veces seguidas: enviaría correos repetidos."),
    ],
}


# ------------------------------------------------------------------ Plan B
RAIZ = r"C:\Users\Usuario50\OneDrive\VSC\KuepaProyects"
PLAN_B = [
    ("Seguimiento General STC (completo)", "STC", r"C:\venvs\stc\Scripts\python.exe Seguimiento_general\reconstruir_seguimiento_real.py",
     "Formación → Seguimiento General → tablero STC. Puede tardar 15 a 45 min."),
    ("Solo seguimiento de formación STC", "STC", r"C:\venvs\stc\Scripts\python.exe Formacion_STC\actualizar_formacion.py",
     "Solo la hoja de formación."),
    ("Base de entrega Kuepa empleo (Anexo 4)", "STC", r"C:\venvs\stc\Scripts\python.exe Kuepa_empleo\bd_kuepa_empleo_entrega.py",
     "Necesita los 3 insumos del día en Drive."),
    ("DB Formación TCF-10 + Looker", "TCF10", r"C:\venvs\TCF10\Scripts\python.exe scripts\actualizar_db_formacion.py",
     "Puede tardar 5 a 25 min."),
    ("Solo tablas del Looker TCF-10", "TCF10", r"C:\venvs\TCF10\Scripts\python.exe scripts\actualizar_db_formacion.py --solo-looker",
     "Más rápido; solo el Looker."),
    ("Barreras TCF-10 (CSV)", "TCF10", r"C:\venvs\TCF10\Scripts\python.exe scripts\barreras_csv.py",
     "El CSV queda en la carpeta data\\barreras del proyecto TCF10."),
]


def comandos_plan_b(fila) -> str:
    nombre, carpeta, comando, _ = fila
    return f"cd {RAIZ}\\{carpeta}\n{comando}"


# ------------------------------------------------------------------ secciones
def secciones() -> list[tuple[str, str, list]]:
    """[(clave, título, bloques)] en el orden de lectura."""
    empieza = [
        ("md", "Esta guía es para ti si **no sabes nada de Excel, Python, scripts ni GitHub**. No lo necesitas: "
               "solo vas a **mirar colores** y **tocar botones**."),
        ("fig", fig_piezas(), "Todo funciona en tres piezas. Tú solo usas el Panel."),
        ("md", "**¿Qué es una automatización (o «robot»)?** Es un programa que hace solo una tarea repetitiva: leer "
               "hojas, calcular, copiar los resultados a otra hoja o a un tablero, o enviar correos. Corre **sola con "
               "horario** o cuando alguien toca **▶ Ejecutar** en el Panel."),
        ("caja", "ok", "Tranquilidad: reintentar no daña nada",
         "Si un robot falla, **los datos de la corrida anterior siguen ahí**. Volver a ejecutar **una vez** es seguro. "
         "La mayoría de fallas son **pasajeras** (un servicio de Google o n8n estuvo lento) y se arreglan solas en la "
         "siguiente corrida."),
        ("caja", "no", "Lo único que NUNCA debes hacer",
         "- Cambiar el **nombre de una pestaña** o de un **encabezado de columna** en las hojas que usan los robots.\n"
         "- **Borrar o mover columnas** de esas hojas.\n"
         "- Tocar **▶ Ejecutar** muchas veces seguidas (los de correos enviarían correos repetidos).\n"
         "- Compartir el **PIN** 🔒 o los archivos descargados con datos personales."),
        ("md", "**Dónde está cada cosa (menú de la izquierda › ⚙️ Operaciones):**\n\n"
               "- 📘 **Manual** (aquí): esta guía, las fichas de cada robot y los errores explicados.\n"
               "- 🎛️ **Panel de control**: el estado de cada robot y el botón ▶ Ejecutar (pide iniciar sesión con tu "
               "cuenta de Google de Kuepa).\n"
               "- 📈 **Análisis de ejecuciones**: el historial (qué corrió, cuándo y si falló).\n"
               "- ⏱️ **Ahorro de tiempo**: horas de trabajo manual que ahorran los robots."),
    ]
    panel = [
        ("fig", fig_tarjeta(), "Cada robot es una tarjeta con su estado y su botón."),
        ("fig", fig_semaforo(), "Mira el color: te dice qué hacer."),
        ("pasos", [("Entra al Panel", "Menú › ⚙️ Operaciones › **Panel de control**. Si te lo pide, toca «Iniciar sesión "
                    "con Google» y usa tu correo de Kuepa."),
                   ("Elige el proyecto", "Toca la pestaña **STC** o **TCF-10**."),
                   ("Mira el estado", "Busca la tarjeta del robot y su etiqueta de color (✔ ⟳ ⏱ ✖ –)."),
                   ("Si necesitas correrlo", "Toca **▶ Ejecutar**. Si tiene 🔒, escribe el PIN y confirma."),
                   ("Sigue el avance", "Arriba, en **Seguimiento en vivo**, verás «en curso» y luego el resultado. Toca "
                    "**↻ Actualizar** para refrescar.")]),
    ]
    mapa = [("fig", fig_dia(), "Horario automático de STC y TCF-10.")]
    for proyecto, lista in PROCESOS.items():
        mapa.append(("md", f"### {'🤝' if proyecto == 'STC' else '🎓'} {proyecto}"))
        mapa += [("proceso", p) for p in lista]
    falla = [
        ("fig", fig_arbol(), "Sigue las flechas según lo que ves en la tarjeta."),
        ("md", "### Los 3 casos que más pasan (y no son graves)"),
        ("caja", "ojo", "1. ⏱ TIMEOUT · «La automatización tardó más de lo permitido»",
         "**Qué pasó:** el robot tiene un tiempo máximo (por ejemplo 45 min) y se detuvo porque algo estuvo lento: "
         "Google, la plataforma o una hoja muy grande.\n\n**Qué haces:** espera **10 minutos** y toca **▶ Ejecutar una "
         "sola vez**. Si vuelve a pasar, **repórtalo** y deja que la siguiente corrida automática lo intente. Nada se "
         "perdió: quedan los datos de la corrida anterior."),
        ("caja", "ojo", "2. n8n caído o saturado · «crashed», 502, 503, 504",
         "**Qué pasó:** el servidor de n8n (el robot de flujos) se cayó o se saturó un momento. **No es culpa tuya ni "
         "del flujo.**\n\n**Qué haces:** espera **10 a 15 minutos** y reintenta **una vez**. Si sigue igual por más de "
         "**una hora**, repórtalo. Mientras tanto no insistas: cada intento extra lo satura más."),
        ("caja", "ojo", "3. «Falló un paso del flujo de n8n» · Nodo «…»",
         "**Qué pasó:** el flujo arrancó pero uno de sus pasos falló. El nombre del paso aparece entre « » (por ejemplo "
         "Nodo «Correo»).\n\n**Qué haces:** reintenta **una vez**. Si vuelve a fallar en **el mismo paso**, repórtalo. "
         "Si el mensaje dice **«authorization», «credential», «token» o «permiso»**, no reintentes: un permiso venció y "
         "hay que reconectarlo."),
        ("md", "### Cuándo NO reintentar (repórtalo de una vez)"),
        ("tabla", ["Si el mensaje dice…", "Significa", "Qué haces"],
         [["«Venció el permiso…», «invalid_grant», «authorization»", "Una cuenta de Google o de correo perdió su permiso.",
           "📨 Reporta. Reintentar no sirve."],
          ["«No encontró una pestaña», «Cambiaron las columnas»", "Alguien renombró o movió algo en una hoja.",
           "Si sabes quién fue, que lo deje como estaba; si no, 📨 reporta."],
          ["«ya no puede abrir una hoja o carpeta» (403/404)", "La hoja o carpeta dejó de estar compartida con el robot.",
           "📨 Reporta qué hoja es."],
          ["«Falta un componente»", "Problema de instalación después de un cambio de código.", "📨 Reporta."]]),
        ("caja", "info", "Cómo reportar bien (2 minutos)",
         "En el mensaje de error toca **📨 Reportar al equipo**. Si no aparece el botón, escribe al equipo con:\n\n"
         "1. **Qué robot** (nombre de la tarjeta) y **a qué hora** pasó.\n"
         "2. **El estado** (⏱, ✖…) y el **título del mensaje** de «¿Por qué falló?».\n"
         "3. Una **foto o captura** de la tarjeta.\n"
         "4. Si **ya reintentaste** y cuántas veces."),
        ("md", "La lista completa de mensajes está en la pestaña **🧰 Errores explicados** de este Manual (con un buscador "
               "y un «pega aquí tu mensaje y te digo qué significa»)."),
    ]
    planb = [
        ("caja", "no", "Úsalo solo si se cumplen las DOS condiciones",
         "1. El robot **falló 2 veces seguidas** (o el Panel no abre desde hace más de 1 hora), **y**\n"
         "2. **Es urgente**: hoy hay una entrega o reporte y los datos tienen que estar al día.\n\n"
         "Si no es urgente, **repórtalo y espera** la siguiente corrida automática."),
        ("fig", fig_pc(), "Lo que verás en la pantalla del PC."),
        ("pasos", [("Enciende el PC de Christian", "Inicia sesión con la contraseña que te dio Christian. Verifica que "
                    "tenga **internet**."),
                   ("Abre PowerShell", "Toca la tecla **Windows**, escribe **PowerShell** y abre **Windows PowerShell** "
                    "(ventana azul o negra). No necesitas permisos de administrador."),
                   ("Copia las 2 líneas del proceso", "En la tabla de abajo, copia el bloque del proceso que necesitas "
                    "(botón de copiar a la derecha del recuadro)."),
                   ("Pégalas y presiona Enter", "Clic derecho dentro de PowerShell pega el texto. Presiona **Enter**. Si "
                    "solo se pegó la primera línea, presiona Enter, pega la segunda y Enter otra vez."),
                   ("Espera sin cerrar la ventana", "Irán apareciendo mensajes. **No cierres** la ventana ni apagues el PC "
                    "hasta que vuelva a aparecer `PS C:\\...>` al final."),
                   ("Revisa el resultado", "**Bien:** el último mensaje no está en rojo (en STC dice «BigQuery actualizado»). "
                    "Revisa el tablero en 10 min.\n\n**Mal:** ves texto **rojo** o **«Traceback»**: toma una **foto** de "
                    "la pantalla y repórtala. No lo intentes más de 2 veces.")]),
        ("md", "### Las líneas para copiar, por proceso"),
        ("planb", PLAN_B),
        ("caja", "no", "En el Plan B NUNCA",
         "- Escribas otros comandos ni agregues palabras como `--limpiar` o `--forzar-retiro` (borran filas).\n"
         "- Abras ni edites archivos del proyecto (si VS Code se abre solo, ciérralo **sin guardar**).\n"
         "- Uses comandos `git`.\n"
         "- Corras el mismo proceso al mismo tiempo que el Panel (si en el Panel está «⟳ EN CURSO», espera)."),
        ("caja", "info", "Si PowerShell muestra un error al empezar",
         "- **«No se encuentra la ruta»**: revisa que copiaste la línea completa (empieza por `cd C:\\Users\\Usuario50`).\n"
         "- **«python.exe no se reconoce»** o **«no se encuentra»**: el entorno del PC cambió → toma una foto y reporta.\n"
         "- **Pide iniciar sesión en Google en el navegador**: hazlo con la cuenta de Christian solo si él te autorizó."),
    ]
    glosario = [
        ("tabla", ["Palabra", "Qué es, en simple"],
         [["Hoja / pestaña", "Un Google Sheets es el archivo; las pestañas son las hojas de abajo con nombre."],
          ["Encabezado / columna", "La primera fila con los títulos; los robots buscan las columnas por ese título."],
          ["Robot / automatización", "Programa que hace solo una tarea repetitiva."],
          ["GitHub", "Donde viven y corren los robots de Python. No necesitas entrar."],
          ["n8n", "Herramienta de «flujos»: cadenas de pasos (leer hoja → armar correo → enviar)."],
          ["Apps Script", "Robots dentro de Google (por ejemplo, el formulario de documentos)."],
          ["BigQuery", "La base de datos de Google donde quedan las tablas que leen los tableros."],
          ["Tablero (Streamlit / Looker)", "Las páginas con gráficas y cifras."],
          ["Timeout", "El robot se pasó de su tiempo máximo y se detuvo."],
          ["Crashed / caído", "El servicio se cayó un momento; normalmente vuelve solo."],
          ["PIN 🔒", "Clave extra para robots que envían correos o cambian datos sensibles."],
          ["Corrida / ejecución", "Cada vez que un robot se pone a trabajar."],
          ["PowerShell", "La ventana de Windows donde se pegan comandos (solo para el Plan B)."]]),
    ]
    return [("empieza", "🚀 Empieza aquí", empieza), ("panel", "🎛️ Cómo leer el Panel", panel),
            ("mapa", "🗺️ Qué hace cada robot", mapa), ("falla", "🚦 ¿Algo falló?", falla),
            ("planb", "🆘 Plan B (desde el PC)", planb), ("glosario", "📖 Glosario", glosario)]
