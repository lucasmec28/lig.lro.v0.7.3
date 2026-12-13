"""Navegação, persistência e rastreabilidade da base Tipo 1 no aplicativo empacotado."""

import json
from io import BytesIO
from pathlib import Path

import pytest
from docx import Document
from streamlit.testing.v1 import AppTest


@pytest.fixture(scope="module")
def package():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60
    ).run()
    assert not app.error and not app.exception
    app.button(key="nav_guide_card_base_w_uniaxial").click().run()
    assert not app.error and not app.exception
    from lro import base_uniaxial as engine
    from lro import base_uniaxial_mc as mc
    from lro import base_uniaxial_ui as ui

    return app, engine, mc, ui


def _inspect(doc, pdf, full):
    assert pdf.startswith(b"%PDF-") and b"%%EOF" in pdf[-100:]
    body = Document(BytesIO(doc))
    assert len(body.inline_shapes) == 1
    xml = body.element.body
    assert bool(xml.xpath(".//m:oMath")) == full
    return " ".join(xml.xpath(".//w:t/text()"))


def test_saved_case_and_invalidation(package):
    app, engine, mc, ui = package
    assert app.session_state[ui.STATE] == engine.DEFAULTS
    assert not any(c.key in ("u1_weld", "u1_lug_bh") for c in app.number_input)
    app.button(key="u1_generate").click().run()
    (code, full), doc, pdf = app.session_state["u1_report"]
    assert not full and ui.decode(code) == engine.DEFAULTS
    text = _inspect(doc, pdf, full)
    assert "Resumida" in text and "caso C3" in text and mc.SCOPE in text
    app.number_input(key="u1_axial").set_value(-120.0).run()
    assert "u1_report" not in app.session_state
    app.number_input(key="u1_moment").set_value(-15.0)
    app.selectbox(key="u1_nb").set_value(8)
    app.selectbox(key="u1_path").set_value(engine.PATHS[1]).run()
    assert app.number_input(key="u1_weld").value == engine.DEFAULTS["weld"]
    app.radio(key="u1_kind").set_value("Detalhada").run()
    app.button(key="u1_generate").click().run()
    assert not app.error and not app.exception
    (_, full), doc, pdf = app.session_state["u1_report"]
    text = _inspect(doc, pdf, full)
    assert full and "caso T2" in text and "Arruelas soldadas" in text
    app.selectbox(key="u1_path").set_value(engine.PATHS[2]).run()
    assert app.number_input(key="u1_lug_bv").value == engine.DEFAULTS["lug_bv"]
    assert "u1_report" not in app.session_state
    app.file_uploader(key="u1_upload").upload(
        "restaurar.json", code.encode(), "application/json"
    ).run()
    assert not app.exception and not app.error
    assert app.session_state[ui.STATE] == engine.DEFAULTS
    assert app.number_input(key="u1_import1_axial").value == engine.DEFAULTS["axial"]
    malformed = json.loads(code)
    malformed["inputs"].update(axial=-4.0, nb=5)
    app.file_uploader(key="u1_upload").upload(
        "erro.json", json.dumps(malformed).encode(), "application/json"
    ).run()
    assert app.error and not app.exception
    assert app.session_state[ui.STATE] == engine.DEFAULTS


def test_invalid_json(package):
    _, engine, _, ui = package
    ok = json.loads(ui.encode(engine.DEFAULTS))
    for obj in [
        None,
        {},
        dict(ok, family="outra"),
        dict(ok, version=True),
        dict(ok, inputs={}),
        dict(ok, inputs={**engine.DEFAULTS, "shear": True}),
    ]:
        with pytest.raises(ValueError):
            ui.decode(json.dumps(obj))


def test_croqui_and_reports(package):
    _, engine, mc, _ = package
    for opts in [
        {"profile": "W 250 x 44,8", "axial": 100.0, "moment": 0.0, "nb": 4},
        {
            "profile": "W 610 x 101,0",
            "axial": -160.0,
            "moment": -100.0,
            "nb": 8,
            "path": engine.PATHS[2],
        },
        {"moment": 15000.0},
    ]:
        result = engine.calculate({**engine.DEFAULTS, **opts})
        doc, pdf = mc.reports(result, False)
        text = _inspect(doc, pdf, True)
        assert result["status"] in text
        assert result["data"]["profile"] in text
        assert mc.SIGNS in text and mc.SCOPE in text
        assert all(issue in text for issue in result["issues"])
        assert all(c["nome"] in text for c in result["checks"])
        if opts["moment"] == 15000:
            assert "Fora do domínio" in text and "Atende no escopo" not in text


def test_display_resolves_boundary(package):
    _, _, mc, _ = package
    assert mc.ratio({"ratio": 1.00001, "ok": False}) == "> 1,000"
    assert mc.ratio({"ratio": None, "ok": False}) == "Sem capacidade"
