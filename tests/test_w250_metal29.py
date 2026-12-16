"""Controles analíticos e regressão da leitura local do metal-base."""
from copy import deepcopy
import json
from math import hypot, sqrt

import pytest

from w250.dados import adicionais, casos, ler, novos, novos_apoio
from w250.modelo.metal29 import calcular
from w250.modelo.soldas import incorporar
from w250.sensibilidade import salvo


def _linha(resultado, parte, secao, controle):
    linha, = (p for p in resultado["linhas"] if
              (p["parte"], p["secao"], p["controle"]) == (parte, secao, controle))
    return linha


def test_bt32_dois_filetes_na_mesma_mesa_normal_e_corte():
    obj = incorporar(ler("Bt32"))
    copia = deepcopy(obj)
    v = calcular(obj)
    c = v["critico"]
    # Valores exportados em kN/mm. Usar uma única espessura de mesa
    # para a soma dos dois filetes, sem somar módulos das componentes.
    qx = -.440640452750 - .294475615736
    qy = .669917701830 - .554905029811
    qz = 2.128644188373 + 1.795361581367
    sigma = 1000*qz/13.
    tau = 1000*sqrt(qx*qx + qy*qy)/13.
    assert c == _linha(v, "Perfil", "ExtS", "Duas faces")
    assert c["coordenada_mm"] == 74. and c["eixo"] == "x"
    assert (c["sigma_MPa"], c["tau_MPa"]) == pytest.approx((sigma, tau))
    assert c["Un"] < 1 and c["Uv"] < 1
    assert v["U"] == pytest.approx(sqrt(sigma**2 + 3*tau**2)*1.1/345.)
    assert v["U"] > 1 and v["U"] == v["Uinterface"] == v["Uperfil"]
    assert obj == copia and not v["automatico"]
    assert json.loads(json.dumps(v, allow_nan=False)) == v


@pytest.mark.parametrize("nome,normal,tangente", [("ExtS", 4., 3.), ("AlmaD", 3., 4.)])
def test_planos_por_espessura_de_chapa_e_perfil(nome, normal, tangente):
    # Campo artificial uniforme que isola a transformação de eixos.
    obj = incorporar(ler("C1t32"))
    for p in obj["estacoes"]:
        p.update(qx=3., qy=4., qz=-1.)
    v = calcular(obj)
    c = _linha(v, "Chapa", nome, "Filete")
    assert c["sigma_MPa"] == pytest.approx(normal*1000/32)
    assert c["tau_MPa"] == pytest.approx(hypot(tangente, 1)*1000/32)
    assert c["fn_MPa"] == pytest.approx(250/1.1)
    assert c["fv_MPa"] == pytest.approx(.6*250/1.1)
    w = _linha(v, "Perfil", nome, "Filete")
    esp = 7.6 if nome == "AlmaD" else 13.
    assert w["sigma_MPa"] == pytest.approx(1000/esp)
    assert w["tau_MPa"] == pytest.approx(5000/esp)
    assert w["fn_MPa"] == pytest.approx(345/1.1)
    assert w["fv_MPa"] == pytest.approx(.6*345/1.1)


def test_acoes_opostas_nao_apagam_controle_por_face():
    obj = incorporar(ler("T1_12_6_J"))
    for p in obj["estacoes"]:
        p.update(qx=0., qz=0., qy={"AlmaD": 1., "AlmaE": -1.}.get(p["cordao"], 0.))
    v = calcular(obj)
    assert _linha(v, "Perfil", "Alma", "Duas faces")["U"] == 0.
    assert _linha(v, "Perfil", "AlmaD", "Filete")["Uv"] == pytest.approx(1000*1.1/(7.6*.6*345))


@pytest.mark.parametrize("nome,quantidade", [("B_Mista", 20), ("T1_PT", 17), ("T1_19_6", 30)])
def test_cobertura_por_modo_e_cisalhamento_da_faixa(nome, quantidade):
    obj = incorporar(ler(nome))
    v = calcular(obj)
    assert len(v["linhas"]) == quantidade
    for s in obj["metal"]["locais_W"]:
        linha = _linha(v, "Perfil", s["secao"], "Faixa")
        assert linha["U"] == pytest.approx(hypot(s["U_sigma_local_ref"],
                                                  .6*sqrt(3)*s["U_tau_local_ref"]))
        assert linha["s_normal_mm"] == s["s_critico_mm"]
        assert linha["s_corte_mm"] == s["s_tau_critico_mm"]
    if obj.get("penetracao"):
        for trecho in obj["penetracao"]["partes"]:
            esperado = max(sqrt(p["sigma_MPa"]**2 + 3*p["tau_MPa"]**2)*1.1/250
                           for p in trecho["estacoes"])
            assert _linha(v, "Chapa", trecho["nome"], "PT")["U"] == pytest.approx(esperado)
    else:
        assert not any(a["controle"] == "PT" for a in v["linhas"])


@pytest.mark.parametrize("acao", ["Mx", "My", "Vx", "Vy"])
def test_inversao(acao):
    valor = "15" if acao.startswith("M") else "20"
    pos, neg = [calcular(incorporar(ler(acao + s + valor))) for s in ("", "_")]
    for k in ("U", "Uperfil", "Uchapa", "Ufaixas", "Uinterface"):
        assert pos[k] == pytest.approx(neg[k], abs=1.e-7)


def test_sensibilidade_nao_mistura_maximos_dos_apoios():
    dados = salvo(ler("C400_11_6"), {"fck": 25., "h": 900.})
    valores = [calcular(incorporar(s))["U"] for s in dados["solucoes"]]
    assert sorted(valores) == pytest.approx([.427528, .487424, .564408, .653551], abs=1.e-6)


def test_campanha_integral_preserva_controles_anteriores():
    totais, novos_excessos = [0, 0], set()
    for nome in [*casos(), *adicionais(), *novos(), *novos_apoio()]:
        rigido = ler(nome)
        if rigido["resumo"]["ct"]:
            continue  # Ensaio histórico com caminho direto de compressão.
        pacote = salvo(rigido, {"fck": 25., "h": 900.})
        for i, s in enumerate([rigido] + (pacote["solucoes"] if pacote else [])):
            obj = incorporar(s)
            r, sol = obj["resumo"], obj["soldas"]
            atual = calcular(obj)["U"]
            anterior = max(r[k] for k in ("W_Usigma_local_ref", "W_Utau_local_ref",
                                          "faixa_Usigma_local_ref", "faixa_Utau_local_ref"))
            totais[int(i > 0)] += 1
            assert atual >= anterior - 1.e-10
            if anterior <= 1 < atual:
                assert i == 0
                assert max(sol[k] or 0. for k in ("Uq", "Uloc", "UPT")) > 1
                novos_excessos.add(nome)
    assert totais == [98, 40]
    assert novos_excessos == {"Bt32", "BD32", "BH300", "BH500", "BI", "BJ", "Bhard", "Bx"}


@pytest.mark.parametrize("problema", ["material", "estacao", "area", "nao_finito", "contato"])
def test_dados_incompativeis_nao_emitem_indice(problema):
    obj = incorporar(ler("T1t32"))
    if problema == "material":
        obj["metal"]["chapa"]["fu"] += 1
    elif problema == "estacao":
        obj["estacoes"][0]["x"] += .1
    elif problema == "area":
        obj["metal"]["locais_W"].pop()
    elif problema == "nao_finito":
        obj["metal"]["faixas_chapa"][0]["U_tau_local_ref"] = float("nan")
    else:
        obj["resumo"]["ct"] = 1
    with pytest.raises(ValueError, match="metal-base"):
        calcular(obj)
