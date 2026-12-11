"""
IQ en vivo desde BigQuery (dic-2026).

Antes, IQ se alimentaba a mano: exportes xlsx de BigQuery -> scripts/build_*.py -> CSV en data/iq/, y dos pestañas
de Google Sheets (IQ_usuarios, IQ_lecciones) pegadas a mano. Ahora la app consulta BigQuery directo con las
consultas de queries/iq/vivo/ y refresca una vez al día (la primera visita del día paga la consulta; el resto del
día sale del caché). Si BigQuery falla, la app sigue con los CSV / el Sheet y lo avisa.

Qué se trae en vivo y qué queda congelado en el repo:
  * Horas de uso (Análisis dinámico, Detalle de consumo, Cobertura): en vivo desde el 1 de enero del año que el
    CSV no tiene completo (hoy 2026). Los años anteriores siguen saliendo de data/iq/usage_hours/*.csv, que están
    calibrados contra los exportes históricos (huecos confirmados, etc.).
  * Tipos de recurso: en vivo desde el 1 de agosto del periodo académico más reciente del CSV (hoy 2026-27).
  * IQ_usuarios e IQ_lecciones: en vivo completos (reemplazan las pestañas del Sheet).
Para «congelar» un año o periodo cerrado en los CSV: python scripts/iq_vivo_chequeo.py --congelar.

Mismas reglas que scripts/build_usage_hours.py y scripts/build_tipos_recurso.py: para horas de uso, BigQuery entrega
una fila por usuario × mes × dimensiones (no cada evento) y aquí se cuentan usuarios únicos y se suman horas igual
que el script; para tipos de recurso se reutilizan las funciones del propio script.

Secrets:
    [iq]
    bq_proyecto = "…"            # proyecto de BigQuery donde viven DVIQ_SIS, DVQ*_SIS, DSQ*_SIS, DSGE_SIS
    vivo = true                  # false = volver a CSV / Sheet sin tocar código
    max_gb_por_consulta = 200    # tope de bytes facturados por consulta (protección de costos)
    [gcp_service_account_iq]     # opcional: cuenta exclusiva para IQ; si no está, se usa [gcp_service_account]
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import time
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "queries" / "iq" / "vivo"
USO_DIR = ROOT / "data" / "iq" / "usage_hours"
TIPOS_DIR = ROOT / "data" / "iq" / "tipos_recursos" / "agregados"
TZ_BOGOTA = dt.timezone(dt.timedelta(hours=-5))
SIGLA = {"IQ Primaria": "IQP", "IQ Secundaria": "IQS", "512": "IQ512"}
MET = ["usuarios_activos", "horas_totales", "registros"]
SALIDAS_USO = ([f"totales_{g}" for g in ("mensual", "trimestral", "semestral", "anual")]
               + [f"detalle_{g}" for g in ("mensual", "trimestral", "semestral", "anual")]
               + ["mensual_alianza", "mensual_alianza_rol", "mensual_alianza_grado", "mensual_alianza_region",
                  "mensual_alianza_app"])
SALIDAS_TIPOS = ["recursos_cubo", "recursos_usuarios_unicos", "recursos_conciliacion"]
REINTENTO_SEG = 600  # tras un fallo de BigQuery, no reintentar en la misma sesión durante 10 min


# ------------------------------------------------------------------ configuración (sin Streamlit: también scripts)
def _secrets() -> dict:
    try:
        import streamlit as st
        return {k: st.secrets[k] for k in st.secrets}
    except Exception:  # noqa: BLE001 -- fuera de Streamlit: leer el archivo directo
        import tomllib
        p = ROOT / ".streamlit" / "secrets.toml"
        return tomllib.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def cfg() -> dict:
    return dict(_secrets().get("iq", {}) or {})


def proyecto() -> str:
    return str(cfg().get("bq_proyecto", "")).strip()


def activo() -> bool:
    c, s = cfg(), _secrets()
    vivo = str(c.get("vivo", "true")).strip().lower() in ("true", "1", "si", "sí", "yes")
    return vivo and bool(proyecto()) and ("gcp_service_account_iq" in s or "gcp_service_account" in s)


def hoy_bogota() -> dt.date:
    return dt.datetime.now(TZ_BOGOTA).date()


def llave_dia() -> str:
    """Parte de la llave del caché: cambia cada día (hora Bogotá), así los datos se refrescan una vez al día."""
    return hoy_bogota().isoformat() if activo() else ""


# ------------------------------------------------------------------ BigQuery
_CLIENTE = None


def cliente():
    global _CLIENTE
    if _CLIENTE is None:
        from google.cloud import bigquery
        from google.oauth2 import service_account
        s = _secrets()
        info = dict(s.get("gcp_service_account_iq") or s["gcp_service_account"])
        cred = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/cloud-platform"])
        _CLIENTE = bigquery.Client(credentials=cred, project=info["project_id"])
    return _CLIENTE


def sql(nombre: str) -> str:
    p = proyecto()
    if not p:
        raise RuntimeError("Falta [iq] bq_proyecto en los Secrets.")
    return (SQL_DIR / f"{nombre}.sql").read_text(encoding="utf-8").replace("{proyecto}", p)


def _job_config(desde: dt.date | None, dry_run: bool = False):
    from google.cloud import bigquery
    params = [bigquery.ScalarQueryParameter("desde", "DATE", desde)] if desde else []
    jc = bigquery.QueryJobConfig(query_parameters=params, dry_run=dry_run, use_query_cache=not dry_run)
    if not dry_run:  # el tope solo aplica a consultas reales (pasar None lo envía como texto y BigQuery lo rechaza)
        jc.maximum_bytes_billed = int(float(cfg().get("max_gb_por_consulta", 200)) * 1e9)
    return jc


def consultar(nombre: str, desde: dt.date | None = None) -> pd.DataFrame:
    job = cliente().query(sql(nombre), job_config=_job_config(desde))
    return job.result().to_dataframe(create_bqstorage_client=False)


def bytes_estimados(nombre: str, desde: dt.date | None = None) -> int:
    return int(cliente().query(sql(nombre), job_config=_job_config(desde, dry_run=True)).total_bytes_processed or 0)


# ------------------------------------------------------------------ horas de uso (misma lógica que build_usage_hours)
def corte_uso_csv() -> dt.date | None:
    p = USO_DIR / "cobertura_ventanas.csv"
    if not p.exists():
        return None
    v = pd.read_csv(p)
    return pd.to_datetime(v["hasta"]).max().date() if len(v) else None


def desde_uso() -> dt.date:
    """1 de enero del primer año que el CSV no tiene completo (hoy: 2026, porque el CSV llega al 18/11/2026)."""
    corte = corte_uso_csv()
    anio = (corte + dt.timedelta(days=1)).year if corte else hoy_bogota().year
    return dt.date(anio, 1, 1)


def _sin_tildes(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


def preparar_uso(b: pd.DataFrame) -> pd.DataFrame:
    b = b.copy()
    b["Anio"], b["Mes"] = b["Anio"].astype(int), b["Mes"].astype(int)
    b["Trimestre"] = "Q" + ((b["Mes"] - 1) // 3 + 1).astype(str)
    b["Semestre"] = "S" + ((b["Mes"] - 1) // 6 + 1).astype(str)
    b["Programa"] = b["Alliance"].map(SIGLA).fillna(b["Alliance"])
    b["seg"] = pd.to_numeric(b["seg"], errors="coerce").fillna(0.0)
    b["registros"] = pd.to_numeric(b["registros"], errors="coerce").fillna(0).astype("int64")
    b["Rol"] = b["roles_string"].fillna("Sin rol")
    b["Grado"] = b["Grado"].fillna("No especificado")
    reg = b["regional_name"].fillna("").astype(str).str.strip().str.upper().map(_sin_tildes)
    b["region_norm"] = reg.replace({"": "Sin ubicación", "USUARIO SIN CENTRO": "Sin ubicación", "BAORUCO": "BAHORUCO"})
    return b


def _agg_uso(b: pd.DataFrame, por: list[str]) -> pd.DataFrame:
    g = b.groupby(por, dropna=False).agg(usuarios_activos=("user", "nunique"), horas_totales=("seg", "sum"),
                                        registros=("registros", "sum")).reset_index()
    g["horas_totales"] = (g["horas_totales"] / 3600).round(1)
    return g


def salidas_uso(b: pd.DataFrame) -> dict[str, pd.DataFrame]:
    dims = ["Rol", "Grado", "region_norm"]
    out = {}
    for grano, per in (("mensual", ["Anio", "Mes"]), ("trimestral", ["Anio", "Trimestre"]),
                       ("semestral", ["Anio", "Semestre"]), ("anual", ["Anio"])):
        out[f"totales_{grano}"] = _agg_uso(b, per + ["Programa"])
        out[f"detalle_{grano}"] = _agg_uso(b, per + ["Programa"] + dims)
    m = ["Anio", "Mes", "Alliance"]
    out["mensual_alianza"] = _agg_uso(b, m)
    out["mensual_alianza_rol"] = _agg_uso(b, m + ["roles_string"])
    out["mensual_alianza_grado"] = _agg_uso(b, m + ["Grado"])
    out["mensual_alianza_region"] = _agg_uso(b, m + ["region_norm"])
    out["mensual_alianza_app"] = _agg_uso(b, m + ["app"])
    return out


def fusionar_uso(viejo: pd.DataFrame, nuevo: pd.DataFrame, anios: set[int]) -> pd.DataFrame:
    """Años en vivo reemplazan a los del CSV; el resto del CSV queda igual (como fusionar() de build_usage_hours)."""
    if viejo.empty:
        return nuevo
    if "Programa" in viejo.columns and "Programa" not in nuevo.columns and "Alliance" in nuevo.columns:
        nuevo = nuevo.assign(Programa=nuevo["Alliance"].map(SIGLA).fillna(nuevo["Alliance"]))
    nuevo = nuevo[[c for c in viejo.columns if c in nuevo.columns]]
    claves = [c for c in viejo.columns if c not in MET]
    r = pd.concat([viejo[~viejo["Anio"].isin(anios)], nuevo], ignore_index=True)
    orden = {"Q1": 1, "Q2": 2, "Q3": 3, "Q4": 4, "S1": 1, "S2": 2}
    return r.sort_values(claves, key=lambda s: s.map(orden).fillna(s) if s.name in ("Trimestre", "Semestre") else s,
                         na_position="first").reset_index(drop=True)


def ventanas_uso(viejo: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    anios = sorted(int(x) for x in b["Anio"].unique())
    v = viejo[~pd.to_datetime(viejo["desde"]).dt.year.isin(anios)] if len(viejo) else viejo
    ult = pd.to_datetime(b["ultimo"], utc=True)
    nuevas = pd.DataFrame([{"desde": f"{y}-01-01", "hasta": f"{ult[b['Anio'] == y].max():%Y-%m-%d}",
                            "alianzas_cubiertas": "Todas las alianzas", "plataformas_cubiertas": "lms + app movil"}
                           for y in anios])
    return pd.concat([v, nuevas], ignore_index=True)


def uso_desde_bigquery(desde: dt.date, crudo: pd.DataFrame | None = None) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """(13 salidas como los CSV, base preparada) para los años desde `desde`. `crudo`: resultado ya consultado."""
    b = preparar_uso(consultar("usage_base", desde) if crudo is None else crudo)
    return salidas_uso(b), b


# ------------------------------------------------------------------ tipos de recurso (reutiliza el script)
def _build_tipos():
    spec = importlib.util.spec_from_file_location("build_tipos_recurso", ROOT / "scripts" / "build_tipos_recurso.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def periodo_de(fecha: dt.date) -> str:
    y = fecha.year if fecha.month >= 8 else fecha.year - 1
    return f"{y}-{str(y + 1)[2:]}"


def desde_tipos() -> dt.date:
    """1 de agosto del periodo académico más reciente que tiene el CSV (hoy 2026-27): ese periodo y los siguientes
    van en vivo; los anteriores quedan del CSV."""
    p = TIPOS_DIR / "recursos_cubo.csv"
    if p.exists():
        c = pd.read_csv(p, usecols=["periodo"])
        if len(c):
            ultimo = sorted(c["periodo"].dropna().astype(str).unique())[-1]
            return dt.date(int(ultimo[:4]), 8, 1)
    hoy = hoy_bogota()
    return dt.date(hoy.year if hoy.month >= 8 else hoy.year - 1, 8, 1)


def _como_texto(df: pd.DataFrame) -> pd.DataFrame:
    """Como si viniera del xlsx (dtype=str): el script de tipos de recurso espera texto, vacío = NaN."""
    out = pd.DataFrame(index=df.index)
    for c in df.columns:
        s = df[c]
        out[c] = s.astype("string").astype(object).where(s.notna(), None)
    return out


def tipos_desde_bigquery(desde: dt.date, crudos: dict[str, pd.DataFrame] | None = None) -> dict[str, pd.DataFrame]:
    bt = _build_tipos()
    partes = []
    for prog in ("IQP", "IQS"):
        nombre = f"tipos_recurso_{prog.lower()}"
        df = _como_texto(consultar(nombre, desde) if crudos is None else crudos[nombre])
        df["prog_archivo"] = prog
        partes.append(df)
    a = bt.preparar(pd.concat(partes, ignore_index=True))
    return {"recursos_cubo": bt.cubo(a), "recursos_usuarios_unicos": bt.unicos(a),
            "recursos_conciliacion": bt.conciliacion(a)}


def fusionar_tipos(viejo: pd.DataFrame, nuevo: pd.DataFrame, desde: dt.date) -> pd.DataFrame:
    """Periodos desde `desde` salen de BigQuery; los anteriores, del CSV."""
    if viejo.empty:
        return nuevo
    p0 = periodo_de(desde)
    return pd.concat([viejo[viejo["periodo"].astype(str) < p0], nuevo[[c for c in viejo.columns if c in nuevo]]],
                     ignore_index=True)


# ------------------------------------------------------------------ capa Streamlit (caché diario + avisos)
def _st():
    import streamlit as st
    return st


def _puede_intentar() -> bool:
    st = _st()
    return time.time() - st.session_state.get("_iq_vivo_fallo", 0) > REINTENTO_SEG


def _avisar(e: Exception, que: str) -> None:
    st = _st()
    st.session_state["_iq_vivo_fallo"] = time.time()
    if not st.session_state.get("_iq_vivo_avisado"):
        st.session_state["_iq_vivo_avisado"] = True
        st.warning(f"No se pudo consultar {que} en BigQuery ({type(e).__name__}: {str(e)[:200]}). Se muestran los "
                   "datos guardados en el repositorio / Sheet.", icon="⚠️")


def _cacheada(fn):
    st = _st()
    return st.cache_data(ttl=26 * 3600, show_spinner="Consultando IQ en BigQuery (una vez al día)…")(fn)


def _tabla(nombre: str, dia: str, desde: str = "") -> pd.DataFrame:  # dia: solo llave del caché
    """Resultado crudo de una consulta (una vez al día). También lo usan las descargas en CSV."""
    return consultar(nombre, dt.date.fromisoformat(desde) if desde else None)


def _uso(desde: str, dia: str) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    return uso_desde_bigquery(dt.date.fromisoformat(desde), _f("tabla")("usage_base", dia, desde))


def _tipos(desde: str, dia: str) -> dict[str, pd.DataFrame]:
    crudos = {n: _f("tabla")(n, dia, desde) for n in ("tipos_recurso_iqp", "tipos_recurso_iqs")}
    return tipos_desde_bigquery(dt.date.fromisoformat(desde), crudos)


_CACHE = {}


def _f(nombre: str):
    if nombre not in _CACHE:
        _CACHE[nombre] = _cacheada({"tabla": _tabla, "uso": _uso, "tipos": _tipos}[nombre])
    return _CACHE[nombre]


def tabla_iq(prefijo: str) -> pd.DataFrame | None:
    """'usuarios' / 'lecciones' en vivo, o None si no está activo o falló (el llamador sigue con el Sheet)."""
    if not activo() or not _puede_intentar():
        return None
    try:
        return _f("tabla")(prefijo, llave_dia(), "").copy()
    except Exception as e:  # noqa: BLE001
        _avisar(e, f"IQ_{prefijo}")
        return None


def combinar_uso(nombre: str, viejo: pd.DataFrame) -> pd.DataFrame:
    """CSV de data/iq/usage_hours con los años en vivo encima. Sin BigQuery: el CSV tal cual."""
    stem = nombre.removesuffix(".csv")
    if not activo() or not _puede_intentar() or (stem not in SALIDAS_USO and stem != "cobertura_ventanas"):
        return viejo
    try:
        salidas, base = _f("uso")(desde_uso().isoformat(), llave_dia())
    except Exception as e:  # noqa: BLE001
        _avisar(e, "las horas de uso")
        return viejo
    if base.empty:
        return viejo
    if stem == "cobertura_ventanas":
        return ventanas_uso(viejo, base)
    anios = set(int(x) for x in base["Anio"].unique())
    return fusionar_uso(viejo, salidas[stem], anios)


def combinar_tipos(nombre: str, viejo: pd.DataFrame) -> pd.DataFrame:
    stem = nombre.removesuffix(".csv")
    if not activo() or not _puede_intentar() or stem not in SALIDAS_TIPOS:
        return viejo
    desde = desde_tipos()
    try:
        salidas = _f("tipos")(desde.isoformat(), llave_dia())
    except Exception as e:  # noqa: BLE001
        _avisar(e, "los tipos de recurso")
        return viejo
    return fusionar_tipos(viejo, salidas[stem], desde)


def limpiar_cache() -> None:
    for f in _CACHE.values():
        f.clear()
    st = _st()
    for k in ("_iq_vivo_fallo", "_iq_vivo_avisado"):
        st.session_state.pop(k, None)


# ------------------------------------------------------------------ descargas en CSV (barra lateral de IQ)
CRUDAS = [("usuarios", None), ("lecciones", None), ("usage_base", "uso"), ("tipos_recurso_iqp", "tipos"),
          ("tipos_recurso_iqs", "tipos")]


def _zip(tablas: dict[str, pd.DataFrame]) -> bytes:
    import io
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, df in tablas.items():
            z.writestr(f"{nombre}.csv", df.to_csv(index=False).encode("utf-8-sig"))  # utf-8-sig: tildes en Excel
    return buf.getvalue()


def tablas_crudas() -> dict[str, pd.DataFrame]:
    """Resultado de cada consulta de queries/iq/vivo/ tal como sale de BigQuery (del caché del día)."""
    desdes = {None: "", "uso": desde_uso().isoformat(), "tipos": desde_tipos().isoformat()}
    return {n: _f("tabla")(n, llave_dia(), desdes[d]) for n, d in CRUDAS}


def tablas_agregadas() -> dict[str, pd.DataFrame]:
    """Las tablas que usa el dashboard (CSV del repo + lo que sale en vivo), sin IDs de usuario."""
    from utils import iq_tipos_recurso, iq_usage_hours
    t = {n: iq_usage_hours._leer_csv(f"{n}.csv") for n in SALIDAS_USO + ["cobertura_ventanas"]}
    cubo = iq_tipos_recurso.load_cubo()
    cubo = cubo.drop(columns=["mes_label"], errors="ignore")
    t["recursos_cubo"] = cubo.astype({c: str for c in cubo.columns if str(cubo[c].dtype) == "category"})
    t["recursos_usuarios_unicos"] = iq_tipos_recurso.load_unicos()
    t["recursos_conciliacion"] = iq_tipos_recurso.load_conciliacion()
    return t


def panel_descargas() -> None:
    """Expander en la barra lateral de las páginas de IQ: ZIP con los CSV crudos y ZIP con los agregados."""
    st = _st()
    with st.sidebar.expander("⬇️ Descargar datos de IQ (CSV)"):
        st.caption(f"Datos del día {hoy_bogota():%d/%m/%Y}. Salen del caché: no vuelven a consultar BigQuery.")
        if st.button("Preparar archivos", key="iq_desc_preparar", width="stretch"):
            try:
                st.session_state["_iq_zip_agregados"] = _zip(tablas_agregadas())
                st.session_state["_iq_zip_crudos"] = _zip(tablas_crudas()) if activo() else None
            except Exception as e:  # noqa: BLE001
                st.error(f"No se pudieron preparar los archivos ({type(e).__name__}: {str(e)[:200]}).")
        dia = hoy_bogota().strftime("%Y%m%d")
        if st.session_state.get("_iq_zip_agregados"):
            st.download_button("Tablas agregadas (.zip)", st.session_state["_iq_zip_agregados"],
                               file_name=f"iq_agregados_{dia}.zip", mime="application/zip", width="stretch",
                               help="Totales y detalle por mes/trimestre/semestre/año, cobertura, cubo de tipos de "
                                    "recurso, usuarios únicos y conciliación. Sin IDs de usuario.")
        if st.session_state.get("_iq_zip_crudos"):
            st.download_button("Resultado crudo de las consultas (.zip)", st.session_state["_iq_zip_crudos"],
                               file_name=f"iq_crudo_{dia}.zip", mime="application/zip", width="stretch",
                               help="usuarios, lecciones, usage_base (usuario × mes) y tipos de recurso IQP/IQS tal "
                                    "como salen de BigQuery. Traen IDs de usuario (sin nombres ni correos): "
                                    "manéjalos como información interna.")
        elif "_iq_zip_agregados" in st.session_state and not activo():
            st.caption("El crudo solo está disponible con BigQuery en vivo ([iq] vivo = true).")
