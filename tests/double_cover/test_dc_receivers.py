"""Reações, cortes unilaterais, excentricidade da face e resistência das faixas."""

from dataclasses import replace
from math import hypot, sqrt

import pytest
from lro.dc_receivers import (
    _column_cut,
    _section,
    _strip_actions,
    _torsion_modulus,
    assess,
)
from lro.double_cover import INITIAL_PRESET, internal_weld_group, presets
from lro.double_cover_transfer import transfer_envelope


def case(v, n, **geometry):
    c = replace(presets()[INITIAL_PRESET], **geometry)
    group = internal_weld_group(c, v, n)
    transfer = transfer_envelope(c, v, n, group)
    return c, transfer, group


@pytest.mark.parametrize("v,n", [(44e3, 8e3), (-44e3, 8e3), (0, -30e3), (19e3, 0)])
def test_concurrent_loads_recovered_once_at_centre(v, n):
    c, transfer, _ = case(v, n)
    for model, levels in transfer["receiver_groups"].items():
        for level, group in levels.items():
            act = transfer["receiver_actions"][model][level]
            web, left, right = group["segments"]
            f1 = _strip_actions(c, web, left, c.stiffener_span / 2)
            f2 = _strip_actions(c, web, right, c.stiffener_span / 2)
            sign = 1 if level == "top" else -1
            # Face carregada em ±H/2, plano médio em ±(H+t)/2.
            torque = act["Mz"] + sign * c.stiffener_t / 2 * act["Fx"]
            assert [a + b for a, b in zip(f1, f2)] == pytest.approx(
                [act["Fx"], act["Fy"], 0.0, 0.0, torque], abs=1e-7
            )
            assert f1[2:4] == pytest.approx([-f2[2], -f2[3]])
            assert f1[4] == pytest.approx(f2[4])


def test_rectangular_torsion_against_handbook_and_scale():
    # USAF Stress Analysis Manual, Tabela 1-14, eq. 1-57 (coeficientes arredondados).
    for ratio, alpha in ((1, 0.208), (2, 0.246), (4, 0.282), (10, 0.313)):
        assert _torsion_modulus(ratio, 1) == pytest.approx(ratio * alpha, rel=0.003)
        assert _torsion_modulus(10, 10 * ratio) == pytest.approx(
            _torsion_modulus(ratio, 1) * 1e3
        )


def test_nominal_section_in_bending_and_shear():
    b, t, v, m = 110.0, 9.0, 1.5e4, 1.4e5
    assert _section(b, t, 0, 0, m, 0, 0)["vm"] == pytest.approx(m * 6 / (b * t * t))
    assert _section(b, t, 0, 0, 0, m, 0)["vm"] == pytest.approx(m * 6 / (t * b * b))
    assert _section(b, t, 0, v, 0, 0, 0)["vm"] == pytest.approx(
        sqrt(3) * 1.5 * v / (t * b)
    )


def test_column_cut_includes_loaded_face_offset_once():
    c, _, _ = case(0.0, 0.0)
    seg = {
        "id": "web",
        "length_mm": 120.0,
        "integrated_force_N": [0.0, 15000.0, 0.0],
        "local_couple_Nmm": [0.0, 0.0, 0.0],
    }
    for name, t in (
        ("web", c.support.tw),
        ("flange_negative_z", c.support.tf),
        ("flange_positive_z", c.support.tf),
    ):
        # σmax = F/A + (Ft/2)/(A·t/6) = 4 F/A
        assert _column_cut(c, dict(seg, id=name))["vm"] == pytest.approx(
            4 * 15000 / (120 * t)
        )


def test_no_forces_no_extension_or_residual_capacity_credit():
    rows, notes = assess(*case(0.0, 0.0))
    assert len(rows) == len({r["id"] for r in rows}) == 17
    assert notes
    assert all(r["demand"] == 0 and r["resistance"] > 0 for r in rows)
    rows, notes = assess(*case(10000.0, -2500.0, extension=40.0))
    assert not rows and notes


def test_symmetric_joints_and_linear_scaling():
    all_rows = []
    for factor in (1.0, -2.0):
        rows, _ = assess(*case(factor * 44274, factor * 8049))
        results = {r["id"]: r["demand"] for r in rows}
        for level in ("top", "bottom"):
            prefix = "dc_receiver_" + level
            assert results[prefix + "_flange_negative_z_vm"] == pytest.approx(
                results[prefix + "_flange_positive_z_vm"]
            )
        all_rows.append(results)
    assert all_rows[1] == pytest.approx({k: 2 * v for k, v in all_rows[0].items()})


def test_full_sections_and_reliefs_are_enveloped_for_each_model():
    c, transfer, group = case(27000.0, -19000.0)
    rows, _ = assess(c, transfer, group)
    reported = {r["id"]: r["demand"] for r in rows}
    for levels in transfer["receiver_groups"].values():
        for level, u in levels.items():
            web, _, flange = u["segments"]
            for i in range(101):
                d = c.stiffener_span * i / 200
                width = c.projection - 2 * max(c.corner_clip - d, 0)
                qx, qy, mx, my, t = _strip_actions(c, web, flange, d)
                point = _section(width, c.stiffener_t, 0, hypot(qx, qy), mx, my, t)
                for kind in ("vm", "shear"):
                    assert point[kind] <= reported[f"dc_receiver_{level}_{kind}"] + 1e-8
