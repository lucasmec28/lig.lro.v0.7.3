"""High-order submodel geometry and hanging trace interpolation."""

import numpy as np
import pytest

from tools.base_cfe.section_patch import (
    reference_children,
    template,
    transition_equations,
)


@pytest.mark.parametrize("level", [0, 1, 2])
def test_red_subdivision_is_positive_and_exact_for_quadratic_fields(level):
    sub = reference_children(level)
    volumes = np.linalg.det(np.array(sub)[:, 1:, 1:] - np.array(sub)[:, :1, 1:])
    assert len(sub) == 8**level
    assert np.all(volumes > 0) and volumes.sum() == pytest.approx(1.0)
    from tools.base_cfe.section_patch import TETRA

    w, coeff, _, bary = template(level, 2 ** (2 * (level + 1)))
    for powers in ((0, 0), (0, 1), (2, 3)):
        i, j = powers
        np.testing.assert_allclose(
            w @ (TETRA[:, i] * TETRA[:, j]), bary[:, i] * bary[:, j], atol=1e-12
        )
    assert np.array_equal(coeff.sum(axis=1), np.full(len(w), 2 ** (2 * (level + 1))))


def test_hanging_constraints_preserve_quadratic_face_and_survive_reversed_orientation():
    corners = np.eye(3)
    pairs = [(0, 1), (1, 2), (2, 0)]

    def six(v):
        return np.array([*v, *[(v[i] + v[j]) / 2 for i, j in pairs]])

    coarse = six(corners)
    by_coord = {tuple(pt): i for i, pt in enumerate(coarse, 1)}

    def facet(v):
        points = six(v)
        ids = [by_coord.setdefault(tuple(p), len(by_coord) + 1) for p in points]
        return ids, points

    c = facet(corners[[1, 0, 2]])
    fine = [
        facet(coarse[list(ids)]) for ids in ((0, 3, 5), (3, 1, 4), (5, 4, 2), (3, 4, 5))
    ]
    equations = transition_equations({"face": [(1, fine), (0, [c])]})
    by_id = {i: np.array(pt) for pt, i in by_coord.items()}
    assert len(equations) == 9
    for n, masters in equations.items():
        w = np.array(list(masters.values()))
        pts = np.array([by_id[i] for i in masters])
        np.testing.assert_allclose(w @ pts, by_id[n])
        np.testing.assert_allclose(
            w @ (pts[:, 0] * pts[:, 1]), by_id[n][0] * by_id[n][1]
        )


def test_virtual_work_transfers_hanging_reactions_to_supported_masters():
    from tools.base_cfe.section_patch import condensed_reactions

    forces = np.array(
        [[0.0, 0.0, 0.0], [0.0, 3.0, 4.0], [6.0, 7.0, 8.0], [2.0, 4.0, 6.0]]
    )
    # DOF y at node 3 has a symmetry constraint and no hanging equation.
    out = condensed_reactions(forces, {3: {1: 0.25, 2: 0.75}}, [1], {3})
    np.testing.assert_allclose(out[1], [0.5, 3.0, 5.5])
    np.testing.assert_allclose(out[3], [0.0, 4.0, 0.0])
    np.testing.assert_allclose(out[2], 0.0)


def test_parent_mapping_recovers_quadratic_displacement_and_rejects_an_outside_point():
    from tools.base_cfe.cjp_tip import interpolate
    from tools.base_cfe.section_patch import TETRA

    xyz = TETRA[:, 1:]

    def displacement(p):
        x, y, z = p.T
        return np.column_stack((x * y + z**2, y * x + 2 * z, x * x - z * y))

    points = np.array([[0.2, 0.1, 0.4], [0.0, 0.3, 0.7]])
    actual = interpolate(xyz[None], displacement(xyz)[None], points)
    np.testing.assert_allclose(actual, displacement(points), atol=1e-12)
    with pytest.raises(ValueError, match="outside"):
        interpolate(xyz[None], displacement(xyz)[None], [[0.5, 0.5, 0.5]])


@pytest.mark.parametrize("outward", [-1, 1])
def test_free_tip_uses_common_origin_and_outward_normal(outward):
    from tools.base_cfe.lateral_cjp import upper_end

    forces = np.array([1.0, 2.0, 3.0])
    moments = np.array([4.0, 5.0, 6.0])

    class Field:
        def __init__(self, direction):
            self.direction = direction

        def cut(self, axis, level, origin, *, side, bounds=()):
            np.testing.assert_allclose(origin, [35.0, 30.0, 64.5])
            factor = 1 if axis == 1 else -outward
            if axis == 1:
                assert (side == "plus") == (outward * self.direction > 0)
                assert bounds == [(0, 30.0, 40.0), (2, 64.0, 65.0)]
            return dict(
                area_mm2=10.0 if axis == 1 else 262.5,
                force_N=list(factor * forces),
                moment_Nmm=list(factor * moments),
            )

    out = upper_end(Field(1), Field(-1), 35.0, 30.0, 65.0, 10.0, outward)
    for side in ("minus", "plus"):
        np.testing.assert_allclose(out["horizontal_cut"][side]["force_N"], forces)
        np.testing.assert_allclose(out["horizontal_cut"][side]["moment_Nmm"], moments)


def test_extended_window_requires_a_matching_physical_boundary():
    from tools.base_cfe.section_patch import window_box

    outer = {"window":5, "margin_mm":12., "bounds_mm":[[28,18,-12],[52,82,37]]}
    data = {"section_box":outer}
    assert window_box(data,5,12,12) == outer
    assert window_box(data,5,7,7) is None
    for window, radius, height in [(3,12,12),(5,10,10),(5,12,11)]:
        with pytest.raises(ValueError,match="physical box"):
            window_box(data,window,radius,height)
