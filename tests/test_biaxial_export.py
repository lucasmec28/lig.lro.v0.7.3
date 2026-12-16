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
    (origem, encoded, full), doc, pdf = app.session_state["biaxial_report"]
    assert origem == "medidas"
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


def test_bearing_area_is_bounded_by_nearest_face_and_dg1(package):
    _, mc = package
    case = mc.evaluate(dict(ratio=9, m_yp=45))
    assert case["inputs"]["ratio"] == 9
    assert case["base"].support_area_ratio == pytest.approx((1 + 2 * 45 / 450) ** 2)
    assert any("limitada" in note for note in case["warnings"])
    big = mc.evaluate(dict(ratio=9, m_xp=500, m_xm=500, m_yp=500, m_ym=500))
    assert big["base"].support_area_ratio == 4
    with pytest.raises(ValueError):
        mc.evaluate({"m_yp": -1})
    hidden = mc.evaluate({"vx": 12, "vy": -4, "path": mc.PATHS[0]})
    assert not hidden["vx"] and not hidden["vy"]
    assert any("estão salvos" in note for note in hidden["warnings"])


@pytest.mark.parametrize("n", [100.0, -90.0])
def test_flexible_each_model_balanced_loads_per_case(package, n):
    _, mc = package
    case = mc.evaluate(dict(flexible=True, n=n, vx=4, vy=-2, path=mc.PATHS[-1]))
    flex = case["flex"]
    assert flex["converged"]
    assert len(case["patterns"]) == 4
    for i, pat in enumerate(case["patterns"]):
        rods = pat["rods"]
        model = case["result"] if i < 2 else flex
        assert [a["tension"] for a in rods] == pytest.approx(model["tensions"])
        assert sum(a["vx"] for a in rods) == 4000
        assert sum(a["vy"] for a in rods) == -2000
        assert pat["concrete"] and pat["hardware"]
        assert any(q["id"].startswith("rod_bending_") for q in pat["hardware"])
        for q in pat["hardware"]:
            assert any(
                row["id"] == q["id"]
                and row["ratio"] == q["ratio"]
                and str(i + 1) in row["cases"]
                for row in case["hardware"]
            )
    assert flex["contact"] - sum(flex["tensions"]) == pytest.approx(n * 1000, rel=1e-6)
    assert case["critical"][-1] >= max(h["ratio"] for h in case["hardware"])
    assert "APROV" not in case["status"]
    full = check_files(mc, case, False)
    for label in (
        "MITC4",
        "Rígida elástica",
        "Acréscimo",
        "Caso 4",
        "Montagem, hastes e metal-base",
        "Tensão / referência",
    ):
        assert label in full
    assert mc.flex_summary(case) in check_files(mc, case, True)


def test_no_mixing_of_nonconverged_flexible_anchors(package, monkeypatch):
    _, mc = package
    monkeypatch.setattr(
        mc,
        "flexible_plate",
        lambda *a, **k: {
            "converged": False,
            "local_converged": False,
            "tensions": [1e8] * 4,
            "notes": [],
        },
    )
    r = mc.evaluate(dict(flexible=True))
    assert len(r["patterns"]) == 1 and r["issues"]
    assert max(a["tension"] for a in r["patterns"][0]["rods"]) < 1e8

    def impossible(*a, **k):
        raise ValueError("Geometria incompatível.")

    monkeypatch.setattr(mc, "flexible_plate", impossible)
    r = mc.evaluate(dict(flexible=True, n=-50, mx=0, my=0))
    assert not r["flex"] and any("Geometria incompatível" in v for v in r["issues"])
    assert len(r["patterns"]) == 1
    shear = mc.evaluate(dict(flexible=True, n=0, mx=0, my=0, vx=3, path=mc.PATHS[2]))
    assert not shear["flex"] and len(shear["patterns"]) == 2


def test_r02_json_and_flexible_export_from_catalogue(package):
    _, mc = package
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60
    ).run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    old = dict(mc.DATA, n=-80.0)
    old.pop("flexible")
    data = {"type": "base_w_biaxial", "version": 1, "inputs": old}
    app.file_uploader(key="biaxial_upload").upload(
        "antigo.json", json.dumps(data).encode(), "application/json"
    ).run()
    app.button(key="biaxial_load").click().run()
    assert not app.checkbox(key="bb_flexible").value
    assert app.number_input(key="bb_n").value == -80
    app.checkbox(key="bb_flexible").check().run()
    app.button(key="biaxial_generate").click().run()
    assert not app.exception and not app.error
    (origem, encoded, _), doc, pdf = app.session_state["biaxial_report"]
    assert origem == "medidas"
    assert json.loads(encoded)["inputs"]["flexible"]
    assert b"%PDF" in pdf[:10] and doc.startswith(b"PK")
    app.checkbox(key="bb_flexible").uncheck().run()
    assert "biaxial_report" not in app.session_state
