"""Verificações por estática e limites numéricos do topo W/HP."""

import json
from dataclasses import replace
from math import hypot, sqrt

import pytest
from joelho.calculo import calcular, fluxo_mesa
from joelho.geometria import abrir, rec, salvar
from joelho.modelo import Caso, Entrada, excede, perfis


def item(r, nome):
    return next(j for j in r.itens if j.nome == nome)


@pytest.mark.parametrize("e", [-13.0, -3.0, 0.0, 3.0, 13.0])
def test_endpoints_por_resultantes_triangulares(e):
    # Para a distribuição linear, decompor a carga em dois triângulos,
    # com resultantes aplicadas a L/3 de cada borda do trecho.
    P, V, L = 41000, 3500, 28
    f2 = P * (L / 2 + e - L / 3) / (L / 3)
    f1 = P - f2
    esperado = hypot(2 * max(abs(f1), abs(f2)), V) / L
    assert fluxo_mesa(P, V, e, L) == pytest.approx(esperado)


@pytest.mark.parametrize(
    "b,c,d,percentual", [(45, 17, 5, 148.85259548), (45, 17, 6, 124.04382957), (47, 14, 5, 97.6072)]
)
def test_excentricidade_na_solda_da_mesa(b, c, d, percentual):
    p = Entrada(
        i=0,
        travado=True,
        aco_chapa="ASTM A572 Gr. 50",
        t=8,
        b=b,
        c=c,
        viga=perfis()["W 360 x 39,0"],
        da=4,
        de=d,
        casos=(Caso("M", 0, 0, 16),),
    )
    (r,) = calcular(p)
    j = item(r, "Par · filetes nas mesas")
    base = item(r, "Par · metal-base junto à mesa")
    assert j.unidade == base.unidade == "N/mm" and j.sd == base.sd
    assert j.rd == pytest.approx(2 * d * 485 * 0.60 / (sqrt(2) * 1.35))
    assert base.rd == pytest.approx(2 * d * 345 * 0.60 / 1.10)
    assert j.u * 100 == pytest.approx(percentual, abs=5e-5)
    assert not r.pendencias
    if c == 17 and d == 5:
        # Mesmo sem V, o fluxo limitado pela resistência não equilibra P e Pe.
        P = 8e6 / 194.8
        M = P * abs(27 * 331.6 / (331.6 - 17) - 31)
        assert j.rd * 28**2 / 4 * (1 - (P / (28 * j.rd)) ** 2) < M
        assert excede(j.u) and r.pior == j


@pytest.mark.parametrize("i,n,v,m,vv", [(0, 10, 0, 5, 120), (10, 10, 5, -10, 55), (-10, -20, 16, -20, -130)])
@pytest.mark.parametrize("chapas", [False, True])
def test_painel_invariante_ao_espelhamento(i, n, v, m, vv, chapas):
    P = (n - v * i / 100) / hypot(1, i / 100)
    ve = -P - vv
    direto = Entrada(i=i, enrijecer=chapas, casos=(Caso("D", n, v, m, 330, vv),))
    espelho = replace(direto, i=-i, casos=(Caso("E", n, -v, -m, 330, ve),))
    for a, b in zip(calcular(direto), calcular(espelho), strict=True):
        j, k = [item(r, "Painel · cisalhamento") for r in (a, b)]
        assert (j.sd, j.rd, j.u) == pytest.approx((k.sd, k.rd, k.u))
        assert a.pior.u == pytest.approx(b.pior.u)
    if i == 0:
        assert j.sd == pytest.approx(120 + 22.5 + 5000 / 194.8)


def test_piso_nao_descarta_reducao_axial_ou_oculta_inconsistencia():
    p = Entrada(i=0, casos=(Caso("A", 0, 20, 3, 280, 30),))
    real, minimo = calcular(p)
    R = 0.6 * 200 * 4.3 * 345 / 1100
    for r, n in ((real, 280), (minimo, 305)):
        assert item(r, "Painel · cisalhamento").rd == pytest.approx(R * (1.4 - n / (1.94 * 345)))
    p = replace(p, casos=(Caso("B", 0, 20, 3, 1, 30),))
    assert all(any("equilíbrio" in aviso for aviso in r.pendencias) for r in calcular(p))


def test_resultante_fora_da_projecao_com_sobreposicao_parcial():
    p = Entrada(
        pilar=perfis()["W 360 x 39,0"],
        viga=perfis()["HP 250 x 62,0 (H)"],
        i=0,
        travado=True,
        b=120,
        c=14,
        t=16,
        dm=9,
        da=5,
        de=8,
        casos=(Caso("M", 0, 0, 80),),
    )
    (r,) = calcular(p)
    assert rec(p)["sobreposicao"] > 0
    assert any("Transferência transversal" in v for v in r.pendencias)
    assert not any("Transferência transversal" in v for v in calcular(replace(p, b=90))[0].pendencias)


@pytest.mark.parametrize("desvio", [-0.001, 0, 0.001])
def test_igualdade_exata_sem_relaxar_o_limite(desvio):
    p = Entrada(
        i=0,
        viga=perfis()["W 150 x 24,0"],
        enrijecer=False,
        travado=True,
        apoio="restrito",
        da=4,
        casos=(Caso("S", 0, 0, 9.74, 0, 148.72 + desvio),),
    )
    j = item(calcular(p)[0], "Painel · cisalhamento")
    assert (j.u == 1) == (desvio == 0)
    assert excede(j.u) == (desvio > 0)


def test_esquema_estrito_v3():
    p = Entrada(zonas_confirmadas=False, apoio="livre")
    blob = salvar(p)
    assert abrir(blob)[0] == p
    assert any("faixas" in v for v in calcular(p)[0].pendencias)
    for campo, valor in [("apoio", True), ("zonas_confirmadas", 1), ("apoio", "sim")]:
        d = json.loads(blob)
        d["inputs"][campo] = valor
        with pytest.raises(ValueError):
            abrir(json.dumps(d))
