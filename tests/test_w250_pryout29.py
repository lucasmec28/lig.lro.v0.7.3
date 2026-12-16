"""Contraprova do corte oblíquo para o retângulo de chumbadores da W 250."""
import json
from itertools import product
from math import hypot
from random import Random

import pytest

from w250.modelo.corte import avaliar


def _hastes(vx, vy, quatro=False):
    pontos = [(120, -185), (-120, -185), (120, 185), (-120, 185)]
    return [dict(haste=i, x_mm=x, y_mm=y,
                 Vx_kN=vx/4 if quatro else vx/2 if vx*x > 0 else 0.,
                 Vy_kN=vy/4 if quatro else vy/2 if vy*y > 0 else 0.)
            for i, (x, y) in enumerate(pontos, 1)]


def _rodar(hastes, hef=400., **opcoes):
    return avaliar(hastes, 620., 750., hef, 30., 38.1, 2000., 900., **opcoes)


@pytest.mark.parametrize("sx,sy", [(1,-1), (-1,-1), (1,1), (-1,1)])
def test_resultante_tres_hastes_bloco_estreito(sx, sy):
    # Contas fechadas de docs/BASE_BIAXIAL_ANCORAGEM.md, em kN e mm.
    hastes = _hastes(sx*30., sy*40.)
    antigo = _rodar(hastes)
    novo = _rodar(hastes, vetor=True)
    d = novo["detalhes"]
    assert d["bordas"] == antigo["detalhes"]["bordas"]
    assert d["pryout_vetorial"] and "pryout_vetorial" not in antigo["detalhes"]
    assert antigo["modos"]["pryout"] == pytest.approx(.2674129704)
    p = d["pryout_critico"]
    assert p["metodo"] == "vetorial" and p["caso"] == "grupo"
    assert len(p["hastes"]) == 3
    assert p["centroide_mm"] == pytest.approx((sx*40., sy*185/3))
    assert (p["xR_mm"], p["yR_mm"]) == pytest.approx((0., 0.))
    assert p["Vsd_kN"] == 50.
    c = p["cone"]
    assert c["hef_calc_mm"] == pytest.approx(190/1.5)
    assert c["ANc_mm2"] == pytest.approx(620*750 - 240*370)
    assert c["psi_ec"] == pytest.approx(190**2/(190+40)/(190+185/3))
    assert p["Vrd_kN"] == pytest.approx(178.39186026)
    assert novo["modos"]["pryout"] == pytest.approx(50/178.39186026)
    assert c["U"] == pytest.approx(p["U"]*p["kcp"])
    assert sum(r["metodo"] == "modulos" for r in d["pryout"]) == 7
    casos = {r["caso"]: r["Vsd_kN"] for r in d["pryout"] if r["metodo"] == "vetorial"}
    assert casos == {"grupo": 50., "fileira_X": 30., "fileira_Y": 40.}
    json.dumps(novo, allow_nan=False)


def test_momento_no_eixo_do_fuste_e_grupos_separados():
    # A projeção 3hef liga as hastes em X, mas não em Y.
    hastes = _hastes(30., -40.)[::-1]
    dx, dy = 15., -10.
    novo = _rodar(hastes, hef=100, ex=dx, ey=dy, vetor=True)
    d = novo["detalhes"]
    grupos = [p for p in d["pryout"] if p.get("caso") == "grupo"]
    assert sorted(len(p["hastes"]) for p in grupos) == [1, 2]
    assert d["pryout_critico"]["metodo"] == "modulos"
    assert novo["modos"]["pryout"] == pytest.approx(
        _rodar(hastes, hef=100, ex=dx, ey=dy)["modos"]["pryout"])
    for p in grupos:
        mz = sum((h["x_mm"] + dx)*h["Vy_kN"] - (h["y_mm"] + dy)*h["Vx_kN"]
                 for h in hastes if h["haste"] in p["hastes"])
        assert p["xR_mm"]*p["Vy_kN"] - p["yR_mm"]*p["Vx_kN"] == pytest.approx(mz)


@pytest.mark.parametrize("vx,vy,quatro", [(40.,0.,False), (0.,-15.,False), (30.,-40.,True)])
def test_vetores_paralelos_e_corte_nulo(vx, vy, quatro):
    h = _hastes(vx, vy, quatro)
    novo = _rodar(h, vetor=True)
    assert novo["modos"] == pytest.approx(_rodar(h)["modos"])
    p = next(p for p in novo["detalhes"]["pryout"] if p.get("caso") == "grupo")
    assert p["Vsd_kN"] == pytest.approx(hypot(vx, vy))
    assert p["cone"]["psi_ec"] == 1.
    assert _rodar(_hastes(0, 0), vetor=True)["detalhes"]["pryout_critico"] is None


def test_sem_cancelamento_de_contraforcas():
    h = _hastes(10., 0., True)
    h[0]["Vx_kN"] *= -1
    assert _rodar(h)["modos"]["pryout"] > 0.
    with pytest.raises(ValueError, match="sentidos opostos"):
        _rodar(h, vetor=True)


def test_rotacao_e_momento_em_500_distribuicoes():
    # Casos sintéticos de corte no concreto. Não executam o modelo da placa.
    rand = Random(241206)
    series = ((120, 185, 31.75), (120, 185, 38.1), (140, 210, 44.45))
    grupos = aumentos = 0
    for _ in range(500):
        x, y, db = rand.choice(series)
        bx, by = rand.randint(2*x+220, 2400), rand.randint(2*y+220, 2400)
        ex, ey = rand.randint(-40, 40), rand.randint(-40, 40)
        hef = rand.uniform(100, 635)
        vx, vy = (rand.uniform(-1000, 1000) if rand.random() > .1 else 0 for _ in range(2))
        quatro = rand.random() > .5
        hastes = [dict(haste=i, x_mm=a, y_mm=b,
                       Vx_kN=vx/4 if quatro else vx/2 if a*vx > 0 else 0.,
                       Vy_kN=vy/4 if quatro else vy/2 if b*vy > 0 else 0.)
                  for i, (a, b) in enumerate(product((-x,x), (-y,y)), 1)]
        rand.shuffle(hastes)
        opcoes = (hastes, bx, by, hef, 30, db, 1000, 910, ex, ey)
        novo = avaliar(*opcoes, vetor=True)
        antigo = avaliar(*opcoes)
        assert novo["U"] >= antigo["U"]
        assert novo["modos"]["pryout"] >= antigo["modos"]["pryout"]
        if novo["modos"]["pryout"] > antigo["modos"]["pryout"] + 1.e-10:
            aumentos += 1
        giro = [dict(haste=h["haste"], x_mm=-h["y_mm"], y_mm=h["x_mm"],
                     Vx_kN=-h["Vy_kN"], Vy_kN=h["Vx_kN"]) for h in hastes[::-1]]
        girado = avaliar(giro, by, bx, hef, 30, db, 1000, 910, -ey, ex, vetor=True)
        assert girado["modos"] == pytest.approx(novo["modos"], rel=1.e-10)
        for p in novo["detalhes"]["pryout"]:
            if p.get("caso") != "grupo":
                continue
            grupos += 1
            mz = sum((h["x_mm"]+ex)*h["Vy_kN"] - (h["y_mm"]+ey)*h["Vx_kN"]
                     for h in hastes if h["haste"] in p["hastes"])
            assert p["xR_mm"]*p["Vy_kN"] - p["yR_mm"]*p["Vx_kN"] == pytest.approx(mz, abs=1.e-8)
    assert (grupos, aumentos) == (515, 24)
