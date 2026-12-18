"""Coerência entre rosca, porca, arruela, malha e ancoragem da base I/H."""
from math import pi
from pathlib import Path

import numpy as np
import pytest

from base_analitica_overlay.lro import base_medidas
from w250.modelo import ancoragem, arruela29, rigidez, tracao
from w250.modelo.bitolas import BITOLAS
from w250.modelo.geometria import geometria

# Colunas em polegadas ou pol². Valores de controle na ordem da Tabela 18.
DADOS = {
    'D19': (.75, .334, .302, .911, .758),
    'D22': (.875, .462, .419, 1.19, .885),
    'D25': (1., .606, .551, 1.50, 1.012),
    'D32': (1.25, .969, .890, 2.24, 1.251),
    'D38': (1.50, 1.405, 1.294, 3.12, 1.505),
    'D44': (1.75, 1.90, 1.74, 4.14, 1.759),
    'D50': (2., 2.50, 2.30, 5.32, 2.013),
}


def test_serie_da_tabela_18():
    assert list(BITOLAS) == list(DADOS)
    assert [b.nome for b in BITOLAS.values()] == list(base_medidas._T18)
    for codigo, b in BITOLAS.items():
        ref = base_medidas._T18[b.nome]
        assert b.db == base_medidas._DB[b.nome]
        # Os detalhes de R31 conservam a geometria de estudo dos mapas originais.
        if codigo not in ("D32", "D38", "D44"):
            assert (b.furo, b.lado, b.ta, b.gr, b.borda) == (
                ref.furo, ref.lado, ref.esp, ref.en, ref.a1)


@pytest.fixture
def modelo(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"w250"/"modelo"))
    import junta
    return junta


@pytest.mark.parametrize("tipo", DADOS)
def test_haste_porca_arruela_e_ancoragem(tipo, modelo):
    db, at, ar, abr, altura = DADOS[tipo]
    g = geometria(None, tipo)
    p = modelo.detalhes(tipo, 12.7, 400.)
    assert p.db == pytest.approx(25.4*db)
    np.testing.assert_allclose([p.At, p.Ar, p.Abr], 25.4**2*np.array([at, ar, abr]))
    assert p.Le == pytest.approx(12.7 + p.ta + p.gr + 400.)
    assert p.arm == pytest.approx(12.7/2 + p.gr + p.db/2)
    assert min(2*g.ax,2*g.ay) >= 4*p.db
    hmin = 400.+25.4*altura+10.
    with pytest.raises(ValueError, match='porca e a ponta'):
        tracao.conferir_altura(hmin-.1, 400., p.db)
    _,esp,cob = tracao.conferir_altura(hmin, 400., p.db)
    assert esp == pytest.approx(25.4*altura)
    assert cob == pytest.approx(0.)
    hastes = [dict(haste=i,x_mm=x,y_mm=y,T_kN=10.,Vx_kN=0.,Vy_kN=0.,raiz_mm2=p.Ar)
              for i,(x,y) in enumerate(g.hastes,1)]
    r = dict(tipo=tipo,diametro=p.db,area_apoio=p.Abr,area_efetiva=p.At,hef=p.hef,
             furo=2*p.rad,arruela=2*p.pad,ta=p.ta,graute=p.gr,t=12.7,d=6.,Tmax=10.,
             Vmax=0.,C=0.,Vx=0.,Vy=0.,Uel=0.)
    obj = dict(resumo=r,hastes=hastes,apoio=dict(area_ativa_mm2=0.,C_kN=0.))
    anc = ancoragem.avaliar(obj,bx=1000.,by=1200.,h=1000.,fck=30.,graute=60.)
    assert anc["tracao"]["detalhes"]["Np_kN"] == pytest.approx(8*abr*25.4**2*30/1e3)
    assert anc["aco_aci"]["phi_Nsa_kN"] == pytest.approx(.65*at*25.4**2*517/1e3)
    assert anc["aco_aci"]["phi_Vsa_kN"] == pytest.approx(.60*.8*.60*ar*25.4**2*517/1e3)
    medidas = base_medidas.a11(obj,anc)
    assert medidas['db'] == BITOLAS[tipo].nome
    for soldada in (True,False):
        ar29 = arruela29.calcular(r,10000.,1500.,soldada=soldada,perna=4. if p.ta==6.3 else 6.)
        assert min(ar29["cobre_mm"],ar29["margem_mm"],ar29["area_porca_mm2"]) > 0
        if soldada:
            assert ar29["perna_min_mm"] <= ar29["perna_mm"] <= ar29["perna_max_mm"]


@pytest.mark.parametrize('tipo', DADOS)
def test_malha_e_area_liquida(tipo, modelo):
    p = modelo.detalhes(tipo, 16., 400.)
    g = geometria(None,tipo)
    q = modelo.mesh('B',8,16.,leg=10.,alma=6.,pad=p.pad,rad=p.rad,tipo=tipo)
    np.testing.assert_allclose(q.xyz[-4:,:2],g.hastes)
    np.testing.assert_allclose(np.max(q.xy,axis=0),[g.B/2,g.L/2])
    for centro,anel in zip(g.hastes,q.ring):
        np.testing.assert_allclose(np.linalg.norm(q.xy[anel]-centro,axis=1),p.rad,atol=1.e-7)
    # Área descontada pela rigidez elástica com os quatro furos circulares reais.
    a = rigidez.estimar(16.,tipo)
    assert a["A_liq"] == pytest.approx(g.B*g.L-4*pi*p.rad**2)
    assert a["furo"] == 2*p.rad and a["k0"] > 0.
