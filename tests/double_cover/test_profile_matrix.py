"""Regressões de troca de perfil, resultante mínima e reversão de cortante.

O acesso axial de montagem é um dado sintético de ensaio.
"""

from dataclasses import replace

import pytest
from lro.double_cover import INITIAL_PRESET, evaluate, presets, profiles

PROFILES = profiles()
BASE = presets()[INITIAL_PRESET]


def detail(beam, column, **fields):
    selected = PROFILES[beam]
    return replace(
        BASE,
        beam=selected,
        support=PROFILES[column],
        root_height=float(selected.d),
        fin_t=9.525,
        stiffener_t=fields.pop("stiffener_t", 19.05),
        weld_web=6.0,
        weld_fin_stiffener=6.0,
        weld_stiffener_column=8.0,
        tool_depth=65.0,
        **fields,
    )


def test_profile_change_rechecks_mounting_without_modifying_the_original_detail():
    small = replace(BASE, beam=PROFILES["W 200 x 19,3"])
    assert small.hp == BASE.hp == 220
    assert any(i.severity == "interference" for i in evaluate(small).issues)
    fitted = detail(
        small.beam.name, "HP 200 x 53,0 (H)", n=2, pitch=60.0, edge_v=35.0, edge_x=35.0
    )
    result = evaluate(fitted)
    assert fitted.hp == 130
    assert not any(i.severity in ("interference", "error") for i in result.issues)
    # Resolvida a interferência, o bloco na alma ainda excede a resistência.
    assert any(i.id == "dc_block_beam" for i in result.resistance_failures)
    assert result.conditional_model_failures
    assert result.status == "NÃO ATENDE"


def test_limit_transition_keeps_actual_inputs_and_scales_local_checks():
    joint = detail("W 310 x 32,7", "HP 250 x 85,0 (H)", N=0.0)
    checks = []
    for shear in (44990.0, 45000.0, 45010.0):
        r = evaluate(replace(joint, V=shear))
        assert r.geometry["actual_actions"]["V"] == pytest.approx(shear)
        assert r.geometry["actions"]["V"] == pytest.approx(max(shear, 45000.0))
        checks.append({row.id: row.ratio for row in r.checks})
    below, limit, above = checks
    assert below == pytest.approx(limit)
    for key in ("dc_receiver_top_vm", "dc_receiver_bottom_vm"):
        assert above[key] == pytest.approx(limit[key] * 45010 / 45000)
    assert not any(key.startswith("dc_rot_") for key in above)


def test_large_beam_shear_reversal_swaps_the_governing_horizontal():
    c = detail(
        "W 460 x 74,0",
        "HP 310x125,0 (H)",
        n=4,
        pitch=80.0,
        stiffener_t=25.4,
        V=80000.0,
        N=-25000.0,
    )
    upward, downward = evaluate(c), evaluate(replace(c, V=-c.V))
    assert upward.governing.id == "dc_receiver_bottom_vm"
    assert downward.governing.id == "dc_receiver_top_vm"
    assert upward.governing.ratio == pytest.approx(downward.governing.ratio)
    assert upward.governing.ratio < 1
    assert upward.local_scope_issues and downward.local_scope_issues
    overload = evaluate(replace(c, V=350000.0, N=-100000.0))
    assert overload.resistance_failures and overload.governing.ratio > 1
