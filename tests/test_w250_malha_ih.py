"""Malha do pilar I/H e equilíbrio das cargas, sem fatoração do sistema global."""
from math import pi, sin, sqrt
from pathlib import Path

import numpy as np
import pytest

from w250.modelo.geometria import REFERENCIA, geometria


@pytest.fixture
def mesh(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "w250" / "modelo"))
    from solidos import mesh
    return mesh


@pytest.mark.parametrize("medidas,pad,ax,ay,altura", [
    ((148, 100, 4.3, 4.9, 10), 37.5, 120, 185, 1330),       # W 150
    ((317, 167, 7.6, 13.2, 10), 37.5, 130, 215, 1585),     # W 310
    ((299, 306, 11, 11, 16), 50., 220, 230, 1495),         # HP 310
    ((2000, 550, 16, 44.5, 0), 50., 345, 1080, 10000),     # VS 2000
])
def test_malha_placa_pilar_e_cargas(mesh, medidas, pad, ax, ay, altura):
    d,bf,tw,tf,r = medidas
    perfil = dict(nome="I/H", d=d, bf=bf, tw=tw, tf=tf, r=r)
    rad = 30 if pad==50 else 25
    q = mesh("B", 8, 44.5, leg=10, alma=6, pad=pad, rad=rad, perfil=perfil)
    np.testing.assert_allclose(q.xyz[-4:, :2], [[ax,-ay], [-ax,-ay], [ax,ay], [-ax,ay]])
    assert q.H == altura
    assert q.xyz[:, 2].max() == altura+44.5/2
    margem = 65 if pad==50 else 50
    np.testing.assert_allclose(np.max(q.xy,axis=0), [ax+margem,ay+margem])
    # Área exata da seção discretizada por seis cordas em cada concordância.
    area = 2*bf*tf+(d-2*tf)*tw + 4*r*r*(1-3*sin(pi/12))
    assert q.weights.sum() == pytest.approx(area, abs=1.e-5)
    # O transporte do corte para o topo não pode mudar o momento na placa.
    m = -15.e6/sqrt(2)
    np.testing.assert_allclose(q.applied, [12.e3,-16.e3,100.e3,m,m,0.], atol=1.e-6)


def test_malha_original_sem_alterar_o_acervo(mesh):
    p = dict(caso="T1", level=8, tfix=32., leg=10., pad=37.5, rad=25.)
    original = mesh(**p)
    explicita = mesh(**p, perfil=REFERENCIA)
    assert original.perfil is None and explicita.perfil == REFERENCIA
    assert original.xyz.shape == (44702,3)
    assert original.hexes.shape == (36768,8)
    for nome in ("xyz", "hexes", "weights", "load", "area"):
        np.testing.assert_array_equal(getattr(original,nome), getattr(explicita,nome))


@pytest.mark.parametrize("modo,tf,tw", [("mista", 25., 10.), ("total", 15., 25.)])
def test_nao_creditar_penetracao_maior_que_a_chapa(mesh, modo, tf, tw):
    with pytest.raises(ValueError, match="penetração total"):
        mesh("C1", 8, 19., solda=modo, perfil=dict(REFERENCIA,tf=tf,tw=tw))


@pytest.mark.parametrize("alteracao", [
    dict(tw=0.), dict(bf=7.), dict(d=15.), dict(r=-3.), dict(r=90.),
    dict(tw=float("nan")), dict(d=True), dict(d=float("inf")), dict(h=12.)
])
def test_secao_incompativel(alteracao):
    with pytest.raises(ValueError):
        geometria(dict(REFERENCIA, **alteracao))
