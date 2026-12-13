"""User path through alternative geometry, triggered actions and draft preservation."""

from dataclasses import replace
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from lro import double_cover as dc
from lro.dc_guidance import compatible_stock, guide, spacing_limits, span, trial_layout

C = dc.presets()[dc.INITIAL_PRESET]
P = dc.profiles()
APP = Path(__file__).resolve().parents[2] / "app.py"


def test_clearance_just_at_limit_and_cant_fit():
    closed = replace(C, edge_v=74.0)
    assert closed.beam.clear - closed.hp == 20.0
    assert not any(i.origin == "beam_fit" for i in dc.geometry(closed)[0])
    assert any(
        i.origin == "beam_fit" for i in dc.geometry(replace(closed, edge_v=74.01))[0]
    )
    assert span(*guide(C)["pitch"]) == "51,44 a 104,00 mm"
    assert guide(C)["rootmax"] == pytest.approx(330.5)
    assert any(i.origin == "rib_end_distance" for i in dc.geometry(C)[0])
    small = replace(C, beam=P["W 150 x 13,0"])
    assert trial_layout(small) is None
    assert guide(small)["height"][1] == 98.0


def test_spacing_horizontal_and_decimal_equality():
    c = replace(C, db=31.75, n=3, pitch=85.725, edge_x=41.0, edge_v=42.0, gap=2.0)
    issues = dc.geometry(c)[0]
    assert any("2e + g" in i.text and i.severity == "noncompliance" for i in issues)
    assert not any("Passo vertical abaixo" in i.text for i in issues)
    assert not any("2e + g" in i.text for i in dc.geometry(replace(c, gap=3.725))[0])
    assert any(
        "Passo vertical abaixo" in i.text
        for i in dc.geometry(replace(c, pitch=85.72))[0]
    )


def test_exposure_mode_and_prior_schema():
    old = C.to_dict()
    del old["connection"]["spacing_class"]
    assert dc.DoubleCoverConnection.from_dict(old).spacing_class == "a"
    assert spacing_limits(C)[1] == 156.0
    b = replace(C, spacing_class="b", pitch=100.0)
    assert spacing_limits(b)[1] == 91.0
    assert any(
        "6.3.10" in i.reference and i.severity == "noncompliance"
        for i in dc.geometry(b)[0]
    )
    other = replace(C, spacing_class="other")
    assert any(
        i.origin == "spacing" and i.severity == "pending" for i in dc.geometry(other)[0]
    )
    assert trial_layout(other) is None


def test_hardware_and_compatible_stock():
    assert C.access_radius > C.tool_radius
    assert compatible_stock(C) == '5/16"'
    thin = replace(C, fin_t=6.35)
    assert span(*guide(thin)["welds"][0]) == "Sem faixa compatível"
    assert any(i.severity == "noncompliance" for i in dc.geometry(thin)[0])
    assert any(
        i.origin == "assembly_access" and i.severity == "interference"
        for i in dc.geometry(replace(C, tool_depth=10.0))[0]
    )
    short = replace(
        C, support=replace(C.support, bf=C.support.tw + 2 * (2 * C.corner_clip + 38))
    )
    joints = dc.weld_interfaces(short)
    assert joints[1]["length"] == 38.0 and joints[1]["ok"]
    assert any(i.origin == "short_weld" for i in dc.geometry(short)[0])


@pytest.mark.parametrize(
    "values", [{"root_height": 161.5}, {"support": P["W 360 x 39,0"], "edge_x": 50.0}]
)
def test_net_geometry_message(values):
    r = dc.evaluate(replace(C, **values))
    assert r.status == "GEOMETRIA INVÁLIDA" and not r.checks
    assert any(i.origin == "rib_net_geometry" for i in r.issues)


@pytest.mark.parametrize(
    "name", ["W 200 x 19,3", "W 250 x 17,9", "W 460 x 74,0", "W 610 x 82,0"]
)
def test_simultaneous_fit_keeps_loads_and_plates(name):
    c = replace(C, beam=P[name])
    fitted = trial_layout(c)
    assert fitted is not None
    assert (fitted.V, fitted.N, fitted.fin_t, fitted.cover_t, fitted.stiffener_t) == (
        c.V,
        c.N,
        c.fin_t,
        c.cover_t,
        c.stiffener_t,
    )
    assert not any(
        i.severity in ("interference", "extrapolation", "noncompliance", "error")
        or i.origin == "rib_end_distance"
        for i in dc.geometry(fitted)[0]
    )
    assert trial_layout(fitted) is None


def test_units_undo_and_conditional_fields():
    a = AppTest.from_file(str(APP), default_timeout=60).run()
    a.button(key="nav_guide_card_column_web_double_cover").click().run()
    assert not a.exception
    a.radio(key="dc_force_unit").set_value("kN").run()
    assert a.number_input(key="dc_V_kn").value == 11.0

    def project():
        assert not a.exception
        return a.session_state["_double_cover_project"]["connection"]

    a.number_input(key="dc_V_kn").set_value(150.8)
    a.number_input(key="dc_N_kn").set_value(-23.45).run()
    a.radio(key="dc_force_unit").set_value("kgf").run()
    assert (project()["V"], project()["N"]) == (150800.0, -23450.0)
    assert not {"dc_" + k for k in dc.LEGACY_ROTATION_FIELDS}.intersection(
        w.key for w in a.number_input
    )
    a.number_input(key="dc_tool_depth").set_value(66.0)
    a.selectbox(key="dc_beam_name").select("W 200 x 19,3").run()
    before = project()
    a.button(key="dc_fit").click().run()
    assert project()["n"] == 2 and project()["V"] == 150800.0
    a.button(key="dc_undo_fit").click().run()
    assert project() == before
    a.number_input(key="dc_extension").set_value(100.0).run()
    assert not {"dc_rotation_mrad", "dc_tool_depth"}.intersection(
        w.key for w in a.number_input
    )
    a.number_input(key="dc_extension").set_value(0.0).run()
    assert project() == before
    a.selectbox(key="dc_beam_name").select("Seção I personalizada").run()
    assert project()["beam"]["name"] == "W 200 x 19,3"
