"""Manufactured elasticity fields on continuous, face-conforming C3D10 plate blocks."""

from itertools import permutations

import numpy as np
import pytest

from tools.base_cfe.forces import EDGES
from tools.base_cfe.plate_nodal import section, planar_window_faces


def plate_blocks(with_upper=False):
    points = [(99.0, 99.0, 99.0)]
    tags = {}
    groups = {}
    for name, zs in [("PLATE", [0, 1]), ("WEB", [2] if with_upper else [])]:
        conn = []
        for z in zs:
            for x in (-1, 0):
                for y in (0, 1, 2):
                    origin = np.array([x, y, z], float)
                    for axes in permutations(range(3)):
                        basis = np.eye(3)[list(axes)]
                        corners = origin + np.vstack(
                            (np.zeros(3), np.cumsum(basis, axis=0))
                        )
                        if np.linalg.det(corners[1:] - corners[0]) < 0:
                            corners[[1, 2]] = corners[[2, 1]]
                        nodes = np.vstack(
                            (corners, corners[np.array(EDGES)].mean(axis=1))
                        )
                        row = []
                        for v in nodes:
                            key = tuple(v)
                            if key not in tags:
                                tags[key] = len(points)
                                points.append(key)
                            row.append(tags[key])
                        conn.append(row)
        if conn:
            groups[name] = np.array(conn)
    return np.array(points), groups


@pytest.mark.parametrize("upper", [False, True])
def test_independent_nodal_actions_match_elastic_solution_including_perimeter(upper):
    xyz, groups = plate_blocks(upper)
    x, y, z = xyz.T
    E, a, b, T = 200.0, 0.03, -0.01, 7.0 if upper else 0.0
    u = np.column_stack(
        (
            a * (z - 1) * x + b * (z - 1) * y + T / E * (z * z - x * x / 2),
            b * (z - 1) * x,
            -a * x * x / 2 - b * x * y,
        )
    )
    r = section(
        xyz, u, groups, (E, 0.0), ("middle", 0, 0.0, 1.0, 2.0), 2.0, symmetric=False
    )
    exact = E * np.array([a, b]) * 2**3 / 12
    assert r["area_mm2"] == pytest.approx(2.0)
    for side in r["sides"].values():
        for key in (
            "direct_Mnn_Mnt",
            "weak_traction_Mnn_Mnt",
            "weak_balanced_Mnn_Mnt",
            "weak_interior_Mnn_Mnt",
            "weak_equal_facets_Mnn_Mnt",
        ):
            np.testing.assert_allclose(side[key], exact, atol=2e-12)
    for key in ("area", "uniform"):
        np.testing.assert_allclose(r["equilibrated"]["Mnn_Mnt"][key], exact, atol=2e-12)
        assert r["equilibrated"]["closure"][key]["max_node_residual_N"] < 1e-11


def test_same_geometry_with_duplicated_trace_nodes_is_rejected():
    xyz, groups = plate_blocks()
    c = groups["PLATE"].copy()
    right = xyz[c[:, :4], 0].mean(axis=1) > 0
    c[right] += len(xyz)
    with pytest.raises(ValueError, match="share the same six"):
        planar_window_faces(np.vstack((xyz, xyz)), c, ("split", 0, 0.0, 1.0, 2.0), 2.0)


def test_bare_strip_balance_recovers_the_signed_moments_and_rejects_bonded_top():
    from tools.base_cfe.plate_band import balance, bonded_triangles
    from tools.base_cfe.plane_cuts import SectionField

    xyz, groups = plate_blocks(with_upper=True)
    x, y, z = xyz.T
    E, a, b = 200.0, 0.03, -0.01
    u = np.column_stack((a * (z - 1) * x, np.zeros_like(y), -a * x * x / 2))
    ids = groups["PLATE"]
    field = SectionField(xyz[ids], u[ids], E, 0.0)
    pts = field.xyz[:, :4]
    # This piecewise-affine stress has zero divergence, continuous traction
    # at z=1 and a traction-free edge at y=3. Its twist at x=0 is E*b.
    k = E * b * np.sign(pts[:, :, 2].mean(axis=1) - 1)[:, None]
    field.stress[:, :, 0, 0] += k * pts[:, :, 0]
    field.stress[:, :, 0, 1] = field.stress[:, :, 1, 0] = k * (3 - pts[:, :, 1])
    w = ("edge", 0, 0.0, 1.0, 3.0)
    true_top = list(bonded_triangles(xyz, groups, 2.0))
    for sign in (-1, 1):
        for val in balance(field, [], w, 2.0, 3.0, sign, 0.75)["Mnn_Mnt"].values():
            np.testing.assert_allclose(val, [E * a * 2**3 / 12, E * b], atol=1e-12)
        with pytest.raises(ValueError, match="Bonded steel"):
            balance(field, true_top, w, 2.0, 3.0, sign, 0.75)


def test_cjp_unit_length_recovers_uniform_stress_for_a_strip_crossing_faces():
    from tools.base_cfe.cjp_nodal import recover

    xyz, groups = plate_blocks()
    u = np.zeros_like(xyz)
    u[:, 1] = -0.02 * xyz[:, 1]
    result = recover(
        xyz,
        u,
        groups["PLATE"],
        (200.0, 0.0),
        [],
        [0.0, 1.0, 1.6],
        0.8,
        1.6,
        widths=(0.0, 0.2, 0.6),
    )
    for sides in result["traces"].values():
        for row in sides.values():
            np.testing.assert_allclose(row["force_N"], [0, -6.4, 0], atol=1e-12)
            assert row["shear_N_per_mm"] == pytest.approx(0.0, abs=1e-12)


def test_shank_trace_requires_complete_quadratic_faces():
    from tools.base_cfe.anchor_nodal import rod_trace
    from test_base_cfe_rod_cut import prism

    upper = prism(curved=True)
    lower = upper.copy()
    lower[:, :, 2] -= 2.0
    rows = np.concatenate([lower, upper])
    xyz, idx = np.unique(np.round(rows.reshape(-1, 3), 12), axis=0, return_inverse=True)
    conn = idx.reshape(-1, 10)
    mask, nodes, area, count = rod_trace(xyz, conn, 1.0, np.array([0.0, 0.0]))
    assert sum(mask) == len(upper) and count == 12 and len(nodes) > count
    assert area == pytest.approx(np.pi, rel=1e-3)
    bad = conn.copy()
    bad[mask] += len(xyz)
    with pytest.raises(ValueError, match="Disconnected"):
        rod_trace(np.vstack((xyz, xyz)), bad, 1.0, np.array([0.0, 0.0]))
