"""Isolated review: streamlit run preview_base_fixed.py. Does not publish."""
from pathlib import Path
import sys
import tempfile
import zipfile
import streamlit as st

ROOT = Path(__file__).resolve().parent

@st.cache_resource
def prepare():
    temp = tempfile.TemporaryDirectory(prefix='lro_base_review_')
    for name in ('codigo_lro.zip', 'dg39_candidate.zip'):
        with zipfile.ZipFile(ROOT / name) as archive:
            archive.extractall(temp.name)
    return temp

workspace = prepare()
sys.path.insert(0, workspace.name)
import lro
lro.__path__.insert(0, str(ROOT / 'base_plate_overlay/lro'))
st.set_page_config(page_title='Base W engastada · revisão', layout='wide',initial_sidebar_state='collapsed')
mode = st.radio('Modelo da base', ['Base Tipo 1 com linhas externas', 'Montagem MEF por gabarito'],
                horizontal=True, key='bp_review_type')
if mode == 'Montagem MEF por gabarito':
    from lro.base_layout_ui import render
    render(ROOT / 'examples/base_W_gabarito_misto_R11.json')
else:
    from lro.base_plate_ui import render
    render()
