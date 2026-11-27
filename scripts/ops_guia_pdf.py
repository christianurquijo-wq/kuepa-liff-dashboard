"""
Genera el PDF de la Guía paso a paso de Operaciones (mismo contenido que el Manual del dashboard).

    pip install markdown playwright && python -m playwright install chromium     (una sola vez)
    python scripts/ops_guia_pdf.py

Salida: assets/Guia_operaciones_STC_TCF10.pdf (el Manual la ofrece en «⬇️ Descargar en PDF»).
Vuelve a correrlo cada vez que cambies un texto de utils/ops_guia.py.
"""
from __future__ import annotations

import base64
import datetime as dt
import html
import sys
from pathlib import Path

import markdown

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from utils import ops_guia as G  # noqa: E402

SALIDA = RAIZ / "assets" / "Guia_operaciones_STC_TCF10.pdf"
COLOR_CAJA = {"ok": ("#EAF7EF", G.VERDE, "✅"), "ojo": ("#FFF6E0", G.AMARILLO, "⚠️"), "no": ("#FDECEA", G.ROJO, "⛔"),
              "info": ("#EAF3FD", G.AZUL, "💡")}

CSS = f"""
@page {{ size: A4; margin: 16mm 14mm 18mm; }}
body {{ font-family: Inter, 'Segoe UI', Arial, sans-serif; color: {G.TINTA}; font-size: 11pt; line-height: 1.45; }}
h1 {{ font-size: 24pt; margin: 0 0 4mm; color: {G.NARANJA}; }}
h2 {{ font-size: 17pt; margin: 0 0 4mm; padding-bottom: 2mm; border-bottom: 3px solid {G.NARANJA}; }}
h3 {{ font-size: 13.5pt; margin: 5mm 0 2mm; }}
h4 {{ font-size: 12pt; margin: 0 0 1mm; }}
section {{ page-break-before: always; }}
section.primera {{ page-break-before: avoid; }}
.portada {{ border: 2px solid {G.NARANJA}; border-radius: 12px; padding: 8mm; margin-bottom: 6mm; background: #FFF6F2; }}
.fig {{ margin: 3mm 0 1mm; page-break-inside: avoid; }} .fig img {{ width: 100%; }}
.pie {{ color: #6B7280; font-size: 9.5pt; margin: 0 0 4mm; text-align: center; }}
.caja {{ border-left: 5px solid; border-radius: 8px; padding: 3mm 4mm; margin: 3mm 0; page-break-inside: avoid; }}
.caja p {{ margin: 1mm 0; }} .caja ul, .caja ol {{ margin: 1mm 0 1mm 5mm; padding-left: 3mm; }}
.paso {{ display: flex; gap: 4mm; margin: 2.5mm 0; page-break-inside: avoid; }}
.num {{ flex: none; width: 9mm; height: 9mm; border-radius: 50%; background: {G.NARANJA}; color: #fff; font-weight: 700;
        display: flex; align-items: center; justify-content: center; }}
.paso p {{ margin: 0; }}
table {{ border-collapse: collapse; width: 100%; margin: 2mm 0 4mm; font-size: 10pt; page-break-inside: auto; }}
th, td {{ border: 1px solid #D5D9E0; padding: 2mm 2.5mm; text-align: left; vertical-align: top; }}
th {{ background: #F3F4F6; }}
.proceso {{ border: 1px solid #D5D9E0; border-radius: 10px; padding: 3.5mm 4.5mm; margin: 3mm 0; page-break-inside: avoid; }}
.proceso .meta {{ color: #4B5563; font-size: 9.5pt; margin-bottom: 2mm; }}
.cols {{ display: flex; gap: 6mm; }} .cols > div {{ flex: 1; }}
.cols ul {{ margin: 1mm 0; padding-left: 5mm; }}
.nohacer {{ background: #FDECEA; border-radius: 6px; padding: 2mm 3mm; margin-top: 2mm; font-size: 10pt; }}
pre {{ background: #0F1115; color: #E6E6E6; border-radius: 8px; padding: 3mm 4mm; font-size: 9.5pt;
       white-space: pre-wrap; word-break: break-all; page-break-inside: avoid; }}
.planb h4 {{ margin-top: 3mm; }}
code {{ background: #F3F4F6; padding: 0 1mm; border-radius: 3px; }}
"""


def md(t: str) -> str:
    return markdown.markdown(t, extensions=["tables", "sane_lists"])


def bloque(b: tuple) -> str:
    tipo = b[0]
    if tipo == "md":
        return md(b[1])
    if tipo == "fig":
        datos = base64.b64encode(b[1].encode()).decode()
        pie = f"<p class='pie'>{html.escape(b[2])}</p>" if len(b) > 2 and b[2] else ""
        return f"<div class='fig'><img src='data:image/svg+xml;base64,{datos}'></div>{pie}"
    if tipo == "caja":
        _, clase, titulo, texto = b
        fondo, borde, icono = COLOR_CAJA[clase]
        return (f"<div class='caja' style='background:{fondo};border-color:{borde}'><p><b>{icono} {html.escape(titulo)}</b>"
                f"</p>{md(texto)}</div>")
    if tipo == "pasos":
        return "".join(f"<div class='paso'><div class='num'>{i}</div><div><p><b>{html.escape(t)}</b></p>{md(x)}</div></div>"
                       for i, (t, x) in enumerate(b[1], 1))
    if tipo == "tabla":
        cab = "".join(f"<th>{html.escape(h)}</th>" for h in b[1])
        filas = "".join("<tr>" + "".join(f"<td>{md(str(c))}</td>" for c in f) + "</tr>" for f in b[2])
        return f"<table><thead><tr>{cab}</tr></thead><tbody>{filas}</tbody></table>"
    if tipo == "proceso":
        p = b[1]
        return (f"<div class='proceso'><h4>{html.escape(p['nombre'])}</h4>"
                f"<div class='meta'>{html.escape(p['robot'])} · <b>Cuándo corre:</b> {html.escape(p['cuando'])}</div>"
                f"<div class='cols'><div><b>Qué hace</b>{md(chr(10).join('- ' + x for x in p['que_hace']))}"
                f"<p><b>✔ Cómo sé que funcionó:</b> {html.escape(p['funciono'])}</p></div>"
                f"<div><b>Si falla</b>{md(chr(10).join('- ' + x for x in p['si_falla']))}</div></div>"
                f"<div class='nohacer'>⛔ <b>No hagas:</b> {html.escape(p['no_hacer'])}</div></div>")
    if tipo == "planb":
        return "<div class='planb'>" + "".join(
            f"<h4>{html.escape(f[0])} <span style='font-weight:400;color:#6B7280'>· proyecto {f[1]} · "
            f"{html.escape(f[3])}</span></h4><pre>{html.escape(G.comandos_plan_b(f))}</pre>" for f in b[1]) + "</div>"
    return ""


def documento() -> str:
    hoy = dt.date.today()
    partes = [f"<div class='portada'><h1>Guía de Operaciones · STC y TCF-10</h1>"
              f"<p><b>Para todo el equipo</b>, sin saber de Excel, Python, scripts ni GitHub: qué hace cada robot, cómo "
              f"leer el Panel de control, qué hacer si algo falla y el Plan B desde el PC.</p>"
              f"<p style='color:#6B7280'>Versión del {hoy:%d/%m/%Y} · Dashboard Kuepa › ⚙️ Operaciones › Manual y guía</p>"
              "</div>"]
    for i, (_, titulo, bloques) in enumerate(G.secciones()):
        partes.append(f"<section class='{'primera' if i == 0 else ''}'><h2>{html.escape(titulo)}</h2>"
                      + "".join(bloque(b) for b in bloques) + "</section>")
    return f"<!doctype html><html lang='es'><head><meta charset='utf-8'><style>{CSS}</style></head><body>" \
           f"{''.join(partes)}</body></html>"


def main() -> None:
    from playwright.sync_api import sync_playwright
    SALIDA.parent.mkdir(exist_ok=True)
    with sync_playwright() as p:
        nav = p.chromium.launch()
        pag = nav.new_page()
        pag.set_content(documento(), wait_until="load")
        pag.pdf(path=str(SALIDA), format="A4", print_background=True, display_header_footer=True,
                header_template="<span></span>",
                footer_template="<div style='font-size:8px;width:100%;text-align:center;color:#888'>"
                                "Guía de Operaciones STC y TCF-10 · página <span class='pageNumber'></span> de "
                                "<span class='totalPages'></span></div>",
                margin={"top": "16mm", "bottom": "18mm", "left": "14mm", "right": "14mm"})
        nav.close()
    print(f"PDF generado: {SALIDA}")


if __name__ == "__main__":
    main()
