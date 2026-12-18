"""Malha e tensões de verificação com filetes definidos pelo usuário."""
from math import sqrt
from pathlib import Path

import numpy as np
import pytest

from w250.modelo.bitolas import BITOLAS
from w250.modelo.geometria import geometria
from w250.modelo.soldas import malhas, validar_detalhe, validar_espaco


@pytest.mark.parametrize("t,tipo,mesa,alma,r", [
    (9.5, "D19", 4.5, 3.2, 10.),
    (12.7, "D22", 6.25, 5.75, 9.8),
    (16., "D25", 7., 4., 0.),
    (9.5, "D32", 9.95, 4.25, 9.8),
    (12.7, "D38", 12., 10., 10.),
    (16., "D44", 15.5, 7.5, 10.),
    (16., "D50", 6.75, 12.5, 10.),
    (9.5, "D19", 0., 5.5, 10.),
])
def test_malha_e_garganta_livres(monkeypatch, t, tipo, mesa, alma, r):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "w250" / "modelo"))
    from junta import cortar
    from metal_base import avaliar_metal_base
    from solidos import DNS, mesh
    from verificacoes import cortessolda

    perfil = dict(nome="I/H de ensaio", d=200., bf=100., tw=4.3, tf=5.2, r=r)
    b = BITOLAS[tipo]
    modo = "filetes" if mesa else "mista"
    i = malhas(modo, mesa)[0]
    validar_detalhe(modo, mesa, alma, i, 1.)
    validar_espaco(modo, mesa, alma, geometria(perfil, tipo), b.lado/2)
    q = mesh("B", i, t, mesa, pad=b.lado/2, rad=b.furo/2, alma=alma,
             solda=modo, perfil=perfil, tipo=tipo)
    cortar(q)
    assert q.leg == mesa and q.alma == alma
    assert q.t == t
    for j in range(0, len(q.hexes), 2048):
        x = q.xyz[q.hexes[j:j+2048]]
        assert np.linalg.det(DNS.transpose(0, 2, 1) @ x[:, None]).min() > 1.e-7

    # Campo nulo para verificar o corte do perfil e as faixas de metal-base.
    q.applied[:] = 0.
    q.load[:] = 0.
    out = dict(U=np.zeros_like(q.xyz), P=np.zeros(q.nn), R=np.zeros((4, 3)))
    metal = avaliar_metal_base(q, out, fk=np.zeros((*q.hexes.shape, 3)))
    assert len(metal["faixas_chapa"]) == 8
    # Tração unitária no plano da garganta em todas as estações.
    tr = np.zeros((len(q.areas), 3))
    tr[:, 2] = 1.
    cordoes, _ = cortessolda(q, dict(tr=tr, Fs=tr*q.areas[:, None], jump=tr*0))
    assert len(cordoes) == (8 if mesa else 2)
    for c in cordoes:
        d = alma if c["cordao"].startswith("Alma") else mesa
        a = d/sqrt(2)
        assert c["garganta"] == pytest.approx(a)
        assert c["Fz_kN"] == pytest.approx(a*c["compr_mm"]/1000)
        assert c["qrd_kN_mm"] == pytest.approx(.60*485*a/1.35/1000)


def test_limites_geometricos_sem_mudar_a_perna():
    g = geometria()
    with pytest.raises(ValueError, match="espaço"):
        validar_espaco("filetes", 20., 6., g, 37.5)
    with pytest.raises(ValueError, match="sobrepõem"):
        validar_espaco("filetes", 11., 11., g, 37.5)
    with pytest.raises(ValueError, match="corte"):
        validar_espaco("filetes", 9., 80., g, 37.5)
    for valor in (True, .01, 6.123, float("inf"), float("nan")):
        with pytest.raises(ValueError):
            validar_detalhe("filetes", valor, 4., 13, 1.)
