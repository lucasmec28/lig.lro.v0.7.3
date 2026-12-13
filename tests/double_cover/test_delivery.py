"""Regressions from the installed Streamlit app through the two Word exports."""

from dataclasses import replace
from io import BytesIO
import json
from math import hypot
from pathlib import Path
import runpy
from xml.etree import ElementTree

from docx import Document
import pytest
from streamlit.testing.v1 import AppTest
from lro import double_cover as dc
from lro.double_cover_drawing import image_bytes
from lro.double_cover_transfer import column_balance
from lro.double_cover_transfer_presentation import ratio_text

APP = Path(__file__).resolve().parents[2] / "app.py"
BASE = dc.presets()[dc.INITIAL_PRESET]


@pytest.mark.parametrize(
    "v,n",
    [
        (11000, 2000),
        (-83000, 12000),
        (17000, -1100),
        (-43000, -67000),
        (0, 12000),
        (0, -47000),
        (-18000, 0),
    ],
)
def test_column_balance_and_minimum(v, n):
    c = replace(BASE, V=v, N=n)
    result = dc.evaluate(c)
    assert result.minimum_factor == pytest.approx(max(1, 45000 / hypot(v, n)))
    for source, k in (("actual_actions", 1), ("actions", result.minimum_factor)):
        env = result.geometry[source]["beam_transfer_envelope"]
        assert set(env["column_balance"]) == {
            "three_edge",
            "beam_eb",
            "beam_timoshenko",
        }
        for state in env["column_balance"].values():
            assert state["totals"] == pytest.approx(
                [n * k, v * k, 0, 0, 0, v * k * c.pin_x], abs=1e-6
            )
    assert len(result.actual) == len(result.checks)
    assert len({r.id for r in result.checks}) == len(result.checks)


def test_imbalance_is_detected():
    case = dc.evaluate(BASE).geometry["actual_actions"]["beam_transfer_envelope"]
    groups = case["receiver_groups"]["beam_eb"]
    with pytest.raises(ArithmeticError, match="equilibram"):
        column_balance(BASE, groups, None, BASE.N + 1.0, BASE.V)


def test_governing_and_rounding():
    result = dc.evaluate(BASE)
    assert result.governing.id == "dc_receiver_top_vm"
    assert result.governing.ratio == pytest.approx(2.7731, abs=0.0001)
    assert result.status == "LIMITE DO MODELO EXCEDIDO"
    assert not result.resistance_failures
    assert len(result.conditional_model_failures) == 3
    web = next(r for r in result.checks if r.id == "dc_receiver_web_fin")
    assert ratio_text(web.ratio) == "1,0049"
    assert ratio_text(1.000001).startswith(">")
    assert ratio_text(0.999999).startswith("<")
    assert ratio_text(1) == "1,00"
    assert dc.evaluate(replace(BASE, V=750000.0)).status == "NÃO ATENDE"


def test_assembly_access_and_domains():
    available = dc.evaluate(BASE).geometry["tool_available"]
    assert any(
        i.severity == "interference" and i.origin == "assembly_access"
        for i in dc.evaluate(replace(BASE, tool_depth=available + 1.0)).issues
    )
    c = replace(
        BASE,
        rotation_mrad=8.0,
        capacity_mrad=5.0,
        tool_depth=80.0,
        stiffness_ratio=0.75,
    )
    r = dc.evaluate(c)
    assert not any(row.id.startswith("dc_rot_") for row in r.checks + r.actual)
    assert not any(i.origin == "rotation" for i in r.issues)
    assert not any(
        i.severity == "pending" and i.origin == "assembly_access" for i in r.issues
    )
    for name, old in dc.presets().items():
        if old.extension > 0:
            out = dc.evaluate(old)
            assert not any(
                x.id.startswith(("dc_rib_", "dc_receiver_", "dc_rot_"))
                for x in out.checks
            )
    assert not dc.evaluate(replace(BASE, V=0.0, N=0.0)).checks
    assert not dc.evaluate(replace(BASE, tool_depth=-1.0)).checks
    assert ElementTree.fromstring(image_bytes(c, "svg")).tag.endswith("svg")


def test_app_to_word_and_project():
    app = AppTest.from_file(str(APP), default_timeout=60).run()
    app.button(key="nav_guide_card_column_web_double_cover").click().run()
    assert not app.exception
    assert [w.value for w in app.error] == ["LIMITE DO MODELO EXCEDIDO"]
    assert any(w.value == "Nervura, enrijecedores e coluna" for w in app.subheader)
    assert any(
        w.value == "Condições de aplicação do modelo local" for w in app.subheader
    )
    assert not any("Rotação" in w.label for w in app.expander)
    assert not any("rotação" in str(w.value).lower() for w in app.warning)
    assert sum(w.value == dc.ASSEMBLY_NOTE for w in app.caption) == 1

    def click(label):
        next(b for b in app.button if b.label == label).click().run()
        assert not app.exception

    assert not {"dc_" + k for k in dc.LEGACY_ROTATION_FIELDS}.intersection(
        w.key for w in app.number_input
    )
    app.number_input(key="dc_tool_depth").set_value(90.0).run()
    project = app.session_state["_double_cover_project"]
    assert not set(dc.LEGACY_ROTATION_FIELDS).intersection(project["connection"])
    assert project["fixed_assumptions"]["assembly_stability_and_rotation"] == "external"
    assert dc.DoubleCoverConnection.from_dict(project).to_dict() == project
    counts = []
    for detail in (False, True):
        app.checkbox(key="dc_detailed").set_value(detail).run()
        click("Gerar memória de duas talas")
        _, saved, raw = app.session_state["dc_report"]
        assert saved == detail
        doc = Document(BytesIO(raw))
        body = doc.element.body
        counts.append(len(body.xpath(".//m:oMath")))
        full = " ".join(body.xpath(".//w:t/text()"))
        assert "1,0049" in full and "Horizontal superior" in full
        assert "Equilíbrio na face da alma da coluna" in full
        assert (
            "Giro até o plano frontal" not in full and full.count(dc.ASSEMBLY_NOTE) == 1
        )
        assert "LIMITE DO MODELO EXCEDIDO" in full
        assert len(doc.inline_shapes) > 0
    assert counts[1] > counts[0] > 0

    old = BASE.to_dict()
    old["connection"]["V"] = -41000.001347
    del old["connection"]["tool_depth"]
    app.file_uploader(key="dc_upload").upload(
        "antigo.json", json.dumps(old).encode(), "application/json"
    ).run()
    click("Abrir projeto de duas talas")
    imported = app.session_state["_double_cover_project"]
    assert imported["connection"]["V"] == old["connection"]["V"]
    assert not set(dc.LEGACY_ROTATION_FIELDS).intersection(imported["connection"])
    assert "dc_report" not in app.session_state
    old["connection"].update(
        rotation_mrad=200.0, capacity_mrad=1.0, stiffness_ratio=12.0
    )
    app.file_uploader(key="dc_upload").upload(
        "R02.json", json.dumps(old).encode(), "application/json"
    ).run()
    click("Abrir projeto de duas talas")
    imported = app.session_state["_double_cover_project"]
    assert imported["connection"]["rotation_mrad"] == 200.0
    assert not {"dc_" + k for k in dc.LEGACY_ROTATION_FIELDS}.intersection(
        w.key for w in app.number_input
    )
    app.file_uploader(key="dc_upload").upload(
        "erro.json", b"{}", "application/json"
    ).run()
    click("Abrir projeto de duas talas")
    assert "dc_import_error" in app.session_state
    assert app.session_state["_double_cover_project"] == imported


def test_source_integrity(tmp_path):
    loader = runpy.run_path(str(APP))
    files = loader["DOUBLE_COVER_FILES"]
    folder = tmp_path / "source"
    name = "lro/dc_rib.py"
    with pytest.raises(ValueError, match="ausente"):
        loader["install_sources"](tmp_path, folder, files)
    (folder / "lro").mkdir(parents=True)
    (folder / name).write_bytes(b"broken")
    with pytest.raises(ValueError, match="incompatível"):
        loader["install_sources"](tmp_path, folder, {name: files[name]})


@pytest.mark.parametrize("v,n", [(45000, 0), (80000, -25000), (500, 100)])
def test_legacy_external_inputs_cannot_govern_or_block_local_result(v, n):
    base = next(c for name, c in dc.presets().items() if "W460" in name)
    c = replace(base, V=v, N=n, tool_depth=65.0)
    legacy = c.to_dict()
    legacy["connection"].update(
        rotation_mrad=200.0, capacity_mrad=0.01, stiffness_ratio=8.0
    )
    legacy["fixed_assumptions"]["assembly_stability_and_rotation"] = "not_validated"
    imported = dc.DoubleCoverConnection.from_dict(legacy)
    clean, restored = dc.evaluate(c), dc.evaluate(imported)
    assert restored.governing == clean.governing
    assert restored.status == clean.status
    assert restored.issues == clean.issues
    assert restored.checks == clean.checks
    assert restored.actual == clean.actual
    assert any(row.id == "dc_stability_cover" for row in restored.checks)
    assert any(row.id == "dc_rib_stability" for row in restored.checks)
    assert not any(row.id.startswith("dc_rot_") for row in restored.checks)
    assert (
        "rotation_notes" not in restored.geometry["actions"]["beam_transfer_envelope"]
    )
    assert imported.to_dict()["connection"] == legacy["connection"]
    assert not any(issue.origin == "rotation" for issue in restored.issues)


def test_thick_cover_has_no_rotation_decision_but_keeps_physical_checks():
    thick = replace(BASE, cover_t=12.7, tool_depth=120)
    issues = dc.evaluate(thick).issues
    assert not any(
        "flexibilidade" in issue.text or "rotação" in issue.text for issue in issues
    )
    assert any(
        i.origin == "assembly_access" and i.severity == "interference" for i in issues
    )
