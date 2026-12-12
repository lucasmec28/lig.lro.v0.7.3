"""Independent geometric checks for the nominal mid-gap rotation."""

from dataclasses import replace
from math import atan, cos, pi, sin

import pytest
from lro.dc_rotation import assess
from lro.double_cover import INITIAL_PRESET, presets


@pytest.fixture
def connection():
    return presets()[INITIAL_PRESET]


def test_existing_project_has_no_assumed_rotation(connection):
    rows, notes = assess(connection, 0)
    assert rows == []
    assert any("6.1.2.3" in note for note in notes)
    assert any("Giro relativo" in note for note in notes)
    assert not assess(replace(connection, extension=80), 5)[0]


def test_classification_and_required_rotation_are_independent(connection):
    rows, notes = assess(connection, 5, stiffness_ratio=0.5, capacity_mrad=5)
    checks = {r["id"]: r for r in rows}
    assert not notes
    assert len(checks) == len(rows)
    assert checks["dc_rot_stiffness"]["resistance"] == 0.5
    assert checks["dc_rot_capacity"]["demand"] == checks["dc_rot_capacity"]["resistance"] == 5
    _, notes = assess(connection, 5, stiffness_ratio=0.501, capacity_mrad=4.99)
    assert any("Rigidez acima" in note for note in notes)
    assert any("supera a capacidade" in note for note in notes)
    rows, notes = assess(connection, 5, stiffness_ratio=0.3)
    assert any("Capacidade de rotação" in note for note in notes)
    assert not any(r["id"] == "dc_rot_capacity" for r in rows)


def test_corner_touches_front_at_the_reported_angle(connection):
    c = connection
    angle = 2 * atan(c.gap / c.beam.d)
    rows, _ = assess(c, 10)
    limit = next(r["resistance"] for r in rows if r["id"] == "dc_rot_gap")
    assert limit == pytest.approx(1000 * angle)
    assert c.pin_x + (c.gap / 2) * cos(angle) - c.beam.d / 2 * sin(angle) == pytest.approx(c.projection)
    assert not any("alcança o plano" in s for s in assess(c, limit - 0.1)[1])
    assert any("alcança o plano" in s for s in assess(c, limit)[1])


def test_cover_sweep_compared_with_rotating_four_corners(connection):
    c = connection
    theta = 0.012
    points = [(x * c.cover_length / 2, y * c.hp / 2) for x in (-1, 1) for y in (-1, 1)]
    corners = [
        (x * cos(phi) - y * sin(phi), x * sin(phi) + y * cos(phi))
        for x, y in points
        for phi in (-theta / 2, theta / 2)
    ]
    rows, _ = assess(c, theta * 1000)
    checks = {r["id"]: r for r in rows}
    assert checks["dc_rot_cover_web"]["demand"] == pytest.approx(
        max(abs(x) for x, y in corners) - c.cover_length / 2
    )
    for name in ("horizontal", "beam"):
        assert checks["dc_rot_cover_" + name]["demand"] == pytest.approx(
            max(abs(y) for x, y in corners) - c.hp / 2
        )


def test_round_holes_are_only_a_geometric_indicator(connection):
    c = connection
    # Standard nominal diameters are kept separate from net-section deductions.
    for drilled in (False, True):
        detail = replace(c, drilled=drilled)
        rows, notes = assess(detail, 42, stiffness_ratio=0.3, capacity_mrad=50)
        assert all(r["demand"] < r["resistance"] for r in rows)
        assert any("folga se esgota" in note for note in notes)
        assert not any("folga se esgota" in note for note in assess(detail, 20)[1])


def test_unavailable_or_invalid_sweep_never_produces_a_nonpositive_denominator(connection):
    c = replace(connection, root_height=connection.hp + 2 * connection.weld_fin_stiffener)
    rows, notes = assess(c, 10)
    assert any("Sem folga inicial" in note for note in notes)
    assert all(r["resistance"] > 0 for r in rows)
    rows, notes = assess(c, 1000 * pi)
    assert not rows and any("90°" in note for note in notes)


@pytest.mark.parametrize("bad", [-1, float("nan"), float("inf"), True])
def test_invalid_external_rotations(connection, bad):
    with pytest.raises(ValueError):
        assess(connection, bad)
    with pytest.raises(ValueError):
        assess(connection, 10, stiffness_ratio=bad)
    with pytest.raises(ValueError):
        assess(connection, 10, capacity_mrad=bad)
