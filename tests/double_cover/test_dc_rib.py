"""Regressões independentes de equilíbrio, cortes da nervura e resistência de bloco."""

from dataclasses import replace
from math import isfinite

import pytest
from lro import double_cover as dc
from lro.dc_rib import _edge_cut, assess
from lro.double_cover_transfer import transfer_envelope
from lro.models import STEELS


@pytest.fixture
def rib():
    return dc.presets()[dc.INITIAL_PRESET]


def analysis(rib, v, n):
    group = dc.internal_weld_group(rib, v, n)
    transfer = transfer_envelope(rib, v, n, group)
    rows, notes = assess(rib, transfer, group)
    assert len({row["id"] for row in rows}) == len(rows)
    assert all(
        isfinite(row["demand"])
        and row["demand"] >= 0
        and isfinite(row["resistance"])
        and row["resistance"] > 0
        for row in rows
    )
    return {row["id"]: row for row in rows}, notes


@pytest.mark.parametrize("v,n", [(45000.0, 0.0), (-11000.0, 25000.0), (0.0, -45000.0)])
def test_three_edge_lower_cut_reaches_both_end_joints_and_jumps(rib, v, n):
    group = dc.internal_weld_group(rib, v, n)
    edges = {e["id"]: e for e in group["segments"]}
    beam = next(
        m["beam"]
        for m in transfer_envelope(rib, v, n, group)["models"]
        if m["id"] == "beam_eb"
    )
    for name, sign in (("top", -1), ("bottom", 1)):
        result = _edge_cut(beam, edges, -sign * rib.root_height / 2, "below")
        for field, key in (
            ("N", "integrated_Fy_N"),
            ("Q", "integrated_Fx_N"),
            ("M", "local_couple_Nmm"),
        ):
            assert result[field] == pytest.approx(sign * edges[name][key], abs=1e-7)
    for load in beam["loads"]:
        minus = _edge_cut(beam, edges, load["y"], "below")
        plus = _edge_cut(beam, edges, load["y"], "above")
        assert plus["N"] - minus["N"] == pytest.approx(-v / rib.n, abs=1e-7)
        assert plus["Q"] - minus["Q"] == pytest.approx(-load["Fx"], abs=1e-7)
        assert plus["M"] - minus["M"] == pytest.approx(
            -(rib.fin_group_x - rib.projection / 2) * v / rib.n, abs=1e-7
        )


def test_pure_axial_block_uses_only_outward_force_and_net_pitch(rib):
    c = replace(rib, n=2)
    tension, notes = analysis(c, 0.0, 42000.0)
    compression, _ = analysis(c, 0.0, -42000.0)
    steel = STEELS[c.fin_steel]
    cap = (
        (
            0.6 * min(steel.fy * 2 * c.edge_x, steel.fu * (2 * c.edge_x - c.dh_net))
            + 0.5 * steel.fu * (c.pitch - c.dh_net)
        )
        * c.fin_t
        / 1.35
    )
    assert tension["dc_rib_block"]["resistance"] == pytest.approx(cap)
    assert tension["dc_rib_block"]["demand"] == pytest.approx(42000.0)
    assert compression["dc_rib_block"]["demand"] == 0.0
    assert any("estabilidade" in note for note in notes)


def test_preset_records_actual_sections_and_reference_capacities(rib):
    rows, _ = analysis(rib, 44274.146, 8049.845)
    assert rows["dc_rib_gross"]["demand"] == pytest.approx(80.224, abs=0.001)
    assert "furo 1 abaixo" in rows["dc_rib_net_hole"]["substitution"]
    assert "entre os furos 1 e 2" in rows["dc_rib_net_inner"]["substitution"]
    assert "horizontal inferior" in rows["dc_rib_net_end"]["substitution"]
    assert "0,2" in rows["dc_rib_stability"]["equation"]
    assert rows["dc_rib_shear"]["resistance"] == pytest.approx(
        0.6 * 250 * rib.projection * rib.fin_t / 1.1
    )
    assert (
        rows["dc_rib_ligament_free"]["demand"]
        >= rows["dc_rib_net_hole"]["demand"] - 1.0e-6
    )


def test_mirrored_shear_reflects_ligament_and_preserves_ratios(rib):
    positive, _ = analysis(rib, 45000.0, 30000.0)
    negative, _ = analysis(rib, -45000.0, 30000.0)
    for key in positive:
        assert positive[key]["demand"] == pytest.approx(
            negative[key]["demand"], abs=1e-7
        )
        assert positive[key]["resistance"] == pytest.approx(
            negative[key]["resistance"], abs=1e-7
        )


def test_no_load_and_geometric_limits(rib):
    rows, _ = analysis(rib, 0.0, 0.0)
    assert all(row["demand"] == 0.0 for row in rows.values())
    for c in (
        replace(rib, extension=1.0),
        replace(rib, pitch=rib.dh_net),
        replace(rib, edge_x=rib.dh_net / 2),
    ):
        rows, notes = assess(c, {"status": "calculated_conditional"}, {})
        assert not rows and notes
