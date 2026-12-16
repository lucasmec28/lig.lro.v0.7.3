"""Controles locais alternativos com as trações originais do MEF."""
from copy import deepcopy
import json
from math import hypot, pi, sqrt

import pytest

from w250.dados import acervo29, ler
from w250.modelo.detalhe29 import aplicar
from w250.modelo.fileira30 import construir
from w250.modelo.soldas import incorporar
from w250.sensibilidade import salvo


FUSTE = dict(bx=750., by=900., ex=0., ey=0., h=900., fck=25.)
PHI_VSA = .60 * .80 * .60 * 1.294 * 25.4**2 * .517


def _isolado(soldada, vx, vy, perna=6.):
    """Isola a distribuição. Substituição de esforços sem resolver o MEF."""
    o = deepcopy(incorporar(acervo29("soldada" if soldada else "solta")))
    o["resumo"].update(Vx=vx, Vy=vy, Tmax=0.)
    for h in o["hastes"]:
        h["T_kN"] = 0.
        h["Vx_kN"] = vx / 4 if soldada else (vx / 2 if vx * h["x_mm"] > 0 else 0.)
        h["Vy_kN"] = vy / 4 if soldada else (vy / 2 if vy * h["y_mm"] > 0 else 0.)
    return aplicar(o, soldada=soldada, perna=perna)


@pytest.mark.parametrize("tipo,valor,critica", [
    ("solta", 1.8326070027114616, 1),
    ("soldada", 1.0618457748237176, 3),
])
def test_reproduzir_contraprova_com_quatro_apoios(tipo, valor, critica):
    # Conferência independente de Bt44_5 em quatro apoios, com T inalterada.
    pacote = salvo(acervo29(tipo), FUSTE)
    todos = []
    for sol in pacote["solucoes"]:
        obj = aplicar(incorporar(sol), soldada=tipo == "soldada")
        antes = json.dumps(obj)
        casos = construir(obj, FUSTE, PHI_VSA)
        assert json.dumps(obj) == antes
        assert json.dumps(casos, allow_nan=False)
        if tipo == "soldada":
            frente, c = casos
            assert frente["cenario"] == "frente_X"
            assert (frente["s_mm"], frente["ca1_mm"]) == (240., 255.)
            assert [h["Vx_kN"] for h in frente["hastes"]] == pytest.approx([6., 0., 6., 0.])
            assert [h["Vy_kN"] for h in frente["hastes"]] == pytest.approx([-4.] * 4)
            assert c["cenario"] == "fundo_Y"
            assert (c["s_mm"], c["ca1_mm"]) == (370., 265.)
            assert [h["Vx_kN"] for h in c["hastes"]] == pytest.approx([3.] * 4)
            assert [h["Vy_kN"] for h in c["hastes"]] == pytest.approx([0., 0., -8., -8.])
            assert c["UV_aco_ACI"] == pytest.approx(hypot(3., 8.) / PHI_VSA)
        else:
            assert len(casos) == 4
            assert all(c["cenario"].startswith("paralela_") for c in casos)
            assert all(c["s_mm"] is None and c["ca1_mm"] is None for c in casos)
        for c in casos:
            assert [h["T_kN"] for h in c["hastes"]] == [h["T_kN"] for h in obj["hastes"]]
            assert c["Utransf"] == max(h["Utransf"] for h in c["hastes"])
            assert c["Uarruela"] == max(a["U"] for a in c["arruelas"])
            for h in c["hastes"]:
                a = h["raiz_mm2"]
                v = h["V_kN"]
                e = 129.8 if tipo == "soldada" else 101.3
                u = hypot(h["T_kN"] + 8 * v * e / sqrt(4 * a / pi), 4 * v / sqrt(3))
                assert h["Uel"] == pytest.approx(u * 1100 / (379 * a))
                assert h["UV_aco_ACI"] == pytest.approx(v / PHI_VSA)
        todos.extend(casos)
    pior = max(todos, key=lambda c: c["Uel"])
    assert pior["Uel"] == pytest.approx(valor, abs=1.e-9)
    assert max(pior["hastes"], key=lambda h: h["Uel"])["haste"] == critica


@pytest.mark.parametrize("vx,vy", [(12, -16), (12, 16), (-12, 16), (-12, -16)])
def test_borda_real_excentricidade_e_igualdade(vx, vy):
    obj = _isolado(True, vx, vy)
    # Eixos X e Y, com ex e ey orientados para as respectivas faces de saída.
    p = dict(FUSTE, bx=750., by=1150., ex=15 if vx > 0 else -15, ey=20 if vy > 0 else -20)
    casos = construir(obj, p, PHI_VSA)
    assert [c["cenario"] for c in casos] == ["fundo_X", "fundo_Y"]
    for c, eixo in zip(casos, ("x", "y")):
        assert c["s_mm"] == c["ca1_mm"]
        for h in c["hastes"]:
            for letra, v in (("x", vx), ("y", vy)):
                esperado = v / 4 if letra != eixo else (v / 2 if v * h[letra + "_mm"] < 0 else 0.)
                assert h["V" + letra + "_kN"] == esperado
    for maior in (dict(p, bx=750.01, by=1150.01), dict(p, ex=-p["ex"], ey=-p["ey"]),
                  dict(FUSTE, bx=1100., by=1200.)):
        frente = construir(obj, maior, PHI_VSA)
        assert [c["cenario"] for c in frente] == ["frente_X", "frente_Y"]
        for c, eixo in zip(frente, ("x", "y")):
            assert c["s_mm"] < c["ca1_mm"]
            for h in c["hastes"]:
                for letra, v in (("x", vx), ("y", vy)):
                    esperado = v / 4 if letra != eixo else (v / 2 if v * h[letra + "_mm"] > 0 else 0.)
                    assert h["V" + letra + "_kN"] == esperado


@pytest.mark.parametrize("vx,vy,n", [
    (12, -16, 4), (-12, 16, 4), (12, 16, 4), (-12, -16, 4),
    (0, -20, 3), (20, 0, 3), (0, 20, 3), (-20, 0, 3), (12, -18.5, 3),
])
def test_familia_paralela_sem_repetir_nominal(vx, vy, n):
    obj = _isolado(False, vx, vy)
    casos = construir(obj, FUSTE, PHI_VSA)
    assert len(casos) == n
    for c in casos:
        hs = c["hastes"]
        assert sum(h["Vx_kN"] for h in hs) == pytest.approx(vx)
        assert sum(h["Vy_kN"] for h in hs) == pytest.approx(vy)
        assert abs(sum(h["x_mm"] * h["Vy_kN"] - h["y_mm"] * h["Vx_kN"] for h in hs)) < 1.e-8
        assert [h["V_kN"] for h in hs] != [h["V_kN"] for h in obj["hastes"]]
        assert all(h["Vx_kN"] * vy == pytest.approx(h["Vy_kN"] * vx) for h in hs)
        assert all(h["Vx_kN"] * vx + h["Vy_kN"] * vy >= 0 for h in hs)
        assert all(a["V_N"] == a["Usolda"] == 0. for a in c["arruelas"])
    if (vx, vy) == (12, -16):
        p = max(casos, key=lambda c: c["Uel"])
        assert p["Uel"] == pytest.approx(1.61848628260)
        assert max(h["V_kN"] for h in p["hastes"]) == pytest.approx(20 * 207 / 222)
    if vy == -18.5:  # Linha de ação passando por H1 e H4.
        assert {c["cenario"] for c in casos} == {"paralela_H1", "paralela_H4", "paralela_H2H3"}


def test_corte_soldada_recalculo_local_por_haste():
    obj = _isolado(True, 0., -200., perna=8.)
    [c] = construir(obj, FUSTE, PHI_VSA)
    assert c["cenario"] == "fundo_Y"
    for h, a in zip(c["hastes"], c["arruelas"]):
        v = 100. if h["y_mm"] > 0 else 0.
        assert h["haste"] == a["haste"]
        assert a["V_N"] == 1000 * v
        assert a["perna_mm"] == 8.
        assert h["Ufuro"] == pytest.approx(v / 88.5)
        assert a["Urasgamento"] == pytest.approx(v / 88.5)
        assert a["Ucontato"] == pytest.approx(1000 * v / a["Vcontato_N"])
        assert a["Usolda"] == pytest.approx(max(a["qcap_N_mm"], a["qacao_N_mm"]) / a["qrd_N_mm"])
        if v:
            assert a["qacao_N_mm"] > a["qcap_N_mm"]
            assert a["Usolda"] > obj["r29"]["arruelas"][0]["Usolda"]
    assert c["Utransf"] > 1


def test_corte_puro_y_interrompe_aceitacao_da_haste():
    # T = 0 isola a flexão. As pequenas trações do MEF não entram neste teste.
    obj = _isolado(True, 0., -20.)
    [caso] = construir(obj, FUSTE, PHI_VSA)
    assert caso["cenario"] == "fundo_Y"
    assert obj["resumo"]["Uel"] == pytest.approx(.555097410399)
    assert caso["Uel"] == pytest.approx(1.110194820798)
    assert caso["UV_aco_ACI"] == pytest.approx(10. / PHI_VSA)


def test_acervo_historico_sem_corte_e_inconsistencias():
    for obj in (aplicar(incorporar(ler("Bt44_5"))), _isolado(True, 0., 0.), _isolado(False, 0., 0.)):
        assert construir(obj, FUSTE, PHI_VSA) == []
    obj = _isolado(True, 0., -20.)
    with pytest.raises(ValueError):
        construir(obj, FUSTE, 0.)
    with pytest.raises(ValueError):
        construir(obj, dict(FUSTE, ey=-265.), PHI_VSA)
    obj["hastes"][0]["Vy_kN"] += 1
    with pytest.raises(ValueError):
        construir(obj, FUSTE, PHI_VSA)
