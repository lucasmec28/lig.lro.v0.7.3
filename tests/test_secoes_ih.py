"""Seções, seleção e troca de perfil sem usar resultados de outra geometria."""
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest
from streamlit.delta_generator import DeltaGenerator
from streamlit.testing.v1 import AppTest

from w250.modelo.geometria import REFERENCIA, geometria
from w250.secoes import MANUAL, PADRAO, do_catalogo

ROOT = Path(__file__).resolve().parents[1]


def test_catalogo_e_hastes_externas():
    with ZipFile(ROOT / "codigo_lro.zip") as pacote:
        linhas = json.loads(pacote.read("data/profiles.json"))
    assert Counter(p["family"] for p in linhas) == dict(W=99, HP=8, CS=144, VS=174, CVS=135)
    for linha in linhas:
        p = do_catalogo(SimpleNamespace(**linha))
        if linha["name"] == PADRAO:
            assert p == REFERENCIA
        assert bool(p["r"]) == (linha["family"] in ("W","HP"))
        for tipo in ("D32","D38","D44"):
            g = geometria(p, tipo)
            assert g.ax - g.xf >= 46 and g.ay - g.ye >= 52
            assert (g.B/2-g.ax, g.L/2-g.ay) == (g.borda, g.borda)
            assert g.H >= 5*g.d
            assert g.xi > g.xw + g.r and g.ya < g.yi - g.r


@pytest.mark.parametrize("alteracao", [dict(d=0), dict(tw=0), dict(tf=-1), dict(bf=10),
                                        dict(r=-1), dict(r=90), dict(tw=float("nan")), dict(d=True)])
def test_dimensoes_invalidas(alteracao):
    with pytest.raises(ValueError):
        geometria(dict(REFERENCIA, **alteracao))


def test_formulario_e_troca_de_secao(monkeypatch):
    arquivos = {}
    baixar = DeltaGenerator.download_button

    def capturar(self, label, data, file_name=None, *args, **kwargs):
        if label == "Salvar entradas do MEF":
            arquivos["entrada"] = json.loads(data)
        return baixar(self, label, data, file_name, *args, **kwargs)

    monkeypatch.setattr(DeltaGenerator, "download_button", capturar)
    tela = AppTest.from_file(str(ROOT / "app.py"), default_timeout=75).run()
    tela.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert not tela.exception and not tela.error
    campo = "w250_perfil"
    assert tela.selectbox(key=campo).value == PADRAO
    assert len(tela.selectbox(key=campo).options) == 561
    assert "perfil" not in arquivos["entrada"]
    tela.number_input(key="w250_LivreMx").set_value(15.)
    tela.selectbox(key=campo).select("W 310 x 52,0").run()
    assert not tela.exception and not tela.error
    assert any("Placa 360 × 530" in m.value and "260 × 430" in m.value for m in tela.markdown)
    assert any("fora da campanha" in a.value for a in tela.warning)
    assert arquivos["entrada"]["perfil"]["d"] == 317.
    assert arquivos["entrada"]["acoes"][1] == 15.
    tela.button(key="w250_copiar_secao").click().run()
    assert tela.selectbox(key=campo).value == MANUAL
    assert tela.number_input(key="w250_manual_tf").value == 13.2
    tela.number_input(key="w250_manual_d").set_value(400.)
    tela.number_input(key="w250_manual_bf").set_value(200.)
    tela.number_input(key="w250_manual_r").set_value(0.).run()
    assert not tela.exception and not tela.error
    assert arquivos["entrada"]["perfil"]["r"] == 0.
    assert any("Placa 400 × 610" in m.value for m in tela.markdown)
    tela.number_input(key="w250_manual_d").set_value(10.).run()
    assert not tela.exception
    assert not tela.get("download_button")
    assert all(b.label != "Resolver pelo MEF" for b in tela.button)
    tela.selectbox(key=campo).select(PADRAO).run()
    assert "perfil" not in arquivos["entrada"]
    assert tela.number_input(key="w250_LivreMx").value == 15.
    assert not tela.exception and not tela.error
