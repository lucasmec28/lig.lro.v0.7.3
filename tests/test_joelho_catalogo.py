"""Navegação e miniatura da ligação soldada entre a viga e o topo do pilar."""

from base64 import b64decode
from io import BytesIO
from pathlib import Path

from PIL import Image
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "app.py"
ROTA = "Topo de pilar W/HP · viga soldada"
CARTAO = "nav_guide_card_joelho_w"


def abrir():
    tela = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not tela.exception and not tela.error
    assert tela.session_state["connection_family"] == "Catálogo"
    return tela


def test_catalogo_filtros_e_imagem():
    tela = abrir()
    from lro.catalogue_image import image_clicked, image_source
    from lro.catalogue_ui import catalogue_assets, catalogue_card_key, search_catalogue

    assert catalogue_card_key("joelho_w") == "lro_pendente_joelho_w"
    assert catalogue_assets()["joelho_w"]["title"] == ROTA
    assert [x.id for x in search_catalogue("column_top", "fillet_nmv", "moment", "viga inclinada")] == [
        "joelho_w"
    ]
    assert not search_catalogue(group="bases", query="joelho_w")
    src = image_source("joelho_w")
    header, encoded = src.split(",", 1)
    assert header == "data:image/png;base64"
    with Image.open(BytesIO(b64decode(encoded, validate=True))) as img:
        assert img.format == "PNG" and img.width > 500
        img.verify()
    estado = {"nav_guide_image_joelho_w": {"family_id": "joelho_w", "sequence": 1}}
    assert image_clicked(estado, "joelho_w") and estado["connection_family"] == ROTA
    estado["connection_family"] = "Catálogo"
    assert not image_clicked(estado, "joelho_w") and estado["connection_family"] == "Catálogo"
    tela.text_input(key="nav_guide_query").set_value("topo pilar hp soldada").run()
    assert [b.key for b in tela.button if (b.key or "").startswith("nav_guide_card_")] == [CARTAO]
    assert not tela.number_input


def test_cartao_e_menu_abrem_o_mesmo_formulario():
    tela = abrir()
    menu = "connection_family"
    assert tela.selectbox(key=menu).options.count(ROTA) == 1
    tela.button(key=CARTAO).click().run()
    assert not tela.exception and tela.selectbox(key=menu).value == ROTA
    campos = {w.label for w in tela.number_input}
    inclinacao = next(w for w in tela.number_input if w.label == "Inclinação da viga (%)")
    inclinacao.set_value(-7.5).run()
    assert not tela.exception
    tela.selectbox(key=menu).select("Catálogo").run()
    assert not tela.exception and not tela.number_input
    tela.selectbox(key=menu).select(ROTA).run()
    assert not tela.exception and tela.selectbox(key=menu).value == ROTA
    assert {w.label for w in tela.number_input} == campos
    assert tela.number_input(key=inclinacao.key).value == -7.5
