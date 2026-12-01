"""Independent displacement traces and weak moment balance in the fixed-base study."""

from itertools import permutations

import numpy as np
import pytest

from tools.base_cfe.boundary_transfer import boundary_values, surface_values
from tools.base_cfe.cut_boundary_profile import stress_at
from tools.base_cfe.forces import EDGES
from tools.base_cfe.plane_cuts import SectionField
from tools.base_cfe.strip_balance import volume_shear


def quadratic_tet(v):
    return np.array([*v, *[(v[a] + v[b]) / 2 for a, b in EDGES]])


def test_clipped_volume_integrates_linear_stress_inside_six_tets():
    coords = []
    for order in permutations(range(3)):
        corners = np.vstack([np.zeros(3), np.cumsum(np.eye(3)[list(order)], axis=0)])
        if np.linalg.det(corners[1:] - corners[0]) < 0:
            corners[[1, 2]] = corners[[2, 1]]
        coords.append(quadratic_tet(corners))
    xyz = np.array(coords)
    u = np.zeros_like(xyz)
    u[:, :, 0] = xyz[:, :, 2] ** 2
    # E=2, nu=0 gives mu=1. The only nonzero traction on +z is tau_xz=2z.
    field = SectionField(xyz, u, 2.0, 0.0)
    for lo, hi in (
        ([0.0, 0.0, 0.0], [1.0, 1.0, 1.0]),
        ([0.1, 0.2, 0.3], [0.8, 0.6, 0.75]),
    ):
        volume = np.prod(np.subtract(hi, lo))
        np.testing.assert_allclose(
            volume_shear(field, lo, hi), [(lo[2] + hi[2]) * volume, 0, 0], atol=1e-12
        )
    b = np.tile([0.25, 0.25, 0.25], (len(xyz), 1))
    sigma = stress_at(xyz, u, b, 2.0, 0.0)
    np.testing.assert_allclose(sigma[:, 0, 2], 2 * xyz[:, :4, 2].mean(axis=1))


def test_contact_displacements_stay_on_the_correct_solid():
    v = quadratic_tet(np.vstack([np.zeros(3), np.eye(3)]))
    xyz = np.vstack([np.zeros(3), v, v])
    conn = np.arange(1, 21).reshape(2, 10)
    groups = {"PLATE": [1], "GROUT": [2]}
    model = {
        "sets": groups,
        "elements": {str(i + 1): list(row) for i, row in enumerate(conn)},
        "nodes": {str(i): p for i, p in enumerate(xyz)},
    }
    u = {i: p**2 + (10.0 if i > 10 else 0.0) for i, p in enumerate(xyz)}
    ids = np.r_[conn[0], conn[1]]
    transferred, info = boundary_values(model, u, xyz, conn, groups, ids)
    np.testing.assert_allclose(transferred, np.array([u[i] for i in ids]), atol=1e-13)
    assert info["max_shared_trace_difference_mm"] == 0.0


def test_cylindrical_trace_matches_at_the_same_angle_and_height():
    radius = 8.5
    params = np.array(
        [[0.0, 0.0], [0.3, 0.0], [0.0, 2.0], [0.15, 0.0], [0.15, 1.0], [0.0, 1.0]]
    )
    xyz = np.column_stack(
        [radius * np.cos(params[:, 0]), radius * np.sin(params[:, 0]), params[:, 1]]
    )
    values = xyz * np.array([0.001, 0.002, 0.003])
    p = np.array([[radius * np.cos(0.09), radius * np.sin(0.09), 0.4]])
    mapped, shifts = surface_values(xyz[None], values[None], p, np.zeros(2), radius)
    recovered = mapped[0] / np.array([0.001, 0.002, 0.003])
    assert np.arctan2(recovered[1], recovered[0]) == pytest.approx(0.09, abs=1e-10)
    assert recovered[2] == pytest.approx(0.4)
    assert shifts[0] < 1e-3
    with pytest.raises(ValueError, match="Missing"):
        surface_values(xyz[None], values[None], p + [0, 0, 4], np.zeros(2), radius)


def test_local_root_grading_preserves_faces_and_fixed_nodes():
    from itertools import product

    from tools.base_cfe.grade_root import grade_root

    vertices = np.array(list(product((63.0, 67.0), (3.25, 9.25), (22.0, 28.0))))
    points = [np.zeros(3), *vertices, np.array([65.0, 6.7, 24.6])]
    parents = []
    for axis in range(3):
        for end in (0, 1):
            nodes = [i + 1 for i in range(8) if (i >> (2 - axis)) & 1 == end]
            for ids in ([nodes[0], nodes[1], nodes[3]], [nodes[0], nodes[3], nodes[2]]):
                c = [9, *ids]
                v = np.array([points[n] for n in c])
                if np.linalg.det(v[1:] - v[0]) < 0:
                    c[1], c[2] = c[2], c[1]
                parents.append(c)
    mids = {}
    cells = []
    for c in parents:
        row = list(c)
        for a, b in EDGES:
            key = tuple(sorted((c[a], c[b])))
            if key not in mids:
                mids[key] = len(points)
                points.append((points[c[a]] + points[c[b]]) / 2.0)
            row.append(mids[key])
        cells.append(row)
    cells = np.array(cells)
    xyz = np.array(points)
    fixed = list(range(1, 9)) + [v for k, v in mids.items() if 9 not in k]
    window = ["wing", 1, 6.25, 40, 90]
    groups = {"PLATE": list(range(1, 13))}
    result, quality = grade_root(xyz, cells, groups, fixed, {}, window, 0.7)
    np.testing.assert_allclose(result[fixed], xyz[fixed])
    assert np.linalg.norm(result[9, 1:] - [6.25, 25]) < np.linalg.norm(
        xyz[9, 1:] - [6.25, 25]
    )
    assert quality["minimum_relative_jacobian"] > 0
    with pytest.raises(ValueError, match="boundary"):
        grade_root(xyz, cells, groups, [*fixed, 9], {}, window, 0.7)


def test_weighted_equilibrium_on_a_curved_interior_mesh():
    from tools.base_cfe.strip_balance import linearize_control_region, volume_traction

    coords = []
    for order in permutations(range(3)):
        corners = np.vstack([np.zeros(3), np.cumsum(np.eye(3)[list(order)], axis=0)])
        if np.linalg.det(corners[1:] - corners[0]) < 0:
            corners[[1, 2]] = corners[[2, 1]]
        tet = quadratic_tet(corners)
        inner = np.all(tet == 0.5, axis=1)
        tet[inner] += [0.035, -0.03, 0.02]
        coords.append(tet)
    xyz = np.array(coords)
    u = np.zeros_like(xyz)
    u[:, :, 0] = 0.004 * xyz[:, :, 2]
    field = SectionField(xyz, u, 2.0, 0.0)
    low, high = np.array([0.1, 0.2, 0.3]), np.array([0.85, 0.77, 0.83])
    reference = 0.004 * np.prod(high - low)
    checked = linearize_control_region(field, u, (2.0, 0.0), low, high, 2)
    np.testing.assert_allclose(
        volume_shear(checked, low, high), [reference, 0, 0], atol=1e-12
    )
    origin = (low + high) / 2
    flux = 0.0
    for i in range(3):
        bounds = [(j, low[j], high[j]) for j in range(3) if j != i]
        for x, side, sign in ((low[i], "plus", -1), (high[i], "minus", 1)):
            term = checked.cut(i, x, origin, side=side, bounds=bounds)
            flux += sign * term["z_first_traction_Nmm"][0]
    assert flux == pytest.approx(reference, abs=1e-12)
    np.testing.assert_allclose(
        volume_traction(checked, low, high, 0, np.prod(high - low)),
        [0, 0, reference],
        atol=1e-12,
    )
    top = checked.cut(
        2,
        high[2],
        low,
        side="minus",
        bounds=[(0, low[0], high[0]), (1, low[1], high[1])],
        first_axis=0,
    )
    weighted = 0.004 * (high[0] - low[0]) ** 2 * (high[1] - low[1]) / 2
    np.testing.assert_allclose(top["first_traction_Nmm"], [weighted, 0, 0], atol=1e-12)


def test_nested_constraints_preserve_quadratic_trace_and_virtual_work():
    from tools.base_cfe.section_patch import flatten_constraints

    # Lagrange traces with corner, midside and corner DOFs at x=0, .5 and 1.
    def weights(x):
        return [(1 - x) * (1 - 2 * x), 4 * x * (1 - x), x * (2 * x - 1)]

    eq = {
        4: dict(zip((1, 2, 3), weights(0.25))),
        5: dict(zip((1, 4, 2), weights(0.25))),
    }
    condensed = flatten_constraints(eq)
    np.testing.assert_allclose([condensed[5][i] for i in (1, 2, 3)], weights(0.125))
    field = np.array([1.0, 3.0, 7.0])
    u5 = np.dot([condensed[5][i] for i in (1, 2, 3)], field)
    assert 2.5 * u5 == pytest.approx(np.dot(2.5 * np.array(weights(0.125)), field))
    with pytest.raises(ValueError, match="Cyclic"):
        flatten_constraints({1: {2: 1.0}, 2: {1: 1.0}})


def test_control_volumes_recover_twist_on_both_axes_and_sides(monkeypatch):
    from tools.base_cfe import plate_control

    coords = []
    elements = {}
    plate = []
    for order in permutations(range(3)):
        v = np.vstack([np.zeros(3), np.cumsum(np.eye(3)[list(order)], axis=0)])
        v = v * [30.0, 33.0, 25.0] + [35.0, 3.0, 0.0]
        if np.linalg.det(v[1:] - v[0]) < 0:
            v[[1, 2]] = v[[2, 1]]
        row = list(range(len(coords) + 1, len(coords) + 11))
        coords.extend(quadratic_tet(v))
        eid = len(plate) + 1
        elements[str(eid)] = row
        plate.append(eid)
    dummy = quadratic_tet(np.vstack([np.zeros(3), np.eye(3)])) + [0, 0, 50]
    elements["7"] = list(range(len(coords) + 1, len(coords) + 11))
    coords.extend(dummy)
    coords = np.array(coords)
    sets = {n: [7] for n in ("FLANGE1", "FLANGE2", "WEB", "NA1", "NA2", "NM2", "NM4")}
    sets["PLATE"] = plate
    model = {
        "nodes": {str(i): v for i, v in enumerate(coords, 1)},
        "elements": elements,
        "sets": sets,
        "input": {
            "local": {
                "plate_length": 180,
                "plate_width": 140,
                "steel_E": 2.0,
                "steel_nu": 0.0,
            },
            "base": {"connection": {"tp": 25.0}},
        },
        "assembly": {"washer_friction": 0.0},
        "symmetry_y": True,
        "solid_rib_fillets": {"leg_mm": 6.0},
        "contact_pairs": [
            {"slave": n + "_PLATE"} for n in ("NA1", "NA2", "NM2", "NM4")
        ],
    }
    x, y, z = coords.T
    u = 0.001 * np.column_stack([y * (z - 12.5), x * (z - 12.5), -x * y])
    monkeypatch.setattr(
        plate_control,
        "verified_run",
        lambda _: (
            {"contact_method": "penalty", "output_sha256": {"frd": "test"}},
            model,
        ),
    )
    monkeypatch.setattr(
        plate_control, "frd_nodal", lambda *_: {i: v for i, v in enumerate(u, 1)}
    )
    monkeypatch.setattr(
        plate_control,
        "plate_windows",
        lambda *_: [("x", 0, 40.0, 6.25, 30.0), ("y", 1, 10.0, 40.0, 60.0)],
    )
    from pathlib import Path

    results = plate_control.control(Path("."), 1.0)
    for row in results["windows"].values():
        for side in row["sides"].values():
            for k in ("Mnn_Mnt_direct", "Mnn_Mnt_equilibrium"):
                np.testing.assert_allclose(
                    side[k], [0.0, 0.002 * 25**3 / 12], atol=1e-12
                )


def test_symmetry_work_uses_only_unshared_rib_reactions():
    from tools.base_cfe.strip_balance import symmetry_work

    x = np.array([0.0, 40.0, 41.0, 42.0, 44.0, 48.0, 49.0, 50.0, 52.0, 55.0, 60.0])
    xyz = np.column_stack([x, np.zeros_like(x), np.ones_like(x) * 25])
    forces = {i: np.array([0.0, float(i), 0.0]) for i in range(1, 11)}
    groups = {"NA2": np.arange(1, 11).reshape(1, 10)}
    work = symmetry_work(groups, xyz, forces, "NA2", 1)
    for length, load in work.items():
        expected = sum(
            forces[n][1] * min(1.0, (x[n] - 40.0) / float(length)) for n in forces
        )
        assert load == pytest.approx(expected)
    groups["PLATE"] = np.array([[1, 11, 12, 13, 14, 15, 16, 17, 18, 19]])
    with pytest.raises(ValueError, match="shares"):
        symmetry_work(groups, xyz, forces, "NA2", 1)


def test_cylinder_edge_support_must_belong_to_one_physical_parent_face():
    from tools.base_cfe.boundary_transfer import cylinder_edge_nodes

    faces = {15.0: [[1, 2, 3, 4, 5, 6], [2, 7, 3, 8, 9, 5]]}
    supports = {1: (2,), 2: (2, 3, 5), 3: (1, 7), 4: (4, 11)}
    assert cylinder_edge_nodes(faces, supports) == {1: 15.0, 2: 15.0}


def test_plate_cut_distinguishes_an_element_face_from_a_cut_through_its_interior():
    from tools.base_cfe.curved_plate_window import with_midpoints
    from tools.base_cfe.plate_control import coplanar_face_count

    cell = with_midpoints(np.array([[[0., 0., 0.], [1., 0., 0.],
                                     [0., 1., 0.], [0., 0., 1.]]]))
    assert coplanar_face_count(cell, ("face", 0, 0., 0., 1.)) == 1
    assert coplanar_face_count(cell, ("interior", 0, .2, 0., 1.)) == 0
    assert coplanar_face_count(cell, ("touch", 0, 0., 1., 2.)) == 0
