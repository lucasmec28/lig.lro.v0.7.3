"""Run: streamlit run preview_w_splice.py (isolated review, no production edits)."""
from pathlib import Path
import sys
import tempfile
import zipfile
import streamlit as st

ROOT=Path(__file__).resolve().parent

@st.cache_resource
def prepare():
    temp=tempfile.TemporaryDirectory(prefix='lro_splice_review_')
    for name in ('codigo_lro.zip','dg39_candidate.zip'):
        with zipfile.ZipFile(ROOT/name) as z:z.extractall(temp.name)
    return temp

workspace=prepare()
sys.path.insert(0,workspace.name)
import lro
lro.__path__.insert(0,str(ROOT/'w_splice_overlay/lro'))
st.set_page_config(page_title='Emenda W · revisão',layout='wide')
from lro.w_splice_biaxial_ui import render
render()
