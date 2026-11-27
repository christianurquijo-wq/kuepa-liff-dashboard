"""Dibuja en Streamlit la Guía paso a paso (contenido en utils/ops_guia.py). La usa pages/ops/0_Manual.py."""
from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

from utils import ops_guia as G

PDF = Path(__file__).resolve().parent.parent / "assets" / "Guia_operaciones_STC_TCF10.pdf"
_CAJAS = {"ok": st.success, "ojo": st.warning, "no": st.error, "info": st.info}
_ICONOS = {"ok": "✅", "ojo": "⚠️", "no": "⛔", "info": "💡"}


def _tabla_md(encabezados: list[str], filas: list[list[str]]) -> str:
    lineas = ["| " + " | ".join(encabezados) + " |", "|" + "---|" * len(encabezados)]
    lineas += ["| " + " | ".join(str(c).replace("|", "/") for c in f) + " |" for f in filas]
    return "\n".join(lineas)


def _proceso(p: dict) -> None:
    with st.container(border=True):
        st.markdown(f"#### {p['nombre']}")
        st.caption(f"{p['robot']} · **Cuándo corre:** {p['cuando']}")
        izq, der = st.columns([1.1, 1], gap="large")
        with izq:
            st.markdown("**Qué hace**\n" + "\n".join(f"- {x}" for x in p["que_hace"]))
            st.markdown(f"**✔ Cómo sé que funcionó:** {p['funciono']}")
        with der:
            st.markdown("**Si falla**\n" + "\n".join(f"- {x}" for x in p["si_falla"]))
            st.markdown(f"⛔ **No hagas:** {p['no_hacer']}")


def _bloque(b: tuple) -> None:
    tipo = b[0]
    if tipo == "md":
        st.markdown(b[1])
    elif tipo == "fig":
        # Como imagen (data URI): st.html limpia el SVG y no lo dibuja; así se ve igual en cualquier versión.
        datos = base64.b64encode(b[1].encode("utf-8")).decode()
        st.markdown(f"<img src='data:image/svg+xml;base64,{datos}' alt='{b[2] if len(b) > 2 else ''}' "
                    "style='width:100%;max-width:1000px;display:block;margin:6px auto 2px;border-radius:16px'>",
                    unsafe_allow_html=True)
        if len(b) > 2 and b[2]:
            st.caption(b[2])
    elif tipo == "caja":
        _, clase, titulo, texto = b
        _CAJAS[clase](f"**{titulo}**\n\n{texto}", icon=_ICONOS[clase])
    elif tipo == "pasos":
        for i, (titulo, texto) in enumerate(b[1], 1):
            n, t = st.columns([0.07, 0.93], vertical_alignment="top")
            n.markdown(f"<div style='background:{G.NARANJA};color:#fff;border-radius:50%;width:2.1rem;height:2.1rem;"
                       f"display:flex;align-items:center;justify-content:center;font-weight:700;font-size:1.05rem'>{i}"
                       f"</div>", unsafe_allow_html=True)
            t.markdown(f"**{titulo}**  \n{texto}")
    elif tipo == "tabla":
        st.markdown(_tabla_md(b[1], b[2]))
    elif tipo == "proceso":
        _proceso(b[1])
    elif tipo == "planb":
        for fila in b[1]:
            st.markdown(f"**{fila[0]}** · proyecto {fila[1]} · {fila[3]}")
            st.code(G.comandos_plan_b(fila), language="powershell")


def render_guia() -> None:
    c1, c2 = st.columns([3.2, 1.2], vertical_alignment="center")
    c1.markdown("**Guía para todo el equipo** (sin saber de Excel, Python ni GitHub): qué hace cada robot de **STC** y "
                "**TCF-10**, cómo leer el Panel, qué hacer si algo falla y el Plan B desde el PC.")
    if PDF.exists():
        c2.download_button("⬇️ Descargar en PDF", PDF.read_bytes(), PDF.name, "application/pdf",
                           use_container_width=True, help="Para imprimir o tenerla a mano si el dashboard no abre.")
    secciones = G.secciones()
    for pestaña, (_, _, bloques) in zip(st.tabs([t for _, t, _ in secciones]), secciones):
        with pestaña:
            for b in bloques:
                _bloque(b)
