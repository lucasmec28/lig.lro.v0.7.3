"""R03. Mudanças que exigem nova conferência das premissas do nó."""

import json
import math
from dataclasses import replace

from joelho.geometria import abrir, fora_do_dominio, rec, salvar
from joelho.modelo import Caso, Entrada, perfis
from joelho.tela import _percentual
from streamlit.testing.v1 import AppTest


def formulario(p):
    t = AppTest.from_string("from joelho.tela import render\nrender()", default_timeout=60)
    t.session_state["joelho_rascunho"] = (p, "Exemplo")
    t.run()
    assert not t.exception
    return t


def atual(t):
    assert not t.exception
    return t.session_state["joelho_rascunho"][0]


def chave(t, campo):
    versao = t.session_state["joelho_versao"] if "joelho_versao" in t.session_state else 0
    return f"jw_{versao}_{campo}"


def test_confirmacao_do_momento_caduca_quando_o_lote_muda():
    t = formulario(Entrada(lb=3000, abaixo_mr=True))
    assert atual(t).abaixo_mr
    t.text_input(key=chave(t, "projeto")).set_value("Novo título").run()
    assert atual(t).abaixo_mr
    t.button(key=chave(t, "add")).click().run()
    assert not atual(t).abaixo_mr
    assert not t.checkbox(key=chave(t, "abaixo_mr")).value
    assert any("16 E" in w.value for w in t.warning)
    for x, v in zip(("n", "v", "m", "nv", "vv"), (55.0, 10.0, 8.0, 20.0, -10.0)):
        t.number_input(key=chave(t, "1" + x)).set_value(v)
    t.run()
    assert t.metric[0].value == "192,19%"
    t.checkbox(key=chave(t, "abaixo_mr")).check().run()
    assert t.metric[0].value == "96,10%"
    t.number_input(key=chave(t, "1m")).set_value(7.0).run()
    assert not atual(t).abaixo_mr and atual(t).casos[1].m == 7
    t.checkbox(key=chave(t, "abaixo_mr")).check().run()
    t.button(key=chave(t, "1del")).click().run()
    assert not atual(t).abaixo_mr and len(atual(t).casos) == 1


def test_aco_perfil_e_inclinacao_invalida_mr_sem_pedir_faixas_internas():
    t = formulario(Entrada(lb=3000, abaixo_mr=True))
    for widget, campo, valor in (
        ("selectbox", "aco_viga", "ASTM A36"),
        ("selectbox", "viga", "W 360 x 32,9"),
        ("number_input", "i", 0.0),
    ):
        entrada = getattr(t, widget)(key=chave(t, campo))
        if widget == "selectbox":
            entrada.select(valor).run()
        else:
            entrada.set_value(valor).run()
        assert not atual(t).abaixo_mr
        assert atual(t).zonas_confirmadas
        assert not any(b.key.endswith("confirmar_zonas") for b in t.button)
        t.checkbox(key=chave(t, "abaixo_mr")).check().run()
        assert atual(t).abaixo_mr


def test_faixas_mudam_de_significado_mesmo_com_codigo_valido():
    p = Entrada(
        i=0,
        zona_d=1,
        travado=True,
        enrijecer=False,
        apoio="restrito",
        casos=(Caso("Axial", 210, 0, 0, 0, -105),),
    )
    t = formulario(p)
    t.selectbox(key=chave(t, "viga")).select("W 360 x 32,9").run()
    assert not atual(t).zonas_confirmadas
    assert not abrir(salvar(atual(t)))[0].zonas_confirmadas
    assert t.metric[0].value == "92,96%"
    assert any("parcial" in w.value for w in t.warning)
    t.selectbox(key=chave(t, "zona_d")).select(3)
    t.selectbox(key=chave(t, "zona_e")).select(1)
    t.run()
    assert not atual(t).zonas_confirmadas
    t.button(key=chave(t, "confirmar_zonas")).click().run()
    assert atual(t).zonas_confirmadas
    assert t.metric[0].value == "100,92%"
    assert any("EXCEDE" in w.value for w in t.error)
    t.number_input(key=chave(t, "i")).set_value(5.0).run()
    assert not atual(t).zonas_confirmadas
    t.button(key=chave(t, "confirmar_zonas")).click().run()
    t.selectbox(key=chave(t, "pilar")).select("W 150 x 24,0").run()
    assert not atual(t).zonas_confirmadas


def test_arquivo_anterior_sinaliza_revisao_e_mantem_apoio_independente():
    p = Entrada(lb=3000, abaixo_mr=True, zona_d=1)
    obj = json.loads(salvar(p))
    obj["version"] = 2
    for k in ("zonas_confirmadas", "apoio"):
        obj["inputs"].pop(k)
    t = formulario(Entrada())
    t.file_uploader[0].set_value(("antigo.json", json.dumps(obj).encode(), "application/json")).run()
    t.button(key=chave(t, "importar")).click().run()
    assert any("R02 importado" in w.value for w in t.warning)
    assert atual(t) == replace(p, abaixo_mr=False, zonas_confirmadas=False)
    t.selectbox(key=chave(t, "apoio")).select("livre").run()
    assert atual(t).apoio == "livre" and atual(t).enrijecer and not atual(t).travado
    t.checkbox(key=chave(t, "enrijecer")).uncheck().run()
    t.checkbox(key=chave(t, "travado")).check().run()
    assert atual(t).apoio == "livre" and atual(t).travado


def test_sugestao_incompativel_nao_e_aplicada():
    p = Entrada(viga=perfis()["W 250 x 167,0 (H)*"])
    assert not rec(p)["sugestao_valida"]
    t = formulario(p)
    assert t.button(key=chave(t, "sugerir")).disabled
    assert not any("Sugestão inicial de oficina" in v.value for v in t.caption)
    assert any("Não há sugestão" in w.value for w in t.warning)
    assert atual(t) == p
    t.checkbox(key=chave(t, "enrijecer")).uncheck().run()
    assert not t.button(key=chave(t, "sugerir")).disabled


def test_sugestao_considera_a_projecao_da_mesa_do_pilar():
    w = perfis()["W 200 x 52,0 (H)"]
    t = formulario(Entrada(viga=w, pilar=w))
    t.button(key=chave(t, "sugerir")).click().run()
    assert atual(t).t == 8 and not fora_do_dominio(atual(t))


def test_formatacao_da_igualdade_numerica():
    assert _percentual(math.nextafter(1.0, 2.0)) == "100,00%"
    assert _percentual(1.000001) == "> 100%"
