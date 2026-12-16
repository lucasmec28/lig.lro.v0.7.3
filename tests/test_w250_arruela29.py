"""Ensaios locais. N e mm, exceto os dados em polegadas do exemplo AISC."""
from math import hypot, log, pi, sqrt

import pytest

from w250.modelo.arruela29 import _anel, _furo, calcular


def _r(tipo="D38", **extra):
    db, df, s, ta = {"D32": (31.75, 50, 75, 9.5), "D38": (38.10, 50, 75, 12.5),
                     "D44": (44.45, 60, 100, 12.5)}[tipo]
    return dict(dict(tipo=tipo, diametro=db, furo=df, arruela=s, ta=ta,
                     t=32, solda="filetes", d=11, recuo=0), **extra)


def _roark(a, b, c, nu=.3):
    """Forma independente da Tabela 11.2, caso 1k. T = 1 N e D = 1 N mm.

    A: raio externo, B: raio da borda interna, r0: anel intermediário.
    Inclinação da borda interna e compatibilidade de Mt com Mr = 0.
    """
    A, B, r0 = c, a, b
    def coef9(r):
        return (r/(2*A))*((1+nu)*log(A/r) + .5*(1-nu)*(1-(r/A)**2))
    C7 = (1-nu**2)*(B/A-A/B)/2
    C9, L9 = coef9(B), coef9(r0)
    w = 1/(2*pi*r0)
    theta = -w*A**2/C7*(r0/B*C9-L9)
    return abs(theta)*(1-nu**2)/B


@pytest.mark.parametrize("tipo", ["D32", "D38", "D44"])
@pytest.mark.parametrize("soldada", [False, True])
def test_placa_anular_roark_e_limite(tipo, soldada):
    base = _r(tipo)
    r = calcular(base, 1000, 0, soldada=soldada)
    a, b, c = (r[k+"_mm"] for k in "abc")
    # Nos seis detalhes, o pico de Tresca está na borda interior.
    assert r["m_sd_N"] == pytest.approx(1000*_roark(a, b, c), rel=1e-12)
    assert r["Tflex_N"] == pytest.approx(345*base["ta"]**2/(6.6*_roark(a,b,c)))
    for f in (.9999999, 1.0000001):
        out = calcular(base, f*r["Tflex_N"], 0, soldada=soldada)
        assert out["Uflexao"] == pytest.approx(f, rel=1.e-12)
        assert (out["Uflexao"] > 1) == (f > 1)
    assert a < b < c and r["area_placa_mm2"] == pytest.approx(pi*(c*c-b*b))


def test_borda_externa_e_pico_no_anel_de_carga():
    # b=c, reação na borda extrema. Caso-limite de Roark para carga periférica.
    for a in (0.1, 0.5, 0.9):
        assert _anel(a, 1., 1.) == pytest.approx(4*pi*_roark(a, 1., 1.))
    # Vão radial muito pequeno, a diferença de momentos governa em b.
    a, b, c = 18., 18.3, 37.5
    ga = 4*pi*_roark(a, b, c)
    assert _anel(a,b,c) == pytest.approx(ga*(a/b)**2+.7*(1-(a/b)**2))
    assert _anel(a,b,c) > ga


def test_dg1_exemplo_4_7_6():
    # AISC DG1 3ª ed., pp. 95–96. Em polegadas e ksi. O guia usa 3,0 e
    # 1,5 em vez de 2,4 e 1,2. A razão vale 1,25 nos dois modos.
    vc, vr = _furo(1.5, 1.625, 4., .375, 65., 1.)
    assert 1.25*vc == pytest.approx(109.6875)
    assert 1.25*vr == pytest.approx(43.41796875)
    # Diferença do guia devida à aproximação de lc = 1,1875 para 1,19 e
    # arredondamentos intermediários das resistências nominais.
    assert .75*1.25*vc == pytest.approx(82.5, rel=.003)
    assert .75*1.25*vr == pytest.approx(32.6, rel=.003)
    assert .75*1.25*min(vc,vr) > 38./4


def test_solta_sem_corte_e_cobertura_no_fim_da_folga():
    r = calcular(_r(), 45e3, 80e3)
    assert r == calcular(_r(), 45e3, 0)
    assert r["Usolda"] == r["Umetal"] == r["Ucontato"] == r["Urasgamento"] == 0
    assert r["deslocamento_mm"] == pytest.approx(6.7)
    assert r["cobre_mm"] == pytest.approx(5.8)
    assert r["Tpunc_N"] == pytest.approx(pi*39.6*12.5*.6*345/1.10)
    assert r["Tapoio_N"] == pytest.approx(277112.1016)
    assert r["U"] == pytest.approx(45e3/48422.1778)
    with pytest.raises(ValueError, match="descobrir"):
        calcular(_r(furo=56), 45e3, 0)


def test_furo_demanda_e_solda_por_capacidade_plena():
    r = calcular(_r(), 0, 1.e3, soldada=True)
    fv = .45*pi*38.1**2/4*517/1.35
    assert r["Urasgamento"] == pytest.approx(1e3/88_500)
    assert r["Ucontato"] == pytest.approx(1e3/(2.4*38.1*12.5*450/1.35))
    assert r["Ufuro_integral"] == pytest.approx(fv/88_500)
    assert r["Ufuro_integral"] > 1 > r["U"]
    assert r["qsd_N_mm"] == pytest.approx(fv/300)
    assert r["Usolda"] == pytest.approx(fv/(300*.6*485*6/sqrt(2)/1.35))
    assert r["Umetal"] == pytest.approx(fv/(300*.6*345*12.5/1.1))
    assert calcular(_r(), 0, 0, soldada=True)["Usolda"] == r["Usolda"]
    assert calcular(_r(), 0, 88_501, soldada=True)["Urasgamento"] > 1


def test_cordao_biaxial_momento_e_inercia_por_quatro_lados():
    V = 120e3
    r = calcular(_r(t=63), 1.e3, V, soldada=True)
    # Carga diagonal, pico na quina. Inércia de dois lados horizontais e
    # dois verticais pelo teorema dos eixos paralelos.
    s = 75.
    J = 2*(s**3/12)+2*s*(s/2)**2
    M = V*(31.5+.75*12.5)
    qz = 2*(M/sqrt(2))*(s/2)/J
    assert r["qcap_N_mm"] < r["qacao_N_mm"]
    assert r["qsd_N_mm"] == pytest.approx(hypot(V/(4*s),qz))
    assert r["Usolda"] > 1


def test_filete_passa_no_limite_e_reprova_fora():
    for w in (5., 8.5):
        r = calcular(_r(), 0, 0, soldada=True, perna=w)
        assert (r["perna_min_mm"],r["perna_max_mm"]) == (5.,8.5)
        assert r["Udetalhe"] == 1
    for w in (4.99, 8.51):
        assert calcular(_r(), 0, 0, soldada=True, perna=w)["Udetalhe"] > 1
    assert calcular(_r(solda="total",d=0), 0, 0, soldada=True)["perna_max_mm"] == 11.


def test_interferencia_no_extremo_da_folga_solto():
    assert calcular(_r("D32"), 0, 0)["Udetalhe"] > 1
    assert calcular(_r("D32",recuo=5), 0, 0)["Udetalhe"] < 1
    assert calcular(_r("D32"), 0, 0, soldada=True)["Udetalhe"] < 1


@pytest.mark.parametrize("args", [(-1.,0.),(0.,-1.),(float("nan"),1.),(0.,float("inf")),(True,1.)])
def test_entradas_invalidas(args):
    with pytest.raises(ValueError):
        calcular(_r(), *args)
    with pytest.raises(ValueError):
        calcular(_r(), 0, 0, soldada=True, perna=0.)


def test_integracao_do_binario_nos_quatro_filetes():
    # Integração exata de grau dois por quadratura de Gauss a dois pontos
    # em cada lado. Vx = Vy para reproduzir a quina crítica da envoltória.
    s, V = 75., 130000.
    out = calcular(_r(t=50.), 0., V, soldada=True)
    F = V/sqrt(2)
    e = 25.+.75*12.5
    # Inverte o pico por unidade de comprimento para obter a inclinação
    # do campo linear qz = grad (x+y) nos quatro filetes.
    q = V/(4*s)
    assert out["qsd_N_mm"] == out["qacao_N_mm"]
    grad = sqrt(out["qsd_N_mm"]**2-q*q)/s
    qx = qy = q/sqrt(2)
    fx = fy = fz = mx = my = mz = 0.
    for i in (-1,1):
        for j in (-1,1):
            u, v = i*s/2, j*s/(2*sqrt(3))
            for x,y in ((u,v),(v,u)):
                qz = grad*(x+y)
                fx += qx*s/2
                fy += qy*s/2
                fz += qz*s/2
                mx += y*qz*s/2
                my -= x*qz*s/2
                mz += (x*qy-y*qx)*s/2
    assert (fx,fy,fz,mx,my,mz) == pytest.approx((F,F,0.,e*F,-e*F,0.), abs=1.e-7)
