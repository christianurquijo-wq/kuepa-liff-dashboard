"""
Punto de entrada del dashboard Kuepa en Streamlit.

Hasta LIFF Data, la navegación era automática: Streamlit descubre la
carpeta pages/ y lista cada archivo como una página suelta en la barra
lateral. Eso deja de servir en cuanto hay más de un proyecto -- todas las
páginas de todos los proyectos quedarían mezcladas, sin agrupar.

Desde aquí la navegación es EXPLÍCITA (st.navigation), agrupada por
proyecto: cada entrada del diccionario de abajo es el nombre de un
proyecto, y su lista de páginas aparece agrupada bajo ese nombre en la
barra lateral.

Dos cosas importantes de este cambio:
1. st.set_page_config() solo puede llamarse UNA VEZ por app, y tiene que
   ser aquí. Ningún archivo dentro de pages/ debe volver a llamarlo (por
   eso se quitó de pages/1_LIFF_Data.py) -- si dos archivos lo llaman,
   Streamlit lanza un error.
2. Como consecuencia de (1), el título de la pestaña del navegador ahora
   es fijo ("Kuepa Intelligence") para TODAS las páginas -- ya no cambia
   por página como antes (era "LIFF Data | Kuepa Intelligence", etc.).
   Es el tradeoff de agrupar la navegación así.

Para agregar un proyecto nuevo: crea su carpeta en pages/<proyecto>/,
agrega sus st.Page(...) aquí, y súmalos al diccionario de PROYECTOS.
"""
import streamlit as st

st.set_page_config(
    page_title="Kuepa Intelligence",
    page_icon="📊",
    layout="wide",
)

inicio = st.Page("pages/0_Inicio.py", title="Inicio", default=True, icon=":material/home:")
liff_data = st.Page("pages/1_LIFF_Data.py", title="LIFF Data", icon=":material/school:")
# oct-2026: página nueva de Empleabilidad para LIFF -- ver docstring de
# utils/liff_empleabilidad_metrics.py para la auditoría de datos completa.
liff_empleabilidad = st.Page("pages/LIFF_Empleabilidad.py", title="Empleabilidad", url_path="liff-empleabilidad", icon=":material/work:")
eco_overview = st.Page("pages/ecolombia/1_Overview.py", title="Overview", icon=":material/dashboard:")
eco_academico = st.Page("pages/ecolombia/2_Academico.py", title="Académico", icon=":material/menu_book:")
eco_seleccion = st.Page("pages/ecolombia/3_Seleccion_Matricula.py", title="Selección y Matrícula", icon=":material/how_to_reg:")
eco_empleabilidad = st.Page("pages/ecolombia/4_Pool_Empleabilidad.py", title="Pool de Empleabilidad", icon=":material/work_history:")
eco_satisfaccion = st.Page("pages/ecolombia/5_Satisfaccion.py", title="Satisfacción", icon=":material/sentiment_satisfied:")
# url_path explícito -- sin esto, Streamlit infiere la URL del título, y
# "Overview" choca con pages/ecolombia/1_Overview.py (mismo título, misma
# URL inferida -> StreamlitAPIException al arrancar).
# sept-2026: Overview + Histórico se fusionaron en "Análisis dinámico" --
# Christian pidió comparar por Mes/Trimestre/Semestre/Año, ver variación
# año contra año, y filtrar por Rol/Grado/Región a la vez (las 2 páginas
# viejas solo mostraban el mes más reciente y una serie sin esos filtros
# combinables). Ver docstring de pages/iq/1_Analisis_Dinamico.py.
iq_analisis = st.Page("pages/iq/1_Analisis_Dinamico.py", title="Análisis dinámico", url_path="iq-analisis", icon=":material/query_stats:")
iq_detalle = st.Page("pages/iq/3_Detalle_Consumo.py", title="Detalle de consumo", url_path="iq-detalle-consumo", icon=":material/receipt_long:")
# oct-2026 (3): Cobertura se saca del menú a pedido de Christian ("no me
# da información importante"). pages/iq/4_Cobertura.py sigue en el repo
# por si hace falta recuperarla -- ver mismo criterio que pages/2_IQ.py
# más abajo.
# oct-2026: Christian pidió de vuelta "la hoja inicial de recencia y
# conectividad por usuario" (histograma de recencia + mapa de calor
# recencia x tiempo de uso) como página ADICIONAL. Ver docstring de
# pages/iq/5_Recencia_Conectividad.py.
# oct-2026 (2): se quitó del menú "Usuarios y lecciones (Sheets)"
# (pages/2_IQ.py) -- todo su contenido (recencia + lecciones) ya vive acá
# y quedaba duplicado. El archivo pages/2_IQ.py sigue en el repo por si
# se necesita recuperar algo puntual, pero ya no aparece en la barra
# lateral.
iq_recencia = st.Page("pages/iq/5_Recencia_Conectividad.py", title="Actividad y Última Conexión", url_path="iq-actividad-conexion", icon=":material/schedule:")

# oct-2026: "Tipos de recurso" -- versión interactiva de la sección 04 del PPTX de
# la reunión INICIA/MINERD (22/10/2026): consumo por tipo de recurso, grado,
# programa, regional y mes del año académico, con filtros por periodo/programa/
# tipo/rol. Lee CSV agregados del repo (sin BigQuery) -- ver docstring de
# pages/iq/6_Tipos_de_Recurso.py y scripts/build_tipos_recurso.py.
iq_tipos = st.Page("pages/iq/6_Tipos_de_Recurso.py", title="Tipos de recurso", url_path="iq-tipos-recurso", icon=":material/category:")

# oct-2026: sección Operaciones -- panel para disparar automatizaciones
# (GitHub Actions + n8n) y análisis de ejecuciones. Requiere login con Google
# (utils/ops_auth.py); el resto del dashboard sigue público. Ver
# GUIA_PANEL_OPERACIONES.md.
# oct-2026: Manual de automatizaciones -- consulta pública (ejecutar pide login). Ver pages/ops/0_Manual.py.
# nov-2026: pasa a ser el PRIMERO de ⚙️ Operaciones (junto al Panel) con la Guía paso a paso para el equipo
# (utils/ops_guia.py, también en PDF) y absorbe «Errores frecuentes» como su pestaña «Errores explicados».
ops_manual = st.Page("pages/ops/0_Manual.py", title="Manual y guía", url_path="manual", icon=":material/menu_book:")
ops_panel = st.Page("pages/ops/1_Panel.py", title="Panel de control", url_path="ops-panel", icon=":material/play_circle:")
ops_analisis = st.Page("pages/ops/2_Analisis.py", title="Análisis de ejecuciones", url_path="ops-analisis", icon=":material/analytics:")
# oct-2026: horas de trabajo manual ahorradas por las automatizaciones. PÚBLICA (solo horas por
# automatización/proyecto, sin datos personales). Reglas en utils/ops_ahorro.py.
ops_ahorro = st.Page("pages/ops/3_Ahorro.py", title="Ahorro de tiempo", url_path="ops-ahorro", icon=":material/timer:")
# nov-2026: «Errores frecuentes» (pages/ops/4_Errores.py) salió del menú: su contenido es la pestaña «Errores
# explicados» del Manual. El archivo se conserva por si se quiere volver a mostrar como página aparte.

# oct-2026: EFE General -- migración de «Dash General EFE2» (n8n), que ya no cargaba.
# nov-2026: público (indicadores agregados). Solo Consulta (datos personales) y los botones de
# enviar correo / reporte de riesgos de KPIs históricos piden login (lista del Panel de control).
# Reglas de negocio en utils/efe_metrics.py; consultas en queries/efe.py.
efe_overview = st.Page("pages/efe/1_Overview.py", title="Overview", url_path="efe-overview", icon=":material/dashboard:")
efe_satisfaccion = st.Page("pages/efe/2_Satisfaccion.py", title="Satisfacción", url_path="efe-satisfaccion", icon=":material/sentiment_satisfied:")
efe_caracterizacion = st.Page("pages/efe/3_Caracterizacion.py", title="Caracterización", url_path="efe-caracterizacion", icon=":material/groups:")
efe_empleabilidad = st.Page("pages/efe/4_Empleabilidad.py", title="Empleabilidad", url_path="efe-empleabilidad", icon=":material/work:")
efe_tendencias = st.Page("pages/efe/5_Tendencias.py", title="Tendencias", url_path="efe-tendencias", icon=":material/trending_up:")
efe_kpis = st.Page("pages/efe/6_KPIs_Historicos.py", title="KPIs históricos", url_path="efe-kpis", icon=":material/history:")
efe_consulta = st.Page("pages/efe/7_Consulta.py", title="Consulta", url_path="efe-consulta", icon=":material/person_search:")

PROYECTOS = {
    "🏠 General": [inicio],
    "📈 EFE General": [efe_overview, efe_tendencias, efe_satisfaccion, efe_caracterizacion, efe_empleabilidad,
                    efe_kpis, efe_consulta],
    "🎓 LIFF Data": [liff_data, liff_empleabilidad],
    "🌎 Ecolombia": [eco_overview, eco_academico, eco_seleccion, eco_empleabilidad, eco_satisfaccion],
    "📶 IQ": [iq_analisis, iq_detalle, iq_tipos, iq_recencia],
    "⚙️ Operaciones": [ops_manual, ops_panel, ops_analisis, ops_ahorro],
}

# oct-2026: menú con más vida -- logo, íconos por página, secciones con emoji y estilo propio
# (utils/menu.py). Aplica a todas las páginas porque app.py corre antes de cada una.
from utils.menu import decorar_menu  # noqa: E402

decorar_menu()
pg = st.navigation(PROYECTOS, expanded=True)
# dic-2026: en las páginas de IQ, descarga en CSV de lo que sale de BigQuery (crudo y agregado). Ver utils/iq_vivo.py.
if pg.url_path in {p.url_path for p in PROYECTOS["📶 IQ"]}:
    from utils.iq_vivo import panel_descargas  # noqa: E402
    panel_descargas()
pg.run()
