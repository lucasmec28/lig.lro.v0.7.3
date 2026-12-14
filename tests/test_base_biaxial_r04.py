"""Integração da placa flexível, seis resultantes, troca de rotina e memórias."""

from io import BytesIO
import json
from pathlib import Path

from docx import Document
import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def package():
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=75).run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert not app.exception and not app.error
    from lro import base_biaxial_mc as mc

    return app, mc


def example():
    return json.loads(
        (ROOT / "examples/Base_W_biaxial_seis_esforcos_R04.json").read_text(
            encoding="utf-8"
        )
    )


@pytest.mark.parametrize(
    "n,mx,my,mz",
    [
        (85, 4, 7, 0.5),
        (-30, 2, -3, -2),
        (0, 7, -2, 1),
        (0, 0, 0, 3),
        (-120, 0, 0, 0),
        (0, 0, 1, 0),
        (36, -7, 0, -0.3),
    ],
)
def test_actions_together(package, n, mx, my, mz):
    _, mc = package
    d = dict(example()["inputs"], n=n, mx=mx, my=my, mz=mz)
    case = mc.evaluate(d)
    r, u = case["result"], case["flex"]
    assert len(case["patterns"]) == 1
    pat = case["patterns"][0]
    rods = pat["rods"]
    assert pat["mode"] == "equal_four"
    for rod in rods:
        assert rod["nbr_interaction"] == pytest.approx(
            (rod["tension"] / 112601.662) ** 2 + (rod["shear"] / 67560.9972) ** 2, rel=1e-7
        )
    assert pat["free_arm"] and pat["concrete"]
    if mz:
        assert pat["concrete"]["pending"]
        assert any("empenamento" in s for s in case["issues"])
    assert [a["tension"] for a in rods] == pytest.approx(
        u["tensions"] if u else [0] * 4
    )
    assert r["concrete"][0] - sum(a["tension"] for a in rods) == pytest.approx(
        1e3 * n, abs=0.05
    )
    assert r["concrete"][1] - sum(a["y"] * a["tension"] for a in rods) == pytest.approx(
        1e6 * mx, abs=2.0
    )
    assert r["concrete"][2] + sum(a["x"] * a["tension"] for a in rods) == pytest.approx(
        1e6 * my, abs=2.0
    )
    assert mc.shear_balance(case) == pytest.approx([194500, 0, 0, 0], abs=1e-7)
    assert case["weld"] and case["weld"]["segments"]
    assert not r["interaction"]
    assert case["status"] != "APROVADA"


def test_no_silent_change_of_model_or_load(package, monkeypatch):
    _, mc = package
    data = example()["inputs"]
    for changed in (
        {"path": mc.PATHS[0]},
        {"path": mc.PATHS[1]},
        {"model": "legacy"},
        {"mz": float("nan")},
        {"model": "other"},
        {"path": mc.PATHS[0], "mz": 0},
    ):
        with pytest.raises(ValueError):
            mc.evaluate(data | changed)
    monkeypatch.setattr(mc, "flexible_plate", lambda *a, **k: {"converged": False})
    with pytest.raises(ValueError, match="Sem resultado MITC4"):
        mc.evaluate(data)


def test_mz_only_and_no_action(package):
    _, mc = package
    for mz in (2.0, -2.0, 0.0):
        c = mc.evaluate(dict(example()["inputs"], n=0, mx=0, my=0, vx=0, vy=0, mz=mz))
        assert c["flex"] is None
        assert c["result"]["concrete"] == (0.0, 0.0, 0.0)
        assert sum(a["shear"] for a in c["patterns"][0]["rods"]) == pytest.approx(
            abs(mz) * 1e6 / (120**2 + 185**2) ** 0.5
        )
        doc, pdf = mc.reports(c, False)
        assert len(Document(BytesIO(doc)).inline_shapes) == 1 and pdf.startswith(
            b"%PDF"
        )
        if not mz:
            assert any("Sem solicitações" in w for w in c["warnings"])


def test_json_ui_reports_and_classic_migration(package):
    a, mc = package
    a.button(key="bb_example").click().run()
    assert not a.exception and not a.error
    assert a.session_state["biaxial_last_result"]["inputs"] == example()["inputs"]
    for full in (False, True):
        a.checkbox(key="biaxial_detailed").set_value(full).run()
        a.button(key="biaxial_generate").click().run()
        assert not a.exception and not a.error
        (encoded, detailed), doc, pdf = a.session_state["biaxial_report"]
        assert detailed == full and json.loads(encoded) == example()
        assert pdf.startswith(b"%PDF-") and b"%%EOF" in pdf[-100:]
        word = Document(BytesIO(doc))
        assert len(word.inline_shapes) == 2
        texts = " ".join(
            word.element.body.xpath(".//w:t/text()")
            + word.element.body.xpath(".//m:t/text()")
        )
        assert all(
            k in texts
            for k in ["R04", "MITC4", "Mz = 0,750", "H1", "H4", "REVISAR DETALHE"]
        )
        assert "Hassan" not in texts and "4-69" not in texts
        if full:
            assert "Jw = Ix + Iy" in texts and "Vxi = Vx/4" in texts
    a.number_input(key="bb_mz").set_value(-3.0).run()
    assert "biaxial_report" not in a.session_state
    for version in (2, 1):
        data = example()
        data["version"] = version
        if version == 1:
            for k in ("model", "mz", "flexible"):
                del data["inputs"][k]
        a.file_uploader(key="biaxial_upload").upload(
            f"v{version}.json", json.dumps(data).encode(), "application/json"
        ).run()
        a.button(key="biaxial_load").click().run()
        assert not a.exception and not a.error
        c = a.session_state["biaxial_last_result"]
        assert c["primary"] == (version == 2)
        assert c["mz"] == (0.75 if version == 2 else 0)
        assert len(c["patterns"]) == (1 if version == 2 else 2)
