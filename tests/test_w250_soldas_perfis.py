"""Geometria e resistências de seções diferentes da campanha W 250."""
from pathlib import Path

import numpy as np
import pytest

from w250.dados import ler
from w250.modelo.metal29 import calcular
from w250.modelo.premissas import geometria_soldas
from w250.modelo.redistribuicao import avaliar as redistribuir
from w250.modelo.soldas import incorporar


@pytest.mark.parametrize("modo,raio,malha,recuo,L_alma,L_interno", [
    ("filetes", 0., 8, 0., 336., 89.),
    ("filetes", 15., 10, 5., 326., 79.),
    ("mista", 8., 8, 0., 336., None),
    ("total", 15., 8, 0., 326., None),
])
def test_cortes_e_regioes_fundidas(monkeypatch, modo, raio, malha, recuo, L_alma, L_interno):
    # Mesmo caminho de importação de execucao.py. Sem montar a matriz global.
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "w250" / "modelo"))
    from junta import cortar
    from metal_base import avaliar_metal_base
    from penetracao import avaliar_penetracao
    from solidos import mesh
    from verificacoes import cortessolda

    perfil = dict(nome="I manual", d=390., bf=210., tw=10., tf=16., r=raio)
    q = mesh("C1", malha, 32., leg=10., alma=6., pad=37.5, rad=25., solda=modo, perfil=perfil)
    cortar(q)
    # Campo nulo para isolar as áreas dos cortes e as partições de PT.
    q.applied[:] = 0.
    q.load[:] = 0.
    u = np.zeros_like(q.xyz)
    out = dict(U=u, P=np.zeros(q.nn), R=np.zeros((4, 3)))
    metal = avaliar_metal_base(q, out, fk=np.zeros((*q.hexes.shape, 3)))
    pt = avaliar_penetracao(q, u)
    paredes = {s["secao"]: (s["largura_mm"], s["espessura_mm"]) for s in metal["locais_W"]}
    assert paredes == {"ExtS": (210., 16.), "ExtN": (210., 16.), "Alma": (L_alma, 10.)}
    assert len(metal["faixas_chapa"]) == 8
    if modo == "filetes":
        assert pt is None
    else:
        assert pt["area_mm2"] == pytest.approx(2*210*16 + (L_alma*10 if modo == "total" else 0))

    # Campo de teste de 1 kN/mm vertical em cada filete, independente de sua perna.
    tr = np.zeros((len(q.areas), 3))
    tr[:, 2] = 1000/q.aw
    cordoes, pontos = cortessolda(q, dict(tr=tr, Fs=tr*q.areas[:, None], jump=tr*0))
    for c in cordoes:
        nome = c["cordao"]
        L = L_alma if nome.startswith("Alma") else (210-2*recuo if nome.startswith("Ext") else L_interno)
        assert c["compr_mm"] == pytest.approx(L)
        assert c["Fz_kN"] == pytest.approx(L)
    r = dict(perfil=perfil, tipo="D38", malha="J" if recuo else "H", solda=modo, t=q.t,
             ct=0, Cw=0., recuo=recuo, escala=1., d=q.leg, alma=q.alma, n_est=len(pontos),
             errF=0., errM=0., residuo=0., cordao=None, qsd=None, qrd=None,
             Uq=max((c["Uq"] for c in cordoes), default=None),
             Utr=max((c["Utracao"] for c in cordoes), default=None))
    obj = incorporar(dict(resumo=r, cordoes=cordoes, estacoes=pontos, metal=metal, penetracao=pt))
    v = calcular(obj)
    tensoes = {a["secao"]: a["sigma_MPa"] for a in v["linhas"] if a["controle"] == "Duas faces"}
    esperado = {} if modo == "total" else {"Alma": 2000/10}
    if modo == "filetes":
        esperado.update(ExtS=2000/16, ExtN=2000/16)
    assert tensoes == pytest.approx(esperado)
    assert str(int(L_alma)) in geometria_soldas(r)


def test_recusar_troca_de_perfil_sem_recalcular():
    obj = ler("Bt32")
    obj["resumo"]["perfil"] = dict(nome="I manual", d=390., bf=210., tw=10., tf=16., r=15.)
    with pytest.raises(ValueError, match="geometria"):
        incorporar(obj)
    with pytest.raises(ValueError, match="metal-base"):
        calcular(obj)
    with pytest.raises(ValueError, match="histórico"):
        redistribuir(obj)
