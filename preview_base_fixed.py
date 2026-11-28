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
from lro.base_plate_ui import render
render()
