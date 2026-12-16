"""Limites da distribuição de pressão e controles dos casos adicionais."""
import math
import json
import pytest
from w250.dados import ler, adicionais, casos, correspondente
from w250.modelo.redistribuicao import incorporar
from w250.modelo.ancoragem import avaliar
from w250.modelo.apoio import verificar

def situacao(x=0., y=0., C=5., area=5000.):
    return {"resumo":{"C":C,"furo":50.},
            "apoio":{"C_kN":C,"area_ativa_mm2":area,"centro_mm":[x,y]}}

@pytest.mark.parametrize("x,y",[(170,0),(-170,45),(0.,235),(0.,-235),(170.,-235.)])
def test_bordo(x,y):
    a=verificar(situacao(x,y),340.,470.,15.)
    assert a["estado"]=="bordo" and a["Umedia"]<1 and a["p_inferior_MPa"] is None
    json.dumps(a,allow_nan=False)

def test_faixa_e_canto():
    a=verificar(situacao(0.,234.),340.,470.,15.)
    assert a["p_inferior_MPa"]==pytest.approx(5000/(2*340))
    b=verificar(situacao(168.,232.),340.,470.,15.)
    assert b["p_inferior_MPa"]==pytest.approx(2*5000/(9*2*3))
    assert b["Umedia"]<1 and b["estado"]=="rever_pressao"
    d=verificar(situacao(),340.,470.,15.)
    assert d["p_inferior_MPa"]==pytest.approx(5000/(340*470-math.pi*50**2))

def test_sem_centro_ou_sem_contato():
    a=situacao();a["apoio"]["centro_mm"]=None
    assert verificar(a,340,470,15)["estado"]=="sem_centro"
    v=avaliar(ler("T160_Mx15_t63"),850,1000)
    assert v["apoio"]["estado"]=="sem_contato"
    assert v["painel"]["U"]==pytest.approx(.914957,abs=1.e-6)

@pytest.mark.parametrize("val",[171,float("inf"),float("nan")])
def test_dado_invalido(val):
    with pytest.raises(ValueError):verificar(situacao(val),340,470,15)

def test_centro_mais_critico_que_media():
    a=avaliar(ler("Bt50"),800,950)["apoio"]
    assert a["Umedia"]<1<a["U_inferior"]
    assert a["estado"]=="rever_pressao"

def test_grupo_e_painel():
    p=avaliar(ler("Mx30"))["painel"]
    assert p["U_sem_subconjuntos_cone"]<1<p["U"]
    for caso in ("T160_Mx15","T160_Mx15_t50","T160_Mx15_t63"):
        r=avaliar(ler(caso),800,950)
        assert r["painel"]["grupo"]["U"]>1
        assert avaliar(ler(caso),850,1000)["painel"]["U"]<1

def test_banco_adicional():
    assert len(casos())==52 and len(adicionais())==22 and not set(adicionais()).intersection(casos())
    for k in adicionais():
        o=ler(k);r=o["resumo"];d=incorporar(o)["redistribuicao"]
        assert not r["ct"] and not d["automatico"] and r["id"]==k
        assert d["erroF_N"]<.1 and d["erroM_Nmm"]<20.
        p={n:r[n] for n in ["t","d","tipo","hef","escala","curta"]}
        p.update(i={"H":8,"I":9,"M":13}[r["malha"]],acoes=[r[x] for x in ("N","Mx","My","Vx","Vy")])
        assert correspondente(p)==k
        json.dumps(avaliar(o),allow_nan=False)
