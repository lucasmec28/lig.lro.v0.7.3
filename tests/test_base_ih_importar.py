"""Intercâmbio da base I/H 3D com dados sintéticos e sem resolver o MEF."""
import json
from pathlib import Path

import pytest
from streamlit.delta_generator import DeltaGenerator
from streamlit.testing.v1 import AppTest

from w250 import importar, secoes

ROOT = Path(__file__).resolve().parents[1]


def exemplo():
    args = dict(acoes=[98.4, -3.123456, 2., 8., -1.], t=32, d=8, alma=7, solda="filetes",
                i=13, hef=390., curta=True, tipo="D32", escala=.5, caminho="soldada",
                apoio_elastico=dict(h=800., fck=30.))
    p = dict(bx=950., by=880., h=800., ex=10., ey=-7., fck=30., fc_aci=27., graute=62.)
    return importar.projeto(args, "Exemplo de teste", p, dict(soldada=True, perna=7.5),
                            dict(Mz_kNm=-2.25, detalhe_preliminar=True, nota="exemplo"))


def texto(obj):
    return json.dumps(obj, ensure_ascii=False).encode("utf-8-sig")


def test_leitura_entrada_e_projeto():
    obj = exemplo()
    assert importar.decodificar(texto(obj)) == obj
    entradas = obj["inputs"]
    assert importar.decodificar(texto(entradas))["inputs"] == entradas
    del entradas["caminho"]
    assert importar.decodificar(texto(obj))["inputs"]["caminho"] == "soldada"
    with pytest.raises(ValueError, match="caminho"):
        importar.decodificar(texto(entradas))
    entradas["acoes"][3:] = [0., 0.]
    del entradas["apoio_elastico"]
    resultado = importar.decodificar(texto(entradas))
    assert resultado["inputs"] == entradas
    assert not resultado["arruelas"]["soldada"]


@pytest.mark.parametrize("erro", [
    dict(version=True), dict(family="outra"), dict(resultado="OK"),
    dict(inputs={}), dict(projeto="a"*121), dict(origem=dict(Mz_kNm="1")),
    dict(arruelas=dict(soldada=False, perna=None)), dict(arruelas=dict(soldada=True, perna=0)),
    dict(fuste=dict(exemplo()["fuste"], h=801.)), dict(fuste=dict(exemplo()["fuste"], bx=0)),
])
def test_projeto_invalido(erro):
    with pytest.raises(ValueError):
        importar.decodificar(texto(dict(exemplo(), **erro)))


@pytest.mark.parametrize("erro", [
    dict(acoes=[1., 2.]), dict(acoes=[float("nan")]*5), dict(acoes=[False]*5), dict(curta="sim"),
    dict(t=26), dict(tipo="outro"), dict(escala=True), dict(i=8), dict(solda="mista"),
    dict(perfil=dict(nome="Incompleto")), dict(apoio_elastico=dict(h=-1, fck=25)),
    dict(escala=3), dict(caminho="outro"), dict(hef=700), dict(d=13), dict(alma=0),
])
def test_entrada_invalida(erro):
    with pytest.raises(ValueError):
        importar.decodificar(texto(dict(exemplo()["inputs"], **erro)))


@pytest.mark.parametrize("conteudo", [b"\xff", b"[", b"[]", '{"t":19,"t":32}', b" "*(importar.LIMITE+1)])
def test_estrutura_invalida(conteudo):
    with pytest.raises(ValueError):
        importar.decodificar(conteudo)


def test_importacao_e_reexportacao(monkeypatch):
    saida = {}
    baixar = DeltaGenerator.download_button

    def capturar(self, label, data, file_name=None, *args, **kwargs):
        if label in ("Salvar entradas do MEF", "Salvar projeto da base"):
            saida[label] = json.loads(data)
        return baixar(self, label, data, file_name, *args, **kwargs)

    monkeypatch.setattr(DeltaGenerator, "download_button", capturar)
    tela = AppTest.from_file(str(ROOT / "app.py"), default_timeout=75).run()
    tela.button(key="nav_guide_card_base_w_biaxial").click().run()

    def abrir(obj):
        tela.file_uploader(key="w250_arquivo_json").set_value(("teste.json", texto(obj), "application/json")).run()
        assert not tela.exception

    obj = exemplo()
    nome = "W 310 x 52,0"
    obj["inputs"]["perfil"] = secoes.catalogo()[nome]
    tela.number_input(key="w250_LivreN").set_value(30.).run()
    tela.session_state["w250_calculado"] = "pendente"
    tela.session_state["w250_conf_exemplo"] = True
    tela.session_state["w250_doc_exemplo"] = "anterior"
    abrir(obj)
    assert not tela.error
    assert tela.selectbox(key="w250_perfil").value == nome
    assert tela.number_input(key="w250_LivreN").value == 98.4
    assert tela.number_input(key="w250_arruela_perna").value == 7.5
    assert not tela.checkbox(key="w250_referencia").value
    assert all(k not in tela.session_state for k in ("w250_calculado","w250_conf_exemplo","w250_doc_exemplo"))
    assert any("Mz = −2,25" in t.value or "Mz = -2,25" in t.value for t in tela.warning)
    assert any("Detalhe preliminar" in t.value for t in tela.warning)
    assert saida["Salvar entradas do MEF"] == obj["inputs"]
    tela.checkbox(key="w250_salvar_projeto").check().run()
    assert saida["Salvar projeto da base"] == obj
    tela.number_input(key="w250_LivreN").set_value(88.).run()
    abrir(dict(obj, version=2))
    assert tela.error and tela.number_input(key="w250_LivreN").value == 88.
    assert tela.selectbox(key="w250_perfil").value == nome
    simples = dict(obj["inputs"], solda="total", alma=0, d=0, i=9, escala=1.,
                   acoes=[111., 0., 0., 0., 0.], curta=False)
    for k in ("perfil", "apoio_elastico", "caminho"):
        del simples[k]
    abrir(simples)
    assert not tela.error and not tela.exception
    assert tela.selectbox(key="w250_perfil").value == secoes.PADRAO
    assert tela.checkbox(key="w250_referencia").value
    assert not tela.checkbox(key="w250_arruela_soldada").value
    assert saida["Salvar entradas do MEF"] == simples
    assert not any("Mz =" in t.value for t in tela.warning)


def serie():
    obj = exemplo()
    casos = {"Ação A": [1., 2., 0., 0., 0., 0.],
             "Ação B": obj["inputs"]["acoes"] + [-2.25]}
    obj["origem"].update(combinacoes=casos, combinacao="Ação B")
    return obj


@pytest.mark.parametrize("erro", [
    dict(combinacao="Z"), dict(combinacoes=[]), dict(combinacoes={}),
    dict(combinacoes={"Ação B": [0]*5}), dict(combinacoes={"Ação B": [True]*6}),
    dict(combinacoes={"x"*81: [0]*6}), dict(Mz_kNm=1.), dict(combinacoes={" ": [0]*6}),
    dict(combinacoes={str(i): [0]*6 for i in range(2001)}),
])
def test_serie_invalida(erro):
    obj = serie()
    obj["origem"].update(erro)
    with pytest.raises(ValueError):
        importar.decodificar(texto(obj))


def test_limite_utf8():
    with pytest.raises(ValueError, match="256 KiB"):
        importar.decodificar(json.dumps(dict(serie(), nota="ç"*132000), ensure_ascii=False))


def test_serie_e_troca(monkeypatch):
    saida = {}
    baixar = DeltaGenerator.download_button

    def capturar(self, label, data, file_name=None, *args, **kwargs):
        if label == "Salvar projeto da base":
            saida["projeto"] = json.loads(data)
            saida["texto"] = data
        return baixar(self, label, data, file_name, *args, **kwargs)

    monkeypatch.setattr(DeltaGenerator, "download_button", capturar)
    tela = AppTest.from_file(str(ROOT / "app.py"), default_timeout=75).run()
    tela.button(key="nav_guide_card_base_w_biaxial").click().run()
    obj = serie()
    obj["inputs"]["acoes"][0] = 44.
    tela.file_uploader(key="w250_arquivo_json").set_value(("serie.json", texto(obj), "application/json")).run()
    assert not tela.error and not tela.exception
    campo = "w250_combinacao_json"
    assert tela.selectbox(key=campo).value == "Ação B"
    assert tela.number_input(key="w250_LivreN").value == 44.
    assert any("diferem" in t.value for t in tela.warning)
    assert "Ação B (ações editadas)" in importar.titulo_mc("Ensaio", obj["origem"], obj["inputs"]["acoes"])
    tela.checkbox(key="w250_salvar_projeto").check().run()
    assert saida["projeto"] == obj
    assert "Ação B" in saida["texto"] and "\n" not in saida["texto"]
    tela.selectbox(key="w250_tp").select(38).run()
    tela.session_state["w250_conf_teste"] = True
    tela.session_state["w250_calculado"] = "pendente"
    tela.selectbox(key=campo).select("Ação A").run()
    assert not tela.exception and not tela.error
    novo = saida["projeto"]
    assert novo["origem"]["combinacao"] == "Ação A" and novo["origem"]["Mz_kNm"] == 0
    assert novo["inputs"]["acoes"] == [1., 2., 0., 0., 0.]
    assert novo["inputs"]["t"] == 38 and "caminho" not in novo["inputs"]
    assert novo["fuste"] == obj["fuste"] and novo["arruelas"] == obj["arruelas"]
    assert novo["projeto"] == obj["projeto"]
    assert all(k not in tela.session_state for k in ("w250_calculado", "w250_conf_teste"))
    assert not any("diferem" in t.value or "Mz =" in t.value for t in tela.warning)
    tela.number_input(key="w250_LivreVy").set_value(-12.).run()
    assert any("diferem" in t.value for t in tela.warning)
    tela.button(key="w250_restaurar_serie").click().run()
    assert tela.number_input(key="w250_LivreVy").value == 0.
    tela.radio(key="w250_presets").set_value("Mx").run()
    assert "origem" not in saida["projeto"]
    tela.radio(key="w250_presets").set_value("Livre").run()
    assert tela.selectbox(key=campo).value == "Ação A"
    tela.selectbox(key=campo).select("Ação B").run()
    assert not tela.exception and not tela.error
    assert saida["projeto"]["inputs"]["acoes"] == obj["origem"]["combinacoes"]["Ação B"][:5]
    assert saida["projeto"]["origem"]["Mz_kNm"] == -2.25
