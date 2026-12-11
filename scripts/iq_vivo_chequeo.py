"""
Chequeo de IQ en vivo desde BigQuery (dic-2026). Correr desde la raíz del repo con el venv activo:

    python scripts/iq_vivo_chequeo.py              # permisos + GB que lee cada consulta (dry run: no cobra nada)
    python scripts/iq_vivo_chequeo.py --comparar   # además: BigQuery vs CSV en los meses que ya están en el CSV
    python scripts/iq_vivo_chequeo.py --congelar   # escribe en data/iq/ lo que hoy sale en vivo (para cerrar un año
                                                   # o periodo: después haz commit de los CSV)

Usa .streamlit/secrets.toml: [iq] bq_proyecto y la cuenta [gcp_service_account_iq] o [gcp_service_account].
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from utils import iq_vivo as V  # noqa: E402

GB_GRATIS_MES = 1000  # capa gratuita de BigQuery: 1 TB consultado al mes


def chequear() -> float:
    print(f"Proyecto: {V.proyecto() or '(falta [iq] bq_proyecto)'}")
    total = 0.0
    consultas = [("usuarios", None), ("lecciones", None), ("usage_base", V.desde_uso()),
                 ("tipos_recurso_iqp", V.desde_tipos()), ("tipos_recurso_iqs", V.desde_tipos())]
    for nombre, desde in consultas:
        try:
            gb = V.bytes_estimados(nombre, desde) / 1e9
            total += gb
            print(f"  OK  {nombre:<20} desde {desde or 'siempre'}: {gb:,.2f} GB")
        except Exception as e:  # noqa: BLE001
            print(f"  ERROR {nombre:<18} {type(e).__name__}: {str(e)[:300]}")
    print(f"Total por refresco diario: {total:,.2f} GB · ~{total * 30:,.0f} GB/mes "
          f"(capa gratuita: {GB_GRATIS_MES:,} GB/mes; cada clic en «Actualizar datos» suma un refresco).")
    return total


def comparar() -> None:
    print("\nHoras de uso: BigQuery vs CSV (meses completos que ya están en el CSV)")
    salidas, base = V.uso_desde_bigquery(V.desde_uso())
    corte = V.corte_uso_csv()
    viejo = pd.read_csv(V.USO_DIR / "totales_mensual.csv")
    nuevo = salidas["totales_mensual"]
    llaves = ["Anio", "Mes", "Programa"]
    m = viejo.merge(nuevo, on=llaves, how="inner", suffixes=("_csv", "_bq"))
    m = m[(m["Anio"] * 100 + m["Mes"]) < (corte.year * 100 + corte.month)]  # el mes del corte venía incompleto
    if m.empty:
        print("  (no hay meses en común)")
    for met in V.MET:
        m[f"dif_{met}"] = m[f"{met}_bq"] - m[f"{met}_csv"]
    print(m[llaves + [c for met in V.MET for c in (f"{met}_csv", f"{met}_bq")]].to_string(index=False))
    ok = (m[[f"dif_{x}" for x in V.MET]].abs().max(axis=1) <= 0.1).mean() if len(m) else 0
    print(f"  Filas que cuadran (±0,1): {ok:.0%}. BigQuery llega hasta {pd.to_datetime(base['ultimo'], utc=True).max():%d/%m/%Y}.")

    print("\nTipos de recurso: conciliación del periodo en vivo (BigQuery) vs CSV")
    t = V.tipos_desde_bigquery(V.desde_tipos())
    c_csv = pd.read_csv(V.TIPOS_DIR / "recursos_conciliacion.csv")
    p0 = V.periodo_de(V.desde_tipos())
    print("  CSV:\n" + c_csv[c_csv["periodo"] >= p0].to_string(index=False))
    print("  BigQuery (con ROLES sin duplicados y Alianza IQS corregida; incluye datos posteriores al CSV):\n"
          + t["recursos_conciliacion"].to_string(index=False))


def congelar() -> None:
    desde = V.desde_uso()
    salidas, base = V.uso_desde_bigquery(desde)
    anios = set(int(x) for x in base["Anio"].unique())
    for nombre, df in salidas.items():
        p = V.USO_DIR / f"{nombre}.csv"
        viejo = pd.read_csv(p) if p.exists() else pd.DataFrame()
        V.fusionar_uso(viejo, df, anios).to_csv(p, index=False, encoding="utf-8")
    pv = V.USO_DIR / "cobertura_ventanas.csv"
    V.ventanas_uso(pd.read_csv(pv), base).to_csv(pv, index=False, encoding="utf-8")
    print(f"Horas de uso congeladas: años {sorted(anios)}.")
    dt_ = V.desde_tipos()
    for nombre, df in V.tipos_desde_bigquery(dt_).items():
        p = V.TIPOS_DIR / f"{nombre}.csv"
        viejo = pd.read_csv(p) if p.exists() else pd.DataFrame()
        V.fusionar_tipos(viejo, df, dt_).to_csv(p, index=False, encoding="utf-8")
    print(f"Tipos de recurso congelados desde el periodo {V.periodo_de(dt_)}. Haz commit de data/iq/usage_hours/ "
          "y data/iq/tipos_recursos/agregados/.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--comparar", action="store_true")
    ap.add_argument("--congelar", action="store_true")
    a = ap.parse_args()
    chequear()
    if a.comparar:
        comparar()
    if a.congelar:
        congelar()


if __name__ == "__main__":
    main()
