"""Controles da geometria variável no apoio da base 3D, com comprimentos em mm."""
from math import hypot, pi, sqrt

import pytest

from w250.dados import comparaveis, correspondente, ler
from w250.modelo.ancoragem import avaliar
from w250.modelo.arruela29 import calcular
from w250.modelo.campos import assinatura, entrada
from w250.modelo.detalhe29 import aplicar
from w250.modelo.geometria import REFERENCIA
from w250.modelo.pressao31 import verificar
from w250.modelo.rigidez import estimar
from w250.sensibilidade import parametros, salvo


IH = dict(nome="I 400 de teste", d=400., bf=200., tw=8., tf=14., r=12.)


@pytest.mark.parametrize("tipo,B,L,furo", [
    ("D32", 400., 610., 50.), ("D38", 400., 610., 50.), ("D44", 470., 690., 60.),
])
def test_area_liquida_e_rigidez_da_chapa(tipo, B, L, furo):
    assert estimar(32, tipo, perfil=REFERENCIA) == estimar(32, tipo)
    p = estimar(32, tipo, perfil=IH)
    assert (p["b"], p["l"], p["furo"]) == (B, L, furo)
    assert p["A_liq"] == pytest.approx(B*L - pi*furo**2)
    c = 32*sqrt(250./(3*20.))
    area = min(B*L - pi*furo**2, 4*B*c + 2*c*(L-c))
    assert p["k0"] == pytest.approx(24150/(1.85*sqrt(area))*(1+1/(1800/B+.3)))
    assert p["k0"] != estimar(32, tipo)["k0"]


def test_afastamento_da_arruela_mede_ate_a_mesa_e_o_filete():
    r = dict(perfil=IH, tipo="D38", diametro=38.1, furo=50., arruela=75., ta=12.5,
             t=32., solda="filetes", d=10., recuo=0.)
    a = calcular(r, 0., 0., soldada=True)
    assert a["afastamento_mm"] == pytest.approx(hypot(150.-37.5-100., 255.-37.5-200.-10.))
    assert a["margem_mm"] == 12.5
    assert a["perna_max_mm"] == 11.
    assert a["afastamento_mm"] != calcular(dict(r, perfil=None), 0., 0.)["afastamento_mm"]


def test_cones_bordas_e_limites_da_placa_ampliada():
    # Ações sintéticas para testar a avaliação do concreto isoladamente.
    hs = [dict(haste=i, x_mm=x, y_mm=y, T_kN=10., Vx_kN=0., Vy_kN=0., raiz_mm2=835.)
          for i, (x,y) in enumerate(((150,-255), (-150,-255), (150,255), (-150,255)), 1)]
    obj = dict(hastes=hs, resumo=dict(perfil=IH, tipo="D38", hef=400., diametro=38.1,
              area_apoio=2013., area_efetiva=906., furo=50., graute=60., Vx=0., Vy=0.,
              Tmax=10., Vmax=0., Uel=.1, C=0.), apoio=dict(C_kN=0., area_ativa_mm2=0.,
              area_bruta_menos_furos_mm2=400.*610. - pi*50.**2))
    a = avaliar(obj, bx=800., by=900., ex=50., ey=20.)
    g, = a["tracao"]["detalhes"]["grupos"]
    assert g["ca_mm"] == {"-X":300., "+X":200., "-Y":215., "+Y":175.}
    assert g["s_max_mm"] == 510.
    assert g["uniao_real_mm2"] == (300.+1200.)*(510.+1200.)
    assert g["ANc_real_mm2"] == 800.*900.
    with pytest.raises(ValueError, match="placa"):
        avaliar(obj, bx=390.)
    with pytest.raises(ValueError, match="placa"):
        avaliar(obj, by=645., ey=20.)
    obj["apoio"]["area_bruta_menos_furos_mm2"] = 340.*470. - pi*50.**2
    with pytest.raises(ValueError, match="área de apoio"):
        avaliar(obj)


def test_nao_reutilizar_hastes_ou_campo_de_outra_secao():
    base = ler("Bt44_5")
    fuste = dict(h=900., fck=25.)
    pacote = salvo(base, fuste)
    obj = dict(base, resumo=dict(base["resumo"], perfil=IH))
    assert entrada(obj)["perfil"] == IH
    assert correspondente(entrada(obj)) is None
    assert not list(comparaveis(obj["resumo"]))
    assert salvo(obj, fuste) is None
    assert parametros(obj, fuste)["b"] == 400.
    assert assinatura(obj) != assinatura(base)
    outro = dict(obj, resumo=dict(obj["resumo"], perfil=dict(IH, tw=9.)))
    assert assinatura(outro) != assinatura(obj)
    with pytest.raises(ValueError, match="hastes"):
        aplicar(obj)
    with pytest.raises(ValueError, match="hastes"):
        avaliar(obj)
    s = pacote["solucoes"][0]
    # O mesmo contorno da chapa ainda exige campo próprio para outra alma.
    r = dict(s["resumo"], perfil=dict(REFERENCIA, tw=8.))
    with pytest.raises(ValueError, match="outra solução"):
        verificar(dict(s, resumo=r), 15.)
