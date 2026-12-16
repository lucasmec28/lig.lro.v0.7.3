"""Interferências em planta e no corte antes da solução do MEF."""
from copy import deepcopy
from itertools import product

import pytest

from w250.dados import acervo29
from w250.interferencias31 import avisos
from w250.modelo import ancoragem, arruela29
from w250.modelo.detalhe29 import aplicar
from w250.modelo.soldas import incorporar


def perfil(tipo="D38", **campos):
    db, df, lado, ta, g = {
        "D32": (31.75, 50., 75., 9.5, 60.),
        "D38": (38.10, 50., 75., 12.5, 60.),
        "D44": (44.45, 60., 100., 12.5, 70.),
    }[tipo]
    r = dict(tipo=tipo, t=44.5, d=10, alma=6, solda="filetes", recuo=0., hef=400.,
             diametro=db, furo=df, arruela=lado, ta=ta, graute=g)
    return dict(r, **campos)


FUSTE = dict(bx=700., by=800., h=900., ex=0., ey=0., fck=25., graute=50.)


def test_deslocamento_extremo_da_arruela():
    # hypot(120 - 37,5 - 74, 185 - 37,5 - 133 - 10) frente a (50 - 31,75)/2 + 0,75
    alerta, = avisos(perfil("D32"), FUSTE)
    assert all(k in alerta for k in ("arruela solta", "filete da mesa", "9,6177 mm", "9,875 mm"))
    assert avisos(perfil("D32", recuo=5), FUSTE) == []
    assert avisos(perfil("D32"), FUSTE, soldada=True) == []
    assert avisos(perfil("D38"), FUSTE) == []


@pytest.mark.parametrize("tipo", ["D32", "D38", "D44"])
def test_limites_da_geometria_reproduzem_o_calculo(tipo):
    for soldada, d, recuo, w in product((False,True), (6,10,11,12), (0,5), (4.,5.,6.,8.,8.5,9.,11.,15.)):
        r = perfil(tipo, d=d, recuo=recuo)
        indice = arruela29.calcular(r, 0., 0., soldada=soldada, perna=w)["Udetalhe"]
        assert bool(avisos(r, FUSTE, soldada, w)) == (indice > 1.)


def test_espaco_disponivel_e_efeito_da_terminacao():
    alerta, = avisos(perfil(), FUSTE, True, 9)
    assert "5 mm a 8,5 mm" in alerta and "espaço" in alerta
    assert avisos(perfil(recuo=5.), FUSTE, True, 9) == []
    assert avisos(perfil(solda="total", d=0, alma=0), FUSTE, True, 9) == []
    assert "borda da placa" in avisos(perfil(), FUSTE, True, 13)[0]
    assert "furo" in avisos(perfil(arruela=45.), FUSTE)[0]
    assert "porca pesada" in avisos(perfil(arruela=70.), FUSTE, True)[0]


@pytest.mark.parametrize("tipo,b,l,g", [("D38",340,470,60),("D44",410,550,70)])
def test_graute_limite_exato_e_faces_com_sinal(tipo,b,l,g):
    r = perfil(tipo)
    p = dict(FUSTE, bx=b+2*g, by=l+2*g, graute=200.)
    assert not avisos(r,p)
    assert "+X (3 mm), −Y (5 mm)" in avisos(r,dict(p,ex=3.,ey=-5.))[0]
    assert "−X (3 mm), +Y (5 mm)" in avisos(r,dict(p,ex=-3.,ey=5.))[0]
    assert "placa ultrapassa o fuste" in avisos(r,dict(p,ex=g+2))[0]


def test_cobrimentos_de_estudo_separados_do_limite_fisico():
    r = perfil()
    assert avisos(r, dict(FUSTE,h=498.227)) == []
    assert "49,999 mm" in avisos(r,dict(FUSTE,h=498.226))[0]
    assert "excedem o fuste" in avisos(r,dict(FUSTE,h=448.226))[0]
    assert "0 mm" in avisos(r,dict(FUSTE,h=448.227))[0]
    assert any("27,1766 mm" in s for s in avisos(r,dict(FUSTE,ex=168.)))


def test_alertas_nao_modificam_o_calculo():
    # O ensaio Bt44_5 usa o mesmo detalhe com arruela soldada da prévia.
    # A perna excessiva continua resultando em Udetalhe > 1 após o aviso.
    v = incorporar(acervo29("soldada"))
    r = v["resumo"]
    p = dict(FUSTE, h=450., ex=168., ey=-145.)
    anterior = deepcopy((r,p))
    assert len(avisos(r,p,True,9.)) == 4
    assert (r,p) == anterior
    obj = aplicar(v, soldada=True, perna=9., fck=p["fck"])
    anc = ancoragem.avaliar(obj, **p)
    assert obj["r29"]["Uarruela"] >= 9/8.5
    assert anc["painel"]["U"] > 0 and not anc["automatico"]
