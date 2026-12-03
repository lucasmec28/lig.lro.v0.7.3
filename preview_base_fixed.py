"""Revisão da placa de base: streamlit run preview_base_fixed.py."""
from pathlib import Path
import sys
import tempfile
import zipfile

import streamlit as st

ROOT = Path(__file__).resolve().parent
ANALYTIC = "Duas chapas laterais · analítico"


@st.cache_resource
def prepare():
    temp = tempfile.TemporaryDirectory(prefix="lro_base_review_")
    for name in ("codigo_lro.zip", "dg39_candidate.zip"):
        with zipfile.ZipFile(ROOT / name) as archive:
            archive.extractall(temp.name)
    return temp


st.set_page_config(page_title="Base W engastada · revisão", layout="wide", initial_sidebar_state="collapsed")
mode = st.radio("Modelo da base", [ANALYTIC, "Base Tipo 1 com linhas externas", "Montagem MEF por gabarito"],
                horizontal=True, key="bp_review_type")
if mode == ANALYTIC:
    html = (ROOT / "preview/placa_base_analitica.html").read_text(encoding="utf-8")
    st.download_button("Baixar cálculo para abrir no navegador", html, "placa_base_analitica.html", "text/html")
    st.iframe(html, height="content")
else:
    workspace = prepare()
    if workspace.name not in sys.path:
        sys.path.insert(0, workspace.name)
    import lro
    overlay = str(ROOT / "base_plate_overlay/lro")
    if overlay not in lro.__path__:
        lro.__path__.insert(0, overlay)
    if mode == "Montagem MEF por gabarito":
        from lro.base_layout_ui import render
        render(ROOT / "examples/base_W_gabarito_misto_R11.json")
    else:
        from lro.base_plate_ui import render
        render()
