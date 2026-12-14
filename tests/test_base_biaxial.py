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
    np.testing.assert_allclose(
        np.array(r["capacities"]) / (kip * inch), [837, 837], rtol=0.005
    )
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
    q = (
        0.3084 * (n / (span * width) + abs(moment) / (width * span**2 / 6)) / 30
        + 0.0225
    ) * 51
    block = (
        span / 2
        + f
        - sqrt((span / 2 + f) ** 2 - 2 * (abs(moment) + n * f) / (q * width))
    )
    assert r["qmax"] == pytest.approx(q)
    assert r["area"] == pytest.approx(block * width)
    np.testing.assert_allclose(
        sorted(r["tensions"]), [0, 0] + [(q * width * block - n) / 2] * 2
    )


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
    assert any("MITC4" in s.value for s in app.subheader)
    app.radio(key="bb_model").set_value("legacy").run()
    app.selectbox(key="bb_path").select("Sem cortante").run()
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
    assert (
        not app.error
        and not app.exception
        and app.number_input(key="bb_n").value == -100.0
    )


def test_dg1_uplift_examples_4_7_12_and_4_7_13():
    # Mesmos P, f, B, N e concreto dos dois exemplos LRFD, com d e bf W12×96.
    inch, kip, ksi = 25.4, 4448.2216152605, 6.89475729317
    b = Base(
        19 * inch,
        19 * inch,
        12.7 * inch,
        12.2 * inch,
        0.900 * inch,
        2 * inch,
        50 * ksi,
        1.5 * inch,
        1.5 * inch,
        4 * ksi,
        10 * ksi,
        1,
        60 * kip,
        107500,
        20,
    )
    small = calculate(b, -100 * kip, 100 * kip * inch, 0)["dg1_uniaxial"]
    assert small["rod_max"] / kip == pytest.approx(28.125)
    assert small["contact"] == small["depth"] == 0
    large = calculate(b, -100 * kip, 1000 * kip * inch, 0)["dg1_uniaxial"]
    # Eq. 4-65. O guia subtrai 17,2 de 17,5 após arredondar o radical.
    # Verificar tanto o equilíbrio sem arredondar quanto o valor tabulado.
    assert large["depth"] / inch == pytest.approx(0.27432374731)
    assert round(large["depth"] / inch, 1) == 0.3
    assert 2 * large["rod_max"] / kip == pytest.approx(111.51885415)
    assert 2 * large["rod_max"] / kip == pytest.approx(113, rel=0.015)
    assert 2 * large["rod_max"] - large["contact"] == pytest.approx(100 * kip)
    assert (
        large["contact"] * (9.5 - large["depth"] / (2 * inch))
        + 2 * large["rod_max"] * 8
    ) / kip == pytest.approx(1000)


@pytest.mark.parametrize("axis", [0, 1])
def test_dg1_uplift_crossing_far_anchor_line_and_pure_flexure(axis):
    span = (BASE.length, BASE.width)[axis]
    f = span / 2 - 40

    def state(n, m):
        return calculate(BASE, n, m if axis == 0 else 0, m if axis == 1 else 0)[
            "dg1_uniaxial"
        ]

    U = 100000.0
    at = state(-U, -U * f)
    assert at["contact"] == 0 and at["rod_max"] == U / 2
    above = state(-U, U * f + 1000)
    assert above["contact"] > 0 and above["rod_max"] > U / 2
    pure = state(0, -22e6)
    assert pure["contact"] == pytest.approx(2 * pure["rod_max"])
    assert pure["contact"] * (span / 2 + f - pure["depth"] / 2) == pytest.approx(22e6)
    assert pure["ref"] == "DG1 §4.3.6"
    assert calculate(BASE, -U, 20e6, 11e6)["dg1_uniaxial"] is None


@pytest.mark.parametrize(
    "tp,mode", [(12, "full"), (19, "short"), (25, "lift"), (45, "anchor")]
)
def test_dg1_axis_capacity_reaches_first_resistance(tp, mode):
    b = replace(BASE, plate_t=tp)
    n = 100000.0
    cap = calculate(b, n, 0, 0)["capacities"][0]
    r = calculate(b, n, cap, 0)["dg1_uniaxial"]
    assert max(r["eta_plate"], r["eta_anchor"]) == pytest.approx(1)
    if mode in ("full", "short"):
        assert r["rod_max"] == 0
        assert (r["depth"] > 106.25) == (mode == "full")
        y = 450 - 2 * cap / n
        assert r["depth"] == pytest.approx(y)
        # Comprovação por equilíbrio da área sob uma faixa de 1 mm.
        mm = min(106.25, y)
        assert n / (320 * y) * mm * (106.25 - mm / 2) == pytest.approx(
            0.9 * 250 * tp**2 / 4
        )
    if mode == "lift":
        assert r["rod_max"] > 0 and r["eta_plate"] == pytest.approx(1)
        assert r["depth"] < 106.25
    if mode == "anchor":
        assert r["rod_max"] == pytest.approx(BASE.rod_rd)
    after = calculate(b, n, cap * 1.0001, 0)["dg1_uniaxial"]
    assert max(after["eta_plate"], after["eta_anchor"]) > 1


@pytest.mark.parametrize(
    "u,v,count",
    [
        (0.05, 0.05, 5),
        (0.18, 0.03, 4),
        (0.4, 0.46, 3),
        (0.01, 0.001, 4),
        (0.000001, 0.000001, 5),
    ],
)
def test_low_eccentricity_inverse_centroid_finds_all_contact_shapes(u, v, count):
    n = 10000.0
    r = calculate(BASE, n, -u * n * 225, v * n * 160)
    assert r["method"] == "Hassan · apenas contato"
    xy = r["poly"]
    assert len(xy) == count
    x, y = xy.T
    cross = x * np.roll(y, -1) - y * np.roll(x, -1)
    centroid = np.sum((xy + np.roll(xy, -1, axis=0)) * cross[:, None], axis=0) / (
        3 * cross.sum()
    )
    np.testing.assert_allclose(centroid, [-u, v], rtol=0, atol=1e-12)
    assert not any(r["tensions"])


def test_hassan_all_rods_active_in_shallow_contact():
    r = calculate(BASE, 0, 1e6, 0)
    depth = r["area"] / BASE.width
    assert depth < BASE.edge_y and all(r["tensions"] > 0)
    assert r["tensions"][0] / r["tensions"][2] == pytest.approx(
        (410 - depth) / (40 - depth)
    )
    assert r["concrete"][0] == pytest.approx(sum(r["tensions"]))
    assert r["concrete"][0] * (225 - depth / 2) + 370 * (
        r["tensions"][0] - r["tensions"][2]
    ) == pytest.approx(1e6)


def test_peak_strips_uniform_and_linear_pressure():
    b = BASE
    full = calculate(b, 100000, 0, 0)
    for s in full["compression_strips"]:
        assert s["peak_moment"] == pytest.approx(
            100000 / (450 * 320) * s["projection"] ** 2 / 2
        )
    dry = calculate(b, -100000, 0, 0)
    assert not any(row["peak_moment"] for row in dry["compression_strips"])
    # Trecho linear, q=0 em y=175 mm e q=4 MPa na borda.
    y = b.anchors[:, 0] * 225
    slope = 4 / (50 * b.kc)
    rods = b.ka * slope * np.maximum(175 - y, 0)
    contact = 0.5 * 50 * 4 * b.width
    axial = contact - sum(rods)
    moment = contact * (225 - 50 / 3) - rods @ y
    assert axial < 0
    r = calculate(b, axial, moment, 0)
    strips = {(s["axis"], s["side"]): s["peak_moment"] for s in r["compression_strips"]}
    assert strips[0, -1] == 0.0
    assert strips[0, 1] == pytest.approx(0.5 * 4 * 50 * (106.25 - 50 / 3))
    for side in [-1, 1]:
        assert strips[1, side] == pytest.approx(4 * 88**2 / 2)


def test_domain_advice_and_uniaxial_no_solution():
    b = BASE
    c = calculate(b, 100000, 22e6, 15e6, column_mpx=100e6, column_mpy=100e6)
    assert not c["scope_notes"]
    d = calculate(b, 100000, 22e6, 15e6, column_mpx=40e6, column_mpy=40e6)
    assert any("fora do intervalo" in n for n in d["scope_notes"])
    with pytest.raises(ValueError):
        calculate(b, 100000, 22e6, 15e6, column_mpx=0, column_mpy=50e6)
    assert c["dg1_uniaxial"] is None
    extreme = calculate(b, 1e5, 1e9, 0)
    assert extreme["dg1_uniaxial"] is None and extreme["scope_notes"]


def test_uniaxial_rejects_mathematical_root_with_compressed_rods():
    axial = 4_500_000.0
    q = 320 * 0.65 * 51
    # P/q supera a distância da borda comprimida à fileira tracionada.
    ecrit = (450 - axial / q) / 2
    assert 410 < axial / q < 450
    at = calculate(BASE, axial, ecrit * axial, 0)
    assert at["dg1_uniaxial"]["rod_max"] == 0
    after = calculate(BASE, axial, (ecrit + 0.01) * axial, 0)
    assert after["dg1_uniaxial"] is None
    assert any("compressão nas hastes" in note for note in after["scope_notes"])


def test_biaxial_interaction_thin_plate_reaches_yield_before_rod_engagement():
    b = replace(BASE, plate_t=19)
    n = 1e5
    r = calculate(b, n, 22e6, 15e6)
    # A pressão ainda é inferior a 0,65 fmax nos dois eixos. T=0.
    mx = 18_373_000.0
    my = 14_512_812.5
    np.testing.assert_allclose(r["capacities"], (mx, my))
    assert r["interaction"] == pytest.approx((22e6 / mx) ** 2 + (15e6 / my) ** 2)
    assert r["interaction"] > 1
