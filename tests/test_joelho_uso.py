"""Ciclo de uso do topo W/HP, projeções, índices, intercâmbio e emissão."""

from dataclasses import replace
from io import BytesIO
from zipfile import ZipFile

from docx import Document
import pytest
from streamlit.testing.v1 import AppTest

from joelho.calculo import calcular
from joelho.desenho import desenhar
from joelho.geometria import abrir, salvar, fora_do_dominio
from joelho.memoria import gerar
from joelho.modelo import Entrada, Caso, envoltoria, perfis


def _tela():
    t = AppTest.from_string("from joelho.tela import render\nrender()", default_timeout=50).run()
    assert not t.exception and not t.error
    return t


def test_mudar_perfil_sugerir_e_trocar_enrijecedores():
    t = _tela()
    t.selectbox(key="jw_0_viga").select("HP 200 x 53,0 (H)").run()
    t.button(key="jw_0_sugerir").click().run()
    p, _ = t.session_state["joelho_rascunho"]
    assert p.viga.nome.startswith("HP") and p.b == 95
    t.checkbox(key="jw_1_enrijecer").uncheck().run()
    assert not t.exception
    assert not any(w.label.startswith("Espessura") for w in t.number_input)
    t.checkbox(key="jw_1_enrijecer").check().run()
    assert t.number_input(key="jw_1_b").value == 95


def test_incluir_remover_e_importar():
    t = _tela()
    t.number_input(key="jw_0_0m").set_value(8.75).run()
    t.button(key="jw_0_add").click().run()
    t.number_input(key="jw_1_1v").set_value(23.0).run()
    p, _ = t.session_state["joelho_rascunho"]
    assert len(p.casos) == 2 and p.casos[0].m == 8.75 and p.casos[1].v == 23
    t.button(key="jw_1_0del").click().run()
    assert t.number_input(key="jw_2_0v").value == 23
    t.file_uploader[0].set_value(("estudo.json", salvar(p, "Teste"), "application/json")).run()
    t.button(key="jw_2_importar").click().run()
    assert not t.exception
    assert t.session_state["joelho_rascunho"] == (p, "Teste")
    assert len(t.get("download_button")) == 4


def test_aviso_nao_impede_visualizacao():
    t = _tela()
    t.number_input(key="jw_0_i").set_value(25.0).run()
    assert not t.exception and t.dataframe
    assert any("diagnóstico" in x.value for x in t.error)
    assert len(t.get("download_button")) == 4


@pytest.mark.parametrize("enrijecer", [True, False])
def test_memoria_identica_ao_calculo(enrijecer):
    p = Entrada(enrijecer=enrijecer, casos=(Caso("ELU A"), Caso("ELU B", -10, 15, -5)))
    r = calcular(p)
    imagem = desenhar(p)
    assert imagem != desenhar(replace(p, enrijecer=not enrijecer))
    for detalhada in (False, True):
        doc = gerar(p, r, imagem, detalhada, projeto="Exemplo")
        d = Document(BytesIO(doc))
        assert len(d.tables) == 2 and len(d.inline_shapes) == 1
        assert len(d.tables[1].rows) == 1 + sum(not j.info for _, j in envoltoria(r))
        with ZipFile(BytesIO(doc)) as z:
            xml = z.read("word/document.xml").decode()
            assert "ELU B · 45 kN" in xml
            assert ("<m:f>" in xml) is detalhada
            assert ("Grupo elástico" in xml) is detalhada
            assert ("Enrijecedores · largura" in xml) is enrijecer
    with pytest.raises(ValueError):
        gerar(p, r[:-1], imagem)


@pytest.mark.parametrize(
    "alvo", [Entrada(i=20), Entrada(c=8), Entrada(b=57), Entrada(pilar=perfis()["HP 200 x 53,0 (H)"])]
)
def test_fora_do_dominio_tem_diagnostico(alvo):
    assert fora_do_dominio(alvo)
    assert calcular(alvo)[0].avisos


def test_reserva_nome_piso_e_tipo():
    with pytest.raises(ValueError):
        salvar(Entrada(casos=(Caso("Teste · 45 kN"),)))
    with pytest.raises(ValueError):
        abrir(salvar(Entrada()).replace(b'"enrijecer": true', b'"enrijecer": 1'))
    with pytest.raises(ValueError):
        abrir(salvar(Entrada()).replace(b'"lro_joelho_w"', b'"outra"'))


def test_controles_do_no_sem_repetir_secoes_das_barras():
    p = Entrada()
    r = calcular(p)
    indices = {j.nome: j for j in r[0].itens}
    assert "Viga · axial de referência" not in indices
    assert "Pilar · tensão normal" not in indices
    assert "Painel · cisalhamento" in indices
    assert not fora_do_dominio(p)


def test_troca_de_configuracao_reclassifica_o_excesso():
    t = _tela()
    assert not any("balanço" in x.label.lower() for x in t.number_input)
    assert t.button(key="jw_0_importar").disabled
    assert "Baixar JSON" in [x.label for x in t.get("download_button")]
    p = Entrada(casos=(Caso("B", -85, 22, -4, 90, 40),))
    t.file_uploader[0].set_value(("sim.json", salvar(p), "application/json")).run()
    t.button(key="jw_0_importar").click().run()
    assert not t.exception and not t.error and len(t.dataframe) == 2
    assert t.metric[0].value == "73,97%"
    assert any("SEM REFORÇO EXCEDE" in y.value for y in t.warning)
    assert t.dataframe[0].value["Uso (%)"].max() < 100
    t.checkbox(key="jw_1_enrijecer").uncheck().run()
    assert not t.exception and len(t.dataframe) == 1
    assert t.metric[0].value == "120,40%"
    assert any("EXCEDE" in y.value for y in t.error)
    assert t.dataframe[0].value["Uso (%)"].max() > 120
