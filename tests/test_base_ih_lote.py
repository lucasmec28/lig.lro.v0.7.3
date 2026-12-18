"""Verificação em lote com os campos de equilíbrio arquivados no app."""
from copy import deepcopy
import json

import pytest

from w250 import dados, lote, sensibilidade as sa
from w250.modelo import ancoragem, campos, escopo31

FUSTE = dict(bx=700., by=800., h=900., fck=25., ex=0., ey=0., graute=50., fc_aci=25.)
SOLTA = dict(soldada=False, perna=None)
SOLDADA = dict(soldada=True, perna=6.)
ACOES = {"Compressão":[400.,0.,0.,0.,0.], "Tração":[-160.,0.,0.,0.,0.]}


def base(nome="C400_10_6"):
    return campos.entrada(dados.ler(nome))


def resolver(a):
    return dados.ler(dados.correspondente(a))


def test_maximos_independentes_e_coincidentes():
    a = base()
    a["caminho"] = "soldada"
    original = deepcopy(a)
    chamadas = []
    salvos = []

    def guardar(nome, args, r, pacote):
        assert "caminho" not in args
        assert len(pacote["solucoes"]) == 4
        assert r["resumo"]["N"] == pytest.approx(ACOES[nome][0])
        salvos.append(nome)

    b = lote.executar(a, FUSTE, SOLTA, ACOES, resolver, guardar=guardar,
                      progresso=lambda *x: chamadas.append(x))
    assert a == original
    assert b["completo"] and b["total"] == b["resolvidos"] == 2
    assert not b["falhas"] and not b["parcial"]
    assert chamadas == [(1, 2, "Compressão"), (2, 2, "Tração")]
    assert salvos == list(ACOES)
    assert "campos" not in json.dumps(b, allow_nan=False)
    env = {v["chave"]: v for v in b["envoltoria"]}
    assert env["VM"]["caso"] == "Tração"
    assert env["Uq"]["caso"] == env["Uloc"]["caso"] == "Compressão"
    assert env["Uanc"]["caso"] == "Tração"
    assert env["Udetalhe"]["empates"] == list(ACOES)
    assert env["Uloc"]["valor"] > 1 > env["Uq"]["valor"]
    assert env["Uloc"]["fator"] == .5
    assert env["Uanc"]["fator"] == 4
    assert not env["VM"]["informativo"] and env["Umedia"]["informativo"]
    for linha in env.values():
        k = linha["chave"]
        assert linha["valor"] == max(c["indices"][k] for c in b["casos"].values() if k in c["indices"])
    unitarios = [lote.executar(a, FUSTE, SOLTA, {n:x}, resolver) for n,x in ACOES.items()]
    assert lote.combinar(unitarios) == b
    with pytest.raises(ValueError, match="repetidos"):
        lote.combinar([b, *unitarios])


@pytest.mark.parametrize("modo,detalhe", [("solta", SOLTA), ("soldada", SOLDADA)])
def test_corte_pelas_fileiras_comparado_ao_painel_individual(modo, detalhe, monkeypatch):
    ref = dados.acervo29(modo)
    pacote = dados.acervo29(modo, "apoio")
    a = campos.entrada(ref)
    obj = sa.integrar(ref, pacote, FUSTE, detalhe)
    ind = escopo31.avaliar(obj, ancoragem.avaliar(obj, **FUSTE))
    monkeypatch.setattr(sa, "salvo", lambda *args: None)
    resolvidos = []

    def calcular(dados_mef, forcar=False):
        resolvidos.append((dados_mef, forcar))
        return pacote if forcar else ref

    casos = {"Biaxial": [*a["acoes"], -.15], "Forte": [0.,15.,0.,0.,0.]}
    b = lote.executar(a, FUSTE, detalhe, casos, calcular)
    assert resolvidos[0] == (a, False)
    assert resolvidos[1] == (sa.entrada_mef(ref, FUSTE), True)
    assert "caminho" not in resolvidos[2][0]
    assert b["resolvidos"] == 1 and "Forte" in b["falhas"]
    assert not b["completo"] and not b["envoltoria"] and b["parcial"]
    assert any("Mz" in texto for texto in b["avisos"])
    valores = b["casos"]["Biaxial"]
    assert valores["acoes"] == casos["Biaxial"]
    assert valores["excessos"] == ind["excessos"]
    for k,v in ind["maximos"].items():
        assert valores["indices"].get(k) == v
    por_apoio = [ancoragem.avaliar(c["modelo"], **FUSTE)["painel"] for c in obj["estudo_apoio"]["cenarios_armadura"]]
    for k in por_apoio[0]["modos"]:
        assert valores["indices"][k] == max(z["modos"][k] for z in por_apoio)
    assert valores["indices"]["Uanc"] == max(z["U"] for z in por_apoio)
    assert "Mz" in " ".join(valores["pendencias"])


def test_falhas_identificadas_sem_ocultar_os_casos_seguidores():
    erro = {"Nula": [0.]*5, "Vazia": [], "Inválida":[None]*5, "Infinita":[float("inf")]*6,
            "Torção pura":[0.]*5+[1.], "MEF":[1.,0.,0.,0.,0.]}
    chamadas = []

    def calcular(a):
        chamadas.append(a["acoes"][0])
        if chamadas[-1] == 1.:
            raise ValueError("Sem convergência.")
        return resolver(a)

    b = lote.executar(base(), FUSTE, SOLTA, {**erro, **ACOES}, calcular)
    assert chamadas == [1.,400.,-160.]
    assert b["total"] == 8 and b["resolvidos"] == 2
    assert list(b["falhas"]) == list(erro) and b["falhas"]["MEF"] == "Sem convergência."
    assert not b["completo"] and not b["envoltoria"]
    assert b["parcial"] == lote.executar(base(), FUSTE, SOLTA, ACOES, resolver)["envoltoria"]
    assert lote.combinar([b]) == b
    json.dumps(b, allow_nan=False)


def test_proibe_mesclar_geometrias_e_cache_trocado():
    casos = {"Uma": ACOES["Compressão"]}
    v = lote.executar(base(), FUSTE, SOLTA, casos, lambda _:dados.ler("C400_11_6"))
    assert not v["completo"] and not v["casos"] and "divergem" in v["falhas"]["Uma"]
    w = lote.executar(base(), dict(FUSTE, by=850.), SOLTA, {"Outra":ACOES["Tração"]}, resolver)
    with pytest.raises(ValueError, match="diferentes"):
        lote.combinar([v,w])
    with pytest.raises(ValueError):
        lote.combinar([])
    for malformado in ({}, {"":ACOES["Tração"]}):
        with pytest.raises(ValueError):
            lote.executar(base(), FUSTE, SOLTA, malformado, resolver)


def test_junta_mista_sem_inventar_filetes_nas_mesas():
    a = base("C1_Mista")
    r = lote.executar(a, FUSTE, SOLTA, {"C":a["acoes"]}, resolver)
    assert r["completo"]
    indices = r["casos"]["C"]["indices"]
    assert indices["Uq"] == indices["Uq_alma"] and "Uq_mesas" not in indices
    assert indices["UPT"] > 0 and indices["U_pico_pt"] > 0
