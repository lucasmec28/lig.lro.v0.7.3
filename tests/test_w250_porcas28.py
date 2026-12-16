"""R28. Geometria da porca de ancoragem, ponta e cobrimento inferior no fuste."""
from pathlib import Path

import pytest

from w250.modelo.ancoragem import avaliar
from w250.modelo.tracao import conferir_altura


def ancoragem(h):
    # A12 da auditoria. Solicitações sintéticas para isolar a ancoragem local.
    hastes = [dict(haste=i, x_mm=x, y_mm=y, T_kN=12., Vx_kN=-3., Vy_kN=0.,
                   raiz_mm2=834.83704)
              for i, (x, y) in enumerate(((120, 185), (-120, 185), (-120, -185),
                                          (120, -185)), 1)]
    resumo = dict(tipo="D38", diametro=38.1, furo=50., area_apoio=2012.8992,
                  area_efetiva=906.4498, hef=550., Tmax=12., Vmax=3., C=0.,
                  graute=60., Vx=-12., Vy=0., Uel=0.)
    obj = dict(resumo=resumo, hastes=hastes, apoio=dict(area_ativa_mm2=0., C_kN=0.))
    return avaliar(obj, bx=805, by=905, h=h, ex=90, ey=0, fck=28, graute=56)


@pytest.mark.parametrize("db,espessura", [(31.75, 31.7754), (38.1, 38.227), (44.45, 44.6786)])
def test_limite_por_bitola(db, espessura):
    hmin = 550 + espessura + 10
    for h in (540, 550, hmin - 10, hmin - .0001):
        with pytest.raises(ValueError, match="porca e a ponta"):
            conferir_altura(h, 550, db)
    _, esp, cob = conferir_altura(hmin, 550, db)
    assert esp == pytest.approx(espessura)
    assert cob == pytest.approx(0.)


def test_recusar_porca_fora_do_fuste():
    with pytest.raises(ValueError) as exc:
        ancoragem(560)
    assert all(t in str(exc.value) for t in ("38,227 mm", "598,227 mm", "10 mm",
                                             "sem cobrimento inferior"))


@pytest.mark.parametrize("h,cob,aviso", [(598.227, 0., True), (600., 1.773, True),
                                        (648.226, 49.999, True), (648.227, 50., False)])
def test_aviso_separado_do_limite_fisico(h, cob, aviso):
    a = ancoragem(h)
    assert a["tracao"]["detalhes"]["cobrimento_inferior_mm"] == pytest.approx(cob)
    assert a["painel"]["U"] == pytest.approx(.2937710459348239)
    assert any("cobrimento de referência" in s for s in a["painel"]["pendencias"]) == aviso


def test_fluxo_campanha_e_previa_sem_resolver():
    from streamlit.testing.v1 import AppTest
    tela = AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),
                            default_timeout=120).run()
    tela.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert all(r.key != "bb_metodo" for r in tela.radio)
    tela.radio(key="w250_origem").set_value("Campanha calculada").run()
    tela.number_input(key="w250_Baseh").set_value(410.).run()
    assert not tela.exception
    assert any("porca e a ponta" in m.value for m in tela.error)
    assert not tela.metric
    tela.radio(key="w250_origem").set_value("Nova combinação").run()
    tela.radio(key="w250_presets").set_value("B").run()
    assert not tela.exception
    assert any("porca e a ponta" in m.value for m in tela.warning)
    calcular = lambda: next(b for b in tela.button if b.label == "Resolver pelo MEF")
    assert calcular().disabled
    tela.number_input(key="w250_Baseh").set_value(450.).run()
    assert not tela.exception and not calcular().disabled
