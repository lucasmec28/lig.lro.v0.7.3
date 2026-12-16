"""Diagnóstico dos grupos de tração. O valor final é sempre o da R30."""
from copy import deepcopy
import json

import pytest

from w250.dados import acervo29, ler
from w250.modelo.ancoragem import avaliar
from w250.modelo.detalhe29 import aplicar
from w250.modelo.grupos31 import envolver, verificar
from w250.modelo.soldas import incorporar
from w250.sensibilidade import salvo


def campo(tracoes, hef=400.):
    # Campo sintético exclusivamente para o pós-processamento da ancoragem.
    obj = ler("Mx15")
    for h, t in zip(obj["hastes"], tracoes):
        h["T_kN"] = t
    obj["resumo"].update(Tmax=max(tracoes), hef=hef)
    return obj


def test_fatores_de_excentricidade_profis():
    # Hilti PROFIS Design Guide ACI 318-19 (2022), pp. 69–70.
    # https://viewer.joomag.com/profis-design-guide-ac-318-19-july-2022/0546853001659024142/p69
    # Impõem-se as excentricidades publicadas em três hastes do nosso campo.
    # A quarta não tracionada não integra o centro de referência.
    t2 = 1/3 - 2.75*25.4/240
    t3 = 1/3 - 1.67*25.4/370
    obj = campo([1.-t2-t3, t2, t3, 0.], hef=7.*25.4)
    anc = avaliar(obj, 2000., 2200.)
    g = anc["painel"]["grupo"]
    assert verificar(obj, anc)["grupos"] == [[1, 2, 3]]
    assert [g["eNx_mm"]/25.4, g["eNy_mm"]/25.4] == pytest.approx([2.75, 1.67])
    assert round(g["psi_ec_x"], 2) == .79
    assert round(g["psi_ec_y"], 2) == .86
    assert g["psi_ec"] == pytest.approx(10.5**2 / (13.25*12.17))


def serie(nome="Bt44_5", modo="solta", bx=800, by=950):
    base = acervo29(modo) if nome == "Bt44_5" else ler(nome)
    fuste = dict(bx=bx, by=by, h=900, fck=25)
    pacote = salvo(base, fuste)
    linhas = []
    for bruto in pacote["solucoes"]:
        obj = aplicar(incorporar(bruto), soldada=modo == "soldada")
        anc = avaliar(obj, **fuste)
        antes = deepcopy(anc)
        linha = verificar(obj, anc)
        assert anc == antes and not linha["automatico"]
        assert linha["U_final"] == anc["painel"]["U"]
        assert linha["U_transicao"] == anc["painel"]["U_sem_subconjuntos_cone"]
        linhas.append(dict(fator=linha["k_N_mm3"]/pacote["plano"]["k0"], **linha))
    return envolver(reversed(linhas))


def test_troca_da_quarta_haste_e_cruzamento_por_subconjunto():
    s = serie()
    meio, nominal, dobro, quadruplo = s["linhas"]
    assert [meio["ativas"], nominal["ativas"], dobro["ativas"]] == [[1, 2, 3]]*3
    assert meio["positivas"] == [1, 2, 3] and nominal["positivas"] == [1, 2, 3, 4]
    assert nominal["incertas"] == [4] and quadruplo["incertas"] == []
    assert quadruplo["grupos"] == [[1, 2, 3, 4]]
    assert quadruplo["tracoes_N"][-1]["T_N"] == pytest.approx(87.321538)
    assert meio["critico"] == [1, 3, 4] and meio["incluidas_final"] == [4]
    assert meio["U_grupo"] == meio["U_positivo"] == pytest.approx(.847430985)
    assert meio["U_transicao"] == pytest.approx(.963834940)
    assert nominal["U_final"] == pytest.approx(.995676660)
    assert s["U_grupo"] == quadruplo["U_grupo"] == pytest.approx(.957351643)
    assert s["U_positivo"] == nominal["U_positivo"] == pytest.approx(.960867169)
    assert s["U_final"] == meio["U_final"] == pytest.approx(1.001665375)
    assert s["muda_ativas"] and s["muda_grupos"] and s["muda_significativas"]
    assert s["muda_rigidez"] and s["fator_critico"] == .5 and s["muda_mascara"]
    assert s["muda_subconjunto"] and not s["muda_transicao"]
    assert not json.loads(json.dumps(s, allow_nan=False))["automatico"]


def test_cruzamento_por_transicao_e_limites_por_apoio():
    s = serie(modo="soldada", bx=750, by=900)
    assert s["muda_transicao"] and not s["muda_subconjunto"]
    assert s["muda_positivas"] and not s["muda_ativas"] and not s["muda_rigidez"]
    assert [s["U_grupo"], s["U_transicao"], s["U_final"]] == pytest.approx(
        [.888562, 1.025872, 1.095997], abs=1.e-6)
    # A série solta já excede 1 no grupo de 4k₀, antes da triagem adicional.
    solta = serie(bx=750, by=900)
    assert solta["U_grupo"] > 1 and not solta["muda_transicao"]
    assert any(l["muda_transicao"] for l in solta["linhas"])


def test_momento_em_um_eixo_inclusao_intermediaria():
    s = serie(nome="Mx15")
    assert s["U_grupo"] == pytest.approx(.334311, abs=1.e-6)
    assert s["U_transicao"] == s["U_final"] == pytest.approx(.372776, abs=1.e-6)
    assert not s["muda_grupos"] and not s["muda_rigidez"]
    for l in s["linhas"]:
        assert l["grupos"] == [[1, 2]] and l["incertas"] == [3, 4]
        assert l["incluidas_transicao"] in ([3], [4])


@pytest.mark.parametrize("tracoes,grupos,significativas", [
    ([0.]*4, [], []),
    ([0., 0., 1.e-8, 0.], [[3]], []),
    ([15., 3., 10., 20.], [[1, 2], [3, 4]], [1, 2, 3, 4]),
])
def test_rigido_sem_tracao_residuo_e_grupos_separados(tracoes, grupos, significativas):
    obj = campo(tracoes, hef=100.)
    anc = avaliar(obj)
    d = verificar(obj, anc)
    assert d["significativas"] == significativas and d["grupos"] == grupos
    assert d["critico"] in grupos if grupos else d["critico"] == []
    s = envolver([dict(fator=None, **d)])
    assert not s["muda_rigidez"] and not s["muda_ativas"] and not s["automatico"]
    obj["hastes"].reverse()
    assert verificar(obj, avaliar(obj)) == d


def test_impedir_mistura_de_casos_ou_apoios():
    obj = campo([3., 15., 2., 7.])
    anc = avaliar(obj)
    obj["hastes"][0]["T_kN"], obj["hastes"][1]["T_kN"] = 15., 3.
    with pytest.raises(ValueError, match="Trações"):
        verificar(obj, anc)
    linhas = serie()["linhas"]
    for errada in [linhas[:3], linhas[:3] + [linhas[0]], linhas[:3] + [serie(modo="soldada")["linhas"][-1]],
                   linhas[:3] + [dict(linhas[-1], fuste={})], linhas[:3] + [dict(linhas[-1], k_N_mm3=1.)]]:
        with pytest.raises(ValueError, match="apoios"):
            envolver(errada)
