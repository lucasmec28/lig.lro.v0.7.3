from pathlib import Path
from io import BytesIO
import json
from docx import Document
from streamlit.testing.v1 import AppTest
from lro.vv import BeamPair, presets, FAMILY

APP = Path(__file__).resolve().parents[2] / "app.py"


def start():
    a = AppTest.from_file(str(APP), default_timeout=60).run()
    a.button(key="nav_guide_card_beam_web_double_cover").click().run()
    assert not a.exception and not a.error
    return a


def test_vv_switch_and_export():
    a = start()

    def case():
        assert not a.exception
        return a.session_state["_vv_saved"]

    c = case()
    assert c["connection"]["V"] == 45000
    a.radio(key="vv_unit").set_value("kgf").run()
    assert case() == c
    a.radio(key="vv_unit").set_value("kN").run()
    a.number_input(key="vv_V").set_value(-12.53)
    a.number_input(key="vv_N").set_value(35.4).run()
    assert case()["connection"]["V"] == -12530
    for i, name in enumerate(presets()):
        a.selectbox(key="vv_example").select(name).run()
        a.button(key="vv_load").click().run()
        assert BeamPair.from_dict(case()) == presets()[name]
        a.checkbox(key="vv_detail").set_value(i != 0).run()
        a.button(key="vv_generate").click().run()
        assert not a.exception
        word = Document(BytesIO(a.session_state.vv_word[2]))
        assert word.inline_shapes and len(word.tables) >= 3
    a.file_uploader(key="vv_upload").upload(
        "teste.json", json.dumps(c).encode(), "application/json"
    ).run()
    a.button(key="vv_open").click().run()
    assert case() == c
    a.file_uploader(key="vv_upload").upload(
        "erro.json", b"{}", "application/json"
    ).run()
    a.button(key="vv_open").click().run()
    assert case() == c and "vv_error" in a.session_state
    a.number_input(key="vv_fin_length").set_value(75.0).run()
    before = case()
    a.button(key="vv_fit").click().run()
    assert case()["connection"]["fin_length"] == 95
    a.button(key="vv_undo_btn").click().run()
    assert case() == before


def test_vv_invalid_draft_and_navigation():
    a = start()
    a.number_input(key="vv_pitch").set_value(0.0).run()
    assert a.error and not a.exception
    assert not any(w.key == "vv_generate" for w in a.button)
    a.selectbox(key="connection_family").select("Alma de coluna · duas talas").run()
    assert not a.exception and a.number_input(key="dc_pitch").value == 70.0
    a.selectbox(key="connection_family").select(FAMILY).run()
    assert not a.exception and a.number_input(key="vv_pitch").value == 0.0
    a.number_input(key="vv_pitch").set_value(70.0).run()
    assert not a.exception and not a.error
