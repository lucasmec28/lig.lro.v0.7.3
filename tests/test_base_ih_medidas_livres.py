"""Entradas sintéticas da base I/H. A prévia, o JSON e o MEF usam o mesmo detalhe."""
import json
from pathlib import Path

import pytest
from streamlit.delta_generator import DeltaGenerator
from streamlit.testing.v1 import AppTest

from w250 import importar
from w250.modelo.bitolas import BITOLAS
from w250.modelo.soldas import malhas

ROOT = Path(__file__).resolve().parents[1]


def entrada(tipo="D22", t=12.7):
    return dict(acoes=[50., 0., 0., 0., 0.], tipo=tipo, t=t, d=6.25, alma=5.75,
                solda="filetes", i=malhas("filetes", 6.25)[0], hef=400., curta=False,
                escala=1., apoio_elastico=dict(h=900., fck=25.))


@pytest.mark.parametrize("tipo", ["D19", "D22", "D25", "D32", "D38", "D44", "D50"])
@pytest.mark.parametrize("t", [9.5, 12.7, 16])
def test_novas_medidas_em_json(tipo, t):
    a = entrada(tipo, t)
    assert importar.decodificar(json.dumps(a))["inputs"] == a


@pytest.mark.parametrize("troca", [dict(tipo=[]), dict(t=10.1), dict(d=.01),
                                   dict(alma=5.123), dict(alma=999.), dict(d=0.)])
def test_recusar_detalhe_nao_representavel(troca):
    with pytest.raises(ValueError):
        importar.decodificar(json.dumps(dict(entrada(), **troca)))


def test_editar_e_reabrir_medidas_livres(monkeypatch):
    arquivos = {}
    baixar = DeltaGenerator.download_button

    def capturar(self, label, data, file_name=None, *args, **kwargs):
        if label in ("Salvar entradas do MEF", "Salvar projeto da base"):
            arquivos[label] = json.loads(data)
        return baixar(self, label, data, file_name, *args, **kwargs)

    monkeypatch.setattr(DeltaGenerator, "download_button", capturar)
    tela = AppTest.from_file(str(ROOT / "app.py"), default_timeout=75).run()
    tela.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert not tela.exception and not tela.error
    assert tela.selectbox(key="w250_tipo").value == "D38"
    assert tela.selectbox(key="w250_tp").value == 44.5
    assert tela.number_input(key="w250_d").value == 10.
    assert tela.number_input(key="w250_alma").value == 6.
    tela.number_input(key="w250_LivreN").set_value(50.)
    tela.number_input(key="w250_d").set_value(6.25)
    tela.number_input(key="w250_alma").set_value(5.75)
    tela.selectbox(key="w250_tp").select(12.7)
    tela.selectbox(key="w250_tipo").select("D22").run()
    assert not tela.exception and not tela.error
    assert any("Ø22,225" in t.value for t in tela.markdown)
    assert any("fora da campanha" in t.value for t in tela.warning)
    assert arquivos["Salvar entradas do MEF"] == entrada()
    tela.checkbox(key="w250_salvar_projeto").check().run()
    projeto = arquivos["Salvar projeto da base"]
    for tipo in BITOLAS:
        tela.selectbox(key="w250_tipo").select(tipo).run()
        assert not tela.exception and not tela.error
        assert arquivos["Salvar projeto da base"]["inputs"] == entrada(tipo)
    tela.number_input(key="w250_d").set_value(10.)
    tela.number_input(key="w250_alma").set_value(6.)
    tela.selectbox(key="w250_tp").select(16).run()
    assert arquivos["Salvar projeto da base"]["inputs"]["t"] == 16
    tela.file_uploader(key="w250_arquivo_json").set_value(
        ("estudo.json", json.dumps(projeto).encode(), "application/json")).run()
    assert not tela.exception and not tela.error
    assert tela.number_input(key="w250_d").value == 6.25
    assert tela.number_input(key="w250_alma").value == 5.75
    assert tela.selectbox(key="w250_tp").value == 12.7
    assert tela.selectbox(key="w250_tipo").value == "D22"
    assert arquivos["Salvar entradas do MEF"] == entrada()
