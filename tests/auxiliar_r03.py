"""Sessão isolada para a regressão do formulário antigo de componentes."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


def abrir_legado():
    # O carregador instala as extensões do pacote e verifica suas assinaturas.
    raiz = Path(__file__).resolve().parents[1]
    carregador = AppTest.from_file(str(raiz / "app.py"), default_timeout=60).run()
    assert not carregador.error and not carregador.exception
    # A seleção pública da base W abre somente a R31. O interruptor abaixo
    # permite simular a saída e o retorno à tela R03 exclusivamente no teste.
    return AppTest.from_string(
        """
import streamlit as st
from lro.base_biaxial_ui import _render_legado

if st.checkbox("Mostrar formulário antigo", value=True, key="teste_r03"):
    _render_legado()
""",
        default_timeout=60,
    ).run()
