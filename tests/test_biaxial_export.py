"""Da seleção da base biaxial aos arquivos exportados no aplicativo empacotado."""

import json
from io import BytesIO
from pathlib import Path
from xml.etree.ElementTree import fromstring

import pytest
from docx import Document
from streamlit.testing.v1 import AppTest


@pytest.fixture(scope="module")
def package():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60
    ).run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert not app.error and not app.exception
    from lro import base_biaxial_mc as mc

    return app, mc


def check_files(mc, case, short):
    doc, pdf = mc.reports(case, short)
    assert pdf.startswith(b"%PDF-") and b"%%EOF" in pdf[-100:]
    body = Document(BytesIO(doc))
    assert len(body.inline_shapes) == 1
    xml = body.element.body
    assert bool(xml.xpath(".//m:oMath")) == (not short)
    text = " ".join(xml.xpath(".//w:t/text()"))
    assert case["status"] in text
    assert case["critical"][0] in text
    assert mc.ratio(case["critical"][-1]) in text
    assert case["profile"].name in text
    assert "N positivo comprime" in text
    assert mc.SCOPE in text and "APROVADA" not in text
    return text


def test_two_reports_and_vector_detail(package):
    _, mc = package
    case = mc.evaluate({"check_plastic": True, "mpx": 100, "mpy": 100})
    assert not case["result"]["scope_notes"]
    assert fromstring(mc.image(case, "svg")).tag.endswith("svg")
    short = check_files(mc, case, True)
    assert "Resumida" in short and "4-69" in short
    assert "Contato e equilíbrio" not in short
    full = check_files(mc, case, False)
    for word in (
        "Detalhada",
        "Contato e equilíbrio",
        "Faixas de pressão",
        "Soldas entre pilar e placa",
    ):
        assert word in full


def test_oblique_traction_and_shear(package):
    _, mc = package
    case = mc.evaluate({"n": -80, "vx": 30, "vy": -40, "path": mc.PATHS[2]})
    text = check_files(mc, case, False)
    assert "Caso 2" in text and "pryout oblíquo" in text
    assert "Contato nas paredes dos furos" in text
    assert [len(a["bearing"]) for a in case["patterns"]] == [4, 3]
    assert len(case["warnings"]) == len(set(case["warnings"]))
    assert mc.OBLIQUE in text
    assert "compatibilidade elástica" in text
    assert "Interação das resistências uniaxiais" not in text


def test_independent_checks_and_weld_length(package):
    _, mc = package
    for length, effective in [(22, 5.5), (24, 6), (30, 6)]:
        loss = (mc.PROFILES[mc.DATA["w"]].bf - length) / 2
        case = mc.evaluate({"loss_f": loss, "h_bloco": 300})
        assert case["limits"][0]["effective"] == pytest.approx(effective)
        assert case["limits"][0]["leg"] == 6
        assert case["patterns"][0]["concrete"] is None
        assert any("Ancoragem no concreto pendente" in w for w in case["warnings"])
        assert case["weld"]["segments"][0]["throat_mm"] == pytest.approx(
            effective / 2**0.5
        )
    disabled = mc.evaluate({"weld": False})
    assert not disabled["weld"] and disabled["patterns"][0]["concrete"]
    assert any("Solda pilar" in w for w in disabled["warnings"])
    assert mc.evaluate({"leg_w": 7})["issues"]
    assert mc.ratio(1.0000001) == "> 1,000"
    shear = mc.evaluate({"n": 0, "mx": 0, "my": 0, "vx": 20, "path": mc.PATHS[2]})
    assert "Cortante isolado" in shear["result"]["method"]
    assert shear["patterns"][0]["bearing"]


def test_tension_no_contact_and_geometric_limits(package):
    _, mc = package
    case = mc.evaluate({"n": -30, "mx": 0, "my": 0, "ex": 90})
    assert case["result"]["qmax"] == 0
    assert case["result"]["strip"] is not None
    assert "DG1 §4.3.2" in check_files(mc, case, False)
    assert mc.evaluate({"ex": 20})["issues"]
    with pytest.raises(ValueError):
        mc.evaluate({"ey": 180})
    with pytest.raises(ValueError):
        mc.evaluate({"n": float("nan")})


def test_ui_save_load_edit_and_invalidate_export(package):
    app, mc = package
    app.button(key="biaxial_generate").click().run()
    assert not app.error and not app.exception
    (encoded, full), doc, pdf = app.session_state["biaxial_report"]
    assert not full and doc.startswith(b"PK") and pdf.startswith(b"%PDF-")
    data = json.loads(encoded)
    assert set(data["inputs"]) == set(mc.DATA)
    app.number_input(key="bb_n").set_value(-80.0).run()
    assert "biaxial_report" not in app.session_state
    app.file_uploader(key="biaxial_upload").upload(
        "base.json", encoded.encode(), "application/json"
    ).run()
    app.button(key="biaxial_load").click().run()
    assert not app.error and not app.exception
    assert app.number_input(key="bb_n").value == data["inputs"]["n"]
    assert not any("default value" in e.value for e in app.warning)
    data["inputs"]["mx"] = -120
    data["inputs"]["ey"] = 180
    app.file_uploader(key="biaxial_upload").upload(
        "invalido.json", json.dumps(data).encode(), "application/json"
    ).run()
    app.button(key="biaxial_load").click().run()
    assert not app.exception and any("Projeto mantido" in e.value for e in app.error)
    assert app.number_input(key="bb_mx").value != -120
