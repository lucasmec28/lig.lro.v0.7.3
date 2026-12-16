"""Integração do corte alternativo sem confundir resultados locais e globais."""
from copy import deepcopy
from math import hypot
import json
import pytest
from w250.dados import acervo29, ler
from w250.modelo.ancoragem import avaliar, armadura_dedicada
from w250.modelo.detalhe29 import aplicar
from w250.modelo.leitura30 import resumo, tabelas
from w250.modelo.premissas import memoria
from w250.modelo.soldas import incorporar
from w250.sensibilidade import integrar, salvo


def serie(soldada, bx=750, by=900, perna=6.):
    p = dict(bx=bx, by=by, h=900., fck=25.)
    b = acervo29("soldada" if soldada else "solta")
    o = integrar(b, salvo(b, p), p, detalhe=dict(soldada=soldada, perna=perna))
    return o, avaliar(o, **p)


@pytest.mark.parametrize("bx,by,h,u,cr,apoio", [
    (750, 900, 3, 1.061845774824, "fundo_Y", 4.),
    (1100, 1200, 1, 1.1677146841, "frente_Y", .5),
])
def test_conservar_mapa_e_envolver_as_hastes(bx, by, h, u, cr, apoio):
    obj, a = serie(True, bx, by)
    d = a["r30"]
    assert d["condicao"] == "montagem" and not d["automatico"]
    assert d["muda"] and d["excessos"] == ["Uel"]
    assert all(z["V_kN"] == pytest.approx(5.) for z in obj["hastes"])
    assert obj["estudo_apoio"]["envoltoria"]["Uel"]["maximo"] == pytest.approx(.774316119)
    assert d["envoltoria"]["Uel"]["maximo"] == pytest.approx(u)
    assert len(d["cenarios"]) == 8
    caso = max(d["cenarios"], key=lambda c: c["Uel"])
    assert caso["cenario"] == cr and caso["fator"] == apoio
    assert max(caso["hastes"], key=lambda x: x["Uel"])["haste"] == h
    assert resumo(a) in memoria(obj, a) and "H"+str(h) in resumo(a)
    assert len(tabelas(a)[0][-1]) == 4 and len(tabelas(a, curta=True)[0][-1]) == 1
    assert json.loads(json.dumps(a,allow_nan=False))["r30"]["muda"] is True


def test_aco_do_par_governa_a_ancoragem_em_corte_no_fuste_largo():
    obj, a = serie(True, 3000., 3100.)
    vrd = a["aco_aci"]["phi_Vsa_kN"]
    assert a["r30"]["nominal_aco_V"] == pytest.approx(5./vrd)
    uv = hypot(3.,8.) / vrd
    assert a["painel"]["modos"]["aco_V"] == pytest.approx(uv)
    assert a["painel"]["UV"] == pytest.approx(uv)
    arm = armadura_dedicada(obj, a, [400.]*4, 420., True)
    assert all(c["UV"] == pytest.approx(uv) for c in arm["cenarios"])


def test_soltas_mantem_triagem_e_separam_aco_da_hipotese_de_contato():
    obj, a = serie(False)
    d = a["r30"]
    assert not d["automatico"] and d["condicao"] == "triagem"
    assert d["aco_V"] == d["nominal_aco_V"]
    assert d["envoltoria"]["Uel"]["adicional"] == pytest.approx(1.832607003)
    assert not d["muda"] and "Triagem" in resumo(a)
    assert len(d["cenarios"]) == 16
    assert max(c["UV_aco_ACI"] for c in d["cenarios"]) > d["aco_V"]
    assert "1,833" in memoria(obj,a)


def test_recusar_reuso_de_resultado_com_mesmo_fuste_e_arruela_distinta():
    obj, a = serie(True)
    for outro in (serie(False)[1], serie(True, perna=4.)[1]):
        with pytest.raises(ValueError, match="Detalhe"):
            memoria(obj, outro)
    copiado = deepcopy(obj)
    copiado["estudo_apoio"]["cenarios_armadura"][0]["modelo"]["r29"]["perna"] = 4.
    with pytest.raises(ValueError, match="Série"):
        avaliar(copiado,bx=750.,by=900.)
    assert "1,062" in memoria(obj, a)


@pytest.mark.parametrize("nome,codigo", [("B170","historico"), ("Mx15","sem_corte")])
def test_sem_fileira_simulada_em_campo_historico_ou_sem_corte(nome,codigo):
    a = avaliar(aplicar(incorporar(ler(nome)),soldada=True))
    d = a["r30"]
    assert d["condicao"] == codigo and not d["cenarios"]
    assert not tabelas(a) and not d["automatico"]
    assert d["envoltoria"]["Uel"]["adicional"] is None
