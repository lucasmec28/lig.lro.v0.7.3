"""Equilíbrio independente, exemplo do DG1 e acesso ao formulário empacotado."""

from dataclasses import replace
from math import sqrt
from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from base_analitica_overlay.lro.base_biaxial import Base, calculate, tension_strip

BASE = Base(
    length=450,
    width=320,
    depth=250,
    flange_width=180,
    flange_t=12,
    plate_t=25,
    fy=250,
    edge_y=40,
    edge_x=40,
    fc=30,
    grout_fc=60,
    support_area_ratio=4,
    rod_rd=60000,
    ka=107500,
    kc=20,
)


def test_aisc_example_4_7_14():
    inch, kip, ksi = 25.4, 4448.2216152605, 6.89475729317
    b = Base(
        14 * inch,
        14 * inch,
        8.50 * inch,
        8.11 * inch,
        0.685 * inch,
        1.75 * inch,
        50 * ksi,
        1.50 * inch,
        1.50 * inch,
        4 * ksi,
        10 * ksi,
        4,
        12.7 * kip,
        107500,
        20,
    )
    r = calculate(b, 90 * kip, 700 * kip * inch, 450 * kip * inch)
    np.testing.assert_allclose(np.array(r["capacities"]) / (kip * inch), [837, 837], rtol=0.005)
    assert r["interaction"] == pytest.approx(0.988, rel=0.008)


@pytest.mark.parametrize("direction,moment", [(0, 22e6), (1, -15e6)])
def test_uniform_uniaxial_block_equals_independent_quadratic(direction, moment):
    n = 100000.0
    moments = [0.0, 0.0]
    moments[direction] = moment
    r = calculate(BASE, n, *moments)
    assert r["method"] == "Hassan · contato e hastes"
    span, width = ((450, 320), (320, 450))[direction]
    f = span / 2 - 40
    q = (0.3084 * (n / (span * width) + abs(moment) / (width * span**2 / 6)) / 30 + 0.0225) * 51
    block = span / 2 + f - sqrt((span / 2 + f) ** 2 - 2 * (abs(moment) + n * f) / (q * width))
    assert r["qmax"] == pytest.approx(q)
    assert r["area"] == pytest.approx(block * width)
    np.testing.assert_allclose(sorted(r["tensions"]), [0, 0] + [(q * width * block - n) / 2] * 2)


def test_biaxial_triangular_uniform_block_three_rods_independent_statics():
    # Known triangular footprint in u,v; choose anchor forces and derive loads
    # analytically so that the calibrated stress is self-consistent.
    b = BASE
    threshold = 0.65
    leg = 2 - threshold
    area = b.width * b.length / 4 * leg**2 / 2
    centroid = 1 - leg / 3
    weights = np.maximum(threshold - b.anchors.sum(axis=1), 0)
    rod_per_unit_q = 0.40 * area * weights / weights.sum()
    n = area - rod_per_unit_q.sum()
    mu, mv = area * centroid - rod_per_unit_q @ b.anchors
    index_per_q = (n + 3 * (mu + mv)) / (b.width * b.length * b.fc)
    q = 0.0225 * b.nominal_bearing / (1 - 0.3084 * b.nominal_bearing * index_per_q)
    r = calculate(b, n * q, mu * q * b.length / 2, mv * q * b.width / 2)
    assert r["method"] == "Hassan · contato e hastes"
    assert r["area"] == pytest.approx(area)
    assert r["qmax"] == pytest.approx(q)
    np.testing.assert_allclose(r["tensions"], rod_per_unit_q * q, atol=1e-5)


def test_low_eccentricity_centered_and_one_direction():
    centered = calculate(BASE, 100000, 0, 0)
    assert centered["area"] == pytest.approx(450 * 320)
    assert centered["qmax"] == pytest.approx(100000 / (450 * 320))
    edge = calculate(BASE, 100000, -1e6, 0)
    assert edge["method"] == "Hassan · apenas contato"
    assert edge["area"] == pytest.approx((450 - 2 * 1e6 / 100000) * 320)
    np.testing.assert_array_equal(edge["tensions"], 0)


@pytest.mark.parametrize("mx,my", [(0, 0), (2e6, 1e6), (-2e6, 1e6), (2e6, -1e6)])
def test_uplift_without_bearing(mx, my):
    u = 100000.0
    y = BASE.anchors[:, 0] * BASE.length / 2
    x = -BASE.anchors[:, 1] * BASE.width / 2
    rods = u / 4 - mx * y / sum(y * y) + my * x / sum(x * x)
    r = calculate(BASE, -u, mx, my)
    assert r["qmax"] == 0 and r["area"] == 0 and r["interaction"] is None
    assert r["method"].endswith("elástica")
    np.testing.assert_allclose(r["tensions"], rods)


def test_biaxial_uplift_with_corner_contact():
    # Triangular contact; pressure goes from zero at the cut to q at the corner.
    b = replace(BASE, ka=300000)
    h, slope = 0.85, 0.3
    leg = 2 - h
    area = b.length * b.width / 4 * leg**2 / 2
    q = b.kc * slope * leg
    c = q * area / 3
    center = 1 - leg / 4
    rods = b.ka * slope * np.maximum(h - b.anchors.sum(axis=1), 0)
    n = c - rods.sum()
    mu, mv = c * center - rods @ b.anchors
    assert n < 0
    r = calculate(b, n, mu * b.length / 2, mv * b.width / 2)
    assert r["method"].endswith("elástica")
    assert r["qmax"] == pytest.approx(q)
    assert r["area"] == pytest.approx(area)
    assert r["concrete"][0] == pytest.approx(c)
    np.testing.assert_allclose(r["tensions"], rods, atol=1e-6)
    np.testing.assert_allclose(r["residual"], 0.0, atol=0.001)
    assert r["interaction"] is None


def test_reflection_and_no_strength_outside_dg1():
    b = BASE
    plus = calculate(b, 100000, 22e6, 15e6)
    minus = calculate(b, 100000, -22e6, -15e6, independent_shear=False)
    assert minus["method"] == plus["method"]
    assert not minus["note"]
    np.testing.assert_allclose(minus["tensions"], plus["tensions"][::-1], atol=1e-6)
    assert minus["interaction"] is None
    assert calculate(b, 0, 22e6, 15e6)["interaction"] is None
    assert calculate(b, 0, 0, 0)["area"] == 0


def test_no_root_exposed_and_overloaded_plate_has_no_interaction():
    r = calculate(replace(BASE, support_area_ratio=1), 100000, 22e6, 0)
    assert r["note"] and r["method"].endswith("elástica")
    overload = calculate(BASE, 1e7, 0, 0)
    assert overload["capacities"] == [0.0, 0.0]
    assert overload["interaction"] is None


def test_tension_strip_clipped_at_flange_and_half_spacing():
    assert tension_strip(BASE) is None
    b = replace(BASE, edge_x=120)
    width, arm, rd = tension_strip(b)
    assert arm == 60 and width == 90
    assert rd == pytest.approx(0.9 * 250 * 25**2 * 90 / (4 * 60))


def test_invalid_geometry_and_nonfinite_actions():
    with pytest.raises(ValueError):
        calculate(replace(BASE, edge_y=110), 10000, 0, 0)
    with pytest.raises(ValueError):
        calculate(BASE, 0, np.nan, 0)


def test_packaged_catalogue_and_both_axial_signs():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60
    ).run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert not app.error and not app.exception
    assert any("Hassan" in s.value for s in app.subheader)
    assert any("4-69" in s.value for s in app.markdown)
    app.number_input(key="bb_n").set_value(-100.0).run()
    assert not app.error and not app.exception
    assert any("compatibilidade elástica" in s.value for s in app.subheader)
    assert not any("Índice parcial" in s.value for s in app.markdown)
    app.number_input(key="bb_ey").set_value(180.0).run()
    assert app.error and not app.metric and not app.exception
    app.number_input(key="bb_ey").set_value(40.0).run()
    app.selectbox(key="connection_family").select("Catálogo").run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert not app.error and not app.exception and app.number_input(key="bb_n").value == -100.0
