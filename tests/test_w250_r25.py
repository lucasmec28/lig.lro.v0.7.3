"""Regressão da transferência elástica, consistência dos mapas e edição de detalhes."""
from pathlib import Path
from math import hypot
import json

import pytest

from w250.dados import ler, novos, casos_integral, adicionais, correspondente, comparaveis
from w250.mapa_mef import entrada, obter
from w250.modelo.soldas import incorporar, validar_detalhe


def test_campanha_e_equilibrio():
    nomes = [*casos_integral(), *adicionais(), *novos()]
    assert len(nomes) == len(set(nomes)) == 94
    for n in nomes:
        v = incorporar(ler(n))
        s, r = v["soldas"], v["resumo"]
        assert s["automatico"] is False and "redistribuicao" not in v
        assert s["grupos_rever"] or max(s["Uloc"] or 0, s["Uq"] or 0) <= 1
        assert len(v["cordoes"]) == {"filetes": 8, "mista": 2, "total": 0}[s["modo"]]
        assert len(v["metal"]["faixas_chapa"]) == 8
        assert 0 <= r["errM"] < 20 and 0 <= r["errF"] < .1
        partes = (v.get("penetracao") or {}).get("partes", [])
        for j, (k, alvo) in enumerate(zip(("qx","qy","qz"),(r["Vx"], r["Vy"], -r["N"]))):
            filetes = sum(z[k]*z["Ltrib"] for z in v["estacoes"])
            pt = sum(z["F_kN"][j] for z in partes)
            assert filetes + pt == pytest.approx(alvo, abs=1.e-4)
        if n in novos():
            assert obter(v) is not None and correspondente(entrada(v)) == n
            assert r["id"] == n
            assert incorporar(v)["soldas"] == s
            assert json.dumps(v, allow_nan=False)


def test_criterios_separados():
    base = incorporar(ler("T1t32"))
    assert base["soldas"]["Uq"] < 1 < base["soldas"]["Uloc"]
    assert base["soldas"]["grupos_rever"] == ["mesas"]
    assert "11 ou 12 mm" in base["soldas"]["orientacao"]
    assert ler("T1_11_6")["soldas"]["Uloc"] == pytest.approx(.916358, abs=1.e-6)
    assert ler("C1_10_8")["soldas"]["grupos_rever"] == ["alma"]
    assert "0,999941" in " ".join(ler("T1_12_6_J")["soldas"]["avisos"])
    assert ler("B_12_6")["soldas"]["Uq"] < 1 < ler("B_12_6")["soldas"]["Uloc"]
    assert ler("B_Mista")["soldas"]["Uloc"] < 1 < ler("B_Mista")["soldas"]["UPT"]
    a, b = (ler(n)["penetracao"] for n in ("T1_PT", "T1_PT_I"))
    assert a["Umax"] == pytest.approx(b["Umax"], abs=.0001)
    assert b["U_pico_pt"] > 1.4*a["U_pico_pt"] > 1.
    assert ler("B50_Mista")["resumo"]["W_Usigma_local_ref"] > 1
    assert ler("B50_Mista")["soldas"]["UPT"] < 1
    for n in ("B_PT","B_Mista","T1_Mista"):
        pt = ler(n)["penetracao"]
        for parte in pt["partes"]:
            assert parte["Umax"] == pytest.approx(
                max(hypot(x["Un"], x["Uv"]) for x in parte["estacoes"]))
        assert pt["automatico"] is False


@pytest.mark.parametrize("modo,d,alma,i,e", [
    ("total",0,6,8,1.), ("mista",10,6,8,1.), ("total",0,0,8,.5),
    ("mista",0,8,10,1.), ("filetes",11,0,8,1.), ("filetes",10,-1,8,1.),
    ("filetes",9,6,8,1.), ("ignorado",0,0,8,1.)])
def test_detalhe_incoerente(modo,d,alma,i,e):
    with pytest.raises(ValueError):
        validar_detalhe(modo,d,alma,i,e)


def test_dados_incoerentes():
    for n, chave, valor in [("C1_10_7","alma",8), ("T1_Mista","solda","total"), ("B_PT","t",50)]:
        v = ler(n)
        v["resumo"][chave] = valor
        assert obter(v) is None
    v = ler("T1_11_6")
    v["estacoes"][0]["Umax"] = float("nan")
    with pytest.raises(ValueError):
        incorporar(v)
    v = ler("B_Mista")
    v["penetracao"]["partes"][0]["estacoes"][0]["sigma_MPa"] = 0.
    with pytest.raises(ValueError):
        incorporar(v)
    comp = set(comparaveis(ler("Bt44_5")["resumo"]))
    assert {"B_Mista", "B_PT", "B_12_6"} <= comp
    assert not comp.intersection({"B50_PT", "T1_Mista", "Bt32"})


def test_editar_e_recalcular():
    from streamlit.testing.v1 import AppTest
    a = AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"), default_timeout=90).run()
    a.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert all(r.key != "bb_metodo" for r in a.radio)
    a.radio(key="w250_origem").set_value("Campanha calculada").run()
    # Conferir os valores originais do acervo em apoio rígido.
    a.checkbox(key="w250_referencia").check().run()
    a.selectbox(key="w250_caso").select("T1_11_6").run()
    a.button(key="w250_editar").click().run()
    assert not a.exception
    assert a.radio(key="w250_presets").value == "Livre"
    assert a.number_input(key="w250_LivreN").value == -160
    assert a.number_input(key="w250_d").value == 11
    assert a.number_input(key="w250_alma").value == 6
    for modo, nome in (("filetes","T1_11_6"), ("mista","T1_Mista"), ("total","T1_PT")):
        a.radio(key="w250_solda").set_value(modo).run()
        assert not a.exception
        assert len(a.get("download_button")) == 1
        assert ("w250_d" in [x.key for x in a.number_input]) == (modo == "filetes")
        assert ("w250_alma" in [x.key for x in a.number_input]) == (modo != "total")
        assert ("w250_escala" in [x.key for x in a.selectbox]) == (modo != "total")
        next(x for x in a.button if x.label=="Resolver pelo MEF").click().run()
        assert not a.exception
        assert len(a.get("download_button")) == 5
        assert a.session_state["w250_calculado"][1]["resumo"]["id"] == nome
    a.radio(key="w250_solda").set_value("filetes").run()
    assert a.number_input(key="w250_d").value == 11
    a.number_input(key="w250_alma").set_value(7.).run()
    assert not a.exception and len(a.get("download_button")) == 1
    assert any("Recalcule" in x.value for x in a.info)
