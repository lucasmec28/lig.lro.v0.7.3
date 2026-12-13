"""Regressões independentes da ligação com duas talas entre vigas ortogonais.

Os ensaios usam esforços em N, comprimentos em mm e tensões em MPa.
"""

import json
from dataclasses import replace
from math import hypot, sqrt

import pytest
from lro.vv import STEELS, BeamPair, evaluate, geometry, limits, presets

PLAIN, SINGLE, DOUBLE = presets().values()


def by_id(result):
    assert result.checks and not result.numeric_failures
    rows = {r.id: r for r in result.checks}
    assert len(rows) == len(result.checks)
    assert all(r.numerically_valid for r in [*result.checks, *result.actual])
    return rows


@pytest.mark.parametrize("c", (PLAIN, SINGLE, DOUBLE), ids=["plain", "upper", "both"])
def test_bolt_group_moments_and_transfer_to_weld(c):
    result = evaluate(c)
    rows = by_id(result)
    for case, factor in (("actual_actions", 1), ("actions", result.minimum_factor)):
        action = result.geometry[case]
        v, n = c.V * factor, c.N * factor
        assert action["M"] == pytest.approx(v * (c.fin_length + c.gap / 2))
        for member, x in (
            ("fin", c.fin_length - c.edge_x),
            ("beam", c.fin_length + c.gap + c.edge_x),
        ):
            group = action["bolt_groups"][member]
            forces = group["forces"]
            assert len(forces) == c.n
            assert sum(fx for fx, _ in forces) == pytest.approx(n, abs=1e-8)
            assert sum(fy for _, fy in forces) == pytest.approx(v)
            moment = sum(
                ((c.n - 1) / 2 - i) * c.pitch * fx for i, (fx, _) in enumerate(forces)
            )
            assert moment == pytest.approx(group["moment"])
            assert moment + x * v == pytest.approx(action["M"])
            if case == "actions":
                assert rows["dc_bolt_" + member].demand == pytest.approx(
                    max(hypot(*f) for f in forces)
                )
        assert action["bolt_groups"]["beam"]["moment"] == pytest.approx(
            -action["bolt_groups"]["fin"]["moment"]
        )


@pytest.mark.parametrize(
    "v,n",
    [(6000.0, -8000.0), (-36000.0, 27000.0), (0.0, -10000.0), (-80000.0, 25000.0)],
)
def test_resultant_threshold_preserves_sign_and_input(v, n):
    joint = replace(PLAIN, V=v, N=n)
    result = evaluate(joint)
    by_id(result)
    k = max(1.0, 45000.0 / hypot(v, n))
    assert result.minimum_factor == pytest.approx(k)
    for key, scale in (("actual_actions", 1.0), ("actions", k)):
        a = result.geometry[key]
        assert [a["V"], a["N"]] == pytest.approx([v * scale, n * scale])
    assert (joint.V, joint.N) == (v, n)


def test_no_load_no_direction_and_comparison_without_minimum():
    r = evaluate(replace(PLAIN, V=0.0, N=0.0))
    assert any(i.origin == "zero_actions" for i in r.issues)
    assert not r.checks and not r.actual and r.governing is None
    compare = evaluate(replace(PLAIN, V=1200.0, norm_minimum=False))
    assert compare.minimum_factor == 1
    assert compare.geometry["actions"]["V"] == 1200.0
    assert any(i.severity == "pending" for i in compare.issues)


def test_signed_weld_field_double_fillet_and_transverse_loading():
    x = replace(PLAIN, V=-92000.0, N=-18000.0, fin_length=134.0, gap=16.0)
    r = evaluate(x)
    rows = by_id(r)
    h = 2 * x.edge_v + (x.n - 1) * x.pitch
    m = x.V * (x.fin_length + x.gap / 2)
    qx = max(abs(x.N / h + side * 6 * m / h**2) for side in (-1, 1))
    q = hypot(qx, x.V / h)
    assert rows["vv_weld"].demand == pytest.approx(q / (sqrt(2) * x.weld_web))
    assert rows["vv_weld"].resistance == pytest.approx(0.6 * x.fw / 1.35)
    assert rows["vv_fin_base"].demand == pytest.approx(q)
    assert rows["vv_support_punch"].demand == pytest.approx(qx)
    assert rows["vv_support_base"].demand == pytest.approx(q)
    main = STEELS[x.support_steel]
    strip = min(0.6 * main.fy / 1.1, 0.6 * main.fu / 1.35) * x.support.tw
    assert rows["vv_support_shear"].resistance == pytest.approx(strip * h)
    assert rows["vv_support_base"].resistance == pytest.approx(2 * strip)
    assert any(i.origin == "support_panel" for i in r.issues)
    assert "vv_support_yield" not in rows


def test_central_plate_and_covers_have_distinct_arms_and_count():
    c = replace(PLAIN, V=60000.0, N=18000.0)
    rows = by_id(evaluate(c))
    for label, arm, t in (
        ("root", c.fin_length + c.gap / 2, c.fin_t),
        ("fin", c.edge_x + c.gap / 2, c.fin_t),
        ("cover", c.edge_x + c.gap / 2, 2 * c.cover_t),
        ("beam", c.edge_x + c.gap / 2, c.beam.tw),
    ):
        a = t * c.hp
        expected = hypot(
            abs(c.N) / a + 6 * abs(c.V) * arm / (a * c.hp), sqrt(3) * 1.5 * c.V / a
        )
        assert rows["dc_yield_" + label].demand == pytest.approx(expected)
    # Keep the bolt spacing unchanged while varying only the weld eccentricity.
    farther = by_id(evaluate(replace(c, fin_length=c.fin_length + 30)))
    assert farther["dc_bolt_fin"].ratio == pytest.approx(rows["dc_bolt_fin"].ratio)
    assert farther["dc_yield_root"].ratio > rows["dc_yield_root"].ratio
    assert farther["vv_weld"].ratio > rows["vv_weld"].ratio


def test_unstiffened_support_tension_end_distance_and_level_offset():
    c = replace(PLAIN, offset=12.0, V=0.0, N=56000.0)
    s = c.support
    w = s.d - 2 * s.tf
    u = c.offset + (c.beam.d - c.hp) / 2 - s.tf
    v = w - u - c.hp
    inv = 1 / u + 1 / v
    expected = (
        STEELS[c.support_steel].fy
        * s.tw**2
        * (4 * sqrt(2 * w * inv) + c.fin_t * inv)
        / (4 * 1.1)
    )
    reach = c.fin_t / 2 + sqrt(2 * w / inv)
    for delta, warn in ((-0.01, True), (0.01, False)):
        result = evaluate(replace(c, end_distance=reach + delta))
        assert by_id(result)["vv_support_yield"].resistance == pytest.approx(expected)
        assert any(i.origin == "end_distance" for i in result.issues) == warn


def test_cut_at_lower_flange_mirrors_upper_flange():
    # Reflect both beams about a common horizontal axis, including their top offset.
    c = replace(SINGLE, V=75000.0, N=14000.0)
    mirrored = replace(
        c,
        cope_top=0.0,
        cope_bottom=c.cope_top,
        offset=c.support.d - c.beam.d - c.offset,
        V=-c.V,
    )
    first = by_id(evaluate(c))
    second = by_id(evaluate(mirrored))
    assert "vv_cope_combined" in first
    assert not any(
        i.severity in ("error", "interference") for i in geometry(mirrored)[0]
    )
    for key in (
        "vv_cope_net",
        "vv_cope_combined",
        "vv_web",
        "vv_support_yield",
        "vv_weld",
    ):
        assert first[key].ratio == pytest.approx(second[key].ratio)


def test_single_cope_shear_only_counts_the_remaining_straight_part_of_the_web():
    # From the cut at 40 mm to the start of the uncut flange fillet at 292 mm.
    c = SINGLE
    section = STEELS[c.beam_steel]
    t = c.beam.tw
    remaining = c.beam.d - c.cope_top - (c.beam.d - c.beam.clear) / 2
    assert remaining == pytest.approx(252.0)
    slender = remaining / t
    base = sqrt(1.2 * 200000 / section.fy)
    assert slender > 1.37 * base
    cv = 1.24 * (1.1 * base / slender) ** 2
    gross = 0.6 * section.fy * remaining * t * cv / 1.1
    net = 0.6 * section.fu * (remaining - c.n * c.dh_net) * t / 1.35
    assert by_id(evaluate(c))["vv_web"].resistance == pytest.approx(min(gross, net))


def test_double_cope_net_modulus_from_centred_web_and_holes():
    c = replace(DOUBLE, V=-96000.0, N=15000.0)
    h = c.beam.d - c.cope_top - c.cope_bottom
    t = c.beam.tw
    d = c.dh_net
    ys = [(j - (c.n - 1) / 2) * c.pitch for j in range(c.n)]
    area = (h - c.n * d) * t
    inertia = t * h**3 / 12 - sum(t * d * (d**2 / 12 + y**2) for y in ys)
    stress = c.N / area + abs(c.V) * (c.cope_length + c.gap / 2) * h / (2 * inertia)
    first = by_id(evaluate(c))
    assert first["vv_cope_net"].demand == pytest.approx(stress)
    drilled = by_id(evaluate(replace(c, drilled=True)))
    assert drilled["vv_cope_net"].ratio < first["vv_cope_net"].ratio
    assert "vv_cope_net" not in by_id(evaluate(PLAIN))


def test_opposite_stiffener_is_separate_and_never_reduces_primary_demand():
    stiff = by_id(evaluate(DOUBLE))
    plain = by_id(evaluate(replace(DOUBLE, stiffener_t=0.0)))
    for key in ("vv_stiffener_web", "vv_stiffener_flange", "vv_stiffener_local"):
        assert key in stiff and key not in plain
    for key in ("vv_support_shear", "vv_support_punch", "vv_support_base", "vv_weld"):
        assert stiff[key].ratio == pytest.approx(plain[key].ratio)
    reversed_load = by_id(evaluate(replace(DOUBLE, V=-DOUBLE.V)))
    for key in (
        "vv_stiffener_web",
        "vv_stiffener_flange",
        "vv_cope_combined",
        "vv_weld",
    ):
        assert stiff[key].ratio == pytest.approx(reversed_load[key].ratio)


def test_stiffener_flange_weld_centroid_accounts_for_corner_clip_and_free_edge():
    c = replace(DOUBLE, offset=12.0)
    s = c.support
    free_edge = (s.bf - s.tw) / 2 - c.clearance
    weld_length = free_edge - c.corner_clip
    weld_centre = (free_edge + c.corner_clip) / 2
    # Entire transverse lever arm, from the nominal pin to the rear flange weld.
    lever = c.fin_length + c.gap / 2 + s.tw + weld_centre
    moment = abs(c.V) * lever + abs(c.N) * abs(c.offset + c.beam.d / 2 - s.d / 2)
    horizontal = abs(c.N) / 2 + moment / (s.d - 2 * s.tf)
    row = by_id(evaluate(c))["vv_stiffener_flange"]
    assert row.demand == pytest.approx(hypot(horizontal, c.V) / weld_length)


def test_physical_clearance_and_high_load_rejection():
    h = limits(PLAIN)["height"]
    near = replace(PLAIN, pitch=(h - 2 * PLAIN.edge_v) / (PLAIN.n - 1))
    assert not any(i.severity == "interference" for i in geometry(near)[0])
    assert any(
        i.severity == "interference"
        for i in geometry(replace(near, pitch=near.pitch + 0.01))[0]
    )
    assert any(
        i.severity == "interference"
        for i in geometry(replace(PLAIN, tool_radius=80.0))[0]
    )
    assert evaluate(replace(PLAIN, V=800000.0)).resistance_failures


@pytest.mark.parametrize(
    "fields",
    [
        {"n": 1},
        {"n": 3.0},
        {"pitch": 0.0},
        {"edge_x": 1.0},
        {"gap": -1.0},
        {"V": float("nan")},
        {"N": float("inf")},
        {"threads": 1},
        {"cope_length": 32.0},
        {"cope_top": 1.0, "cope_length": 32.0},
        {"cope_bottom": 40.0, "cope_length": 8.0, "cope_r": 12.0},
        {"stiffener_t": 9.525, "weld_stiffener_column": 0.0},
        {"offset": 999.0},
        {"spacing_class": "missing"},
        {"bolt": "ASTM A307"},
    ],
)
def test_invalid_input_cannot_produce_a_result_or_replace_a_project(fields):
    c = replace(PLAIN, **fields)
    r = evaluate(c)
    assert any(i.severity == "error" for i in r.issues)
    assert not r.checks and r.governing is None
    with pytest.raises(ValueError):
        BeamPair.from_dict(c.to_dict())


def test_json_roundtrip_preserves_input_precision_and_rejects_wrong_catalogue_or_family():
    for c in presets().values():
        x = replace(c, V=-11000.002391, N=0.1234, notes="Conferência · viga")
        y = BeamPair.from_dict(json.loads(json.dumps(x.to_dict())))
        assert x == y
    for key, value in (
        ("connection_type", "column_web_double_cover"),
        ("units", "kN-mm-MPa"),
        ("schema_version", 2),
    ):
        with pytest.raises(ValueError):
            BeamPair.from_dict(dict(PLAIN.to_dict(), **{key: value}))
    bad = PLAIN.to_dict()
    bad["connection"]["beam"]["tw"] += 0.01
    with pytest.raises(ValueError):
        BeamPair.from_dict(bad)
