"""Map displacement from the same physical solid, keeping contacting sides separate."""

import numpy as np

from .rod_cut import SolidInterpolator, shape
from .deck import TET_FACES
from .forces import EDGES


def cylinder_faces(model, group, anchor_id="A4"):
    """Parent facets of the shank, holes and equivalent circular nuts at this anchor."""
    anchor = next(a for a in model["preparation"]["anchors"] if a["id"] == anchor_id)
    center = np.array([anchor["x"], anchor["y"]])
    rod = anchor["pitch_diameter"] / 2
    nut = model["assembly"]["lower_nut_diameter"] / 2
    radii = {
        anchor_id: [rod],
        "PLATE": [rod],
        anchor_id + "_LOWER_NUT": [rod, nut],
        "GROUT": [rod, nut],
    }
    if group in (anchor_id + "_WASHER", anchor_id + "_NUT"):
        hole = model["assembly"]["washer_hole"] / 2
        outer = np.sqrt(model["assembly"]["nut_bearing_area"] / np.pi + hole**2)
        radii[anchor_id + "_NUT"] = [rod, outer]
        radii[anchor_id + "_WASHER"] = [hole]
    if group not in radii:
        return {}
    cells = np.array([model["elements"][str(i)] for i in model["sets"][group]])
    ids = np.unique(cells)
    coord = np.zeros((int(ids.max()) + 1, 3))
    coord[ids] = [model["nodes"][str(n)] for n in ids]
    radial = np.linalg.norm(coord[:, :2] - center, axis=1)
    out = {}
    for radius in radii[group]:
        parts = []
        for corner in TET_FACES:
            edges = [
                4 + next(i for i, e in enumerate(EDGES) if set(e) == {a, b})
                for a, b in zip(corner, (corner[1], corner[2], corner[0]))
            ]
            f = cells[:, [*corner, *edges]]
            take = (np.max(abs(radial[f[:, :3]] - radius), axis=1) < 1e-6) & (
                np.ptp(coord[f[:, :3], 2], axis=1) > 1e-6
            )
            parts.extend(f[take])
        if parts:
            faces = np.array(parts)
            _, index, count = np.unique(
                np.sort(faces[:, :3], axis=1),
                axis=0,
                return_index=True,
                return_counts=True,
            )
            out[radius] = faces[index[count == 1]]
    return out


def surface_values(xyz, displacements, pts, center, radius):
    """Match the material trace at equal elevation and azimuth on each quadratic mesh."""
    output = []
    shifts = []
    # Physical cut traces have quadratic triangular shape functions. Bounding boxes
    # of the Bernstein controls contain the entire surface, including curved edges.
    controls = 2 * xyz[:, 3:] - (xyz[:, :3] + np.roll(xyz[:, :3], -1, axis=1)) / 2
    hull = np.concatenate((xyz[:, :3], controls), axis=1)
    zl = hull[:, :, 2].min(axis=1) - 1e-8
    zh = hull[:, :, 2].max(axis=1) + 1e-8
    xy = hull[:, :, :2] - center
    deriv = np.array([[-1.0, -1.0], [1.0, 0.0], [0.0, 1.0]])
    for pt in pts:
        radial = pt[:2] - center
        radial /= np.linalg.norm(radial)
        tangent = np.array([-radial[1], radial[0]])
        # The opposite side of the cylinder lies on the same infinite radial plane.
        cross = xy @ tangent
        candidates = np.flatnonzero(
            (zl <= pt[2])
            & (zh >= pt[2])
            & (cross.min(axis=1) <= 1e-8)
            & (cross.max(axis=1) >= -1e-8)
            & ((xy @ radial).min(axis=1) > 0)
        )
        matches = []
        for i in candidates:
            plane = np.column_stack(
                ((xyz[i, :, :2] - center) @ tangent, xyz[i, :, 2] - pt[2])
            )
            jac = (plane[1:3] - plane[0]).T
            if abs(np.linalg.det(jac)) < 1e-14:
                continue
            natural = np.linalg.solve(jac, -plane[0])
            for _ in range(12):
                lam = np.r_[1 - natural.sum(), natural]
                next_lam = np.roll(lam, -1)
                w = np.r_[lam * (2 * lam - 1), 4 * lam * next_lam]
                error = w @ plane
                if np.max(abs(error)) < 1e-10:
                    break
                grad = np.vstack(
                    [
                        (4 * lam[:, None] - 1) * deriv,
                        4
                        * (
                            lam[:, None] * np.roll(deriv, -1, axis=0)
                            + next_lam[:, None] * deriv
                        ),
                    ]
                )
                natural -= np.linalg.solve(plane.T @ grad, error)
            if lam.min() >= -1e-8 and np.max(abs(error)) < 1e-9:
                matches.append((w @ displacements[i], w @ xyz[i]))
        if not matches or any(
            not np.allclose(a[0], matches[0][0], rtol=0, atol=1e-8) for a in matches
        ):
            raise ValueError(
                "Missing or discontinuous source cylinder trace at " + str(pt)
            )
        val, source = matches[0]
        # A different nominal cylinder or a sign reversal is a geometry error.
        if abs(np.linalg.norm(source[:2] - center) - radius) > 0.005 * radius:
            raise ValueError(
                "Excessive departure of source face from the specified cylinder"
            )
        output.append(val)
        shifts.append(np.linalg.norm(source - pt))
    return np.array(output), shifts


def cylinder_edge_nodes(faces, supports):
    """Identify a cut node whose complete interpolation support lies on one parent face."""
    incident = {}
    for radius, triangles in faces.items():
        for index, triangle in enumerate(triangles):
            for node in triangle:
                incident.setdefault(node, set()).add((radius, index))
    result = {}
    for node, support in supports.items():
        common = set.intersection(*(incident.get(n, set()) for n in support))
        radii = {radius for radius, _ in common}
        if len(radii) > 1:
            raise ValueError("Shared interpolation support on different cylinder radii")
        if radii:
            result[node] = radii.pop()
    return result


def boundary_values(
    model, displacements, coordinates, cells, groups, prescribed, radial_nodes=None
):
    ids = np.asarray(prescribed)
    values = np.full((len(coordinates), 3), np.nan)
    counts = {}
    mismatch = 0.0
    radial_adjustments = []
    for group, elems in groups.items():
        nodes = np.intersect1d(ids, np.unique(cells[np.asarray(elems) - 1]))
        if not len(nodes):
            continue
        points = coordinates[nodes]
        conn = np.array([model["elements"][str(i)] for i in model["sets"][group]])
        xyz = np.array([[model["nodes"][str(i)] for i in row] for row in conn])
        u = np.array([[displacements[i] for i in row] for row in conn])
        field = SolidInterpolator(xyz, u, points.min(axis=0), points.max(axis=0))
        curved = (radial_nodes or {}).get(group, {})
        # Earlier callers identified one radius per node for the default A4.
        curved = {
            n: k if isinstance(k, tuple) else ("A4", k) for n, k in curved.items()
        }
        surfaces = {}
        if curved:
            requested = {key[0] for key in curved.values()}
            for anchor in model["preparation"]["anchors"]:
                aid = anchor["id"]
                if aid not in requested:
                    continue
                for radius, faces in cylinder_faces(model, group, aid).items():
                    surfaces[aid, radius] = (
                        np.array(
                            [[model["nodes"][str(n)] for n in row] for row in faces]
                        ),
                        np.array([[displacements[n] for n in row] for row in faces]),
                        np.array([anchor["x"], anchor["y"]]),
                    )
        for chunk in np.array_split(nodes, 1 + len(nodes) // 64):
            part = np.empty((len(chunk), 3))
            keys = [curved.get(n) for n in chunk]
            plain = np.array([key is None for key in keys], dtype=bool)
            if np.any(plain):
                element, natural = field.locate(coordinates[chunk[plain]])
                if np.any(element < 0):
                    raise ValueError(
                        f"Boundary point outside its source solid {group}: {coordinates[chunk[plain][element < 0][0]]}"
                    )
                w, _ = shape(natural)
                part[plain] = np.einsum("ij,ijk->ik", w, field.u[element])
            for key in set(keys) - {None}:
                active = np.array([k == key for k in keys])
                if key not in surfaces:
                    raise ValueError("Missing cylindrical contact surface in " + group)
                coord, disps, center = surfaces[key]
                part[active], shifts = surface_values(
                    coord, disps, coordinates[chunk[active]], center, key[1]
                )
                radial_adjustments.extend(shifts)
            overlap = np.isfinite(values[chunk, 0])
            if np.any(overlap):
                mismatch = max(
                    mismatch,
                    float(np.max(np.abs(values[chunk[overlap]] - part[overlap]))),
                )
            values[chunk] = part
        counts[group] = len(nodes)
    if not np.isfinite(values[ids]).all() or mismatch > 2e-7:
        raise ValueError("Incomplete or incompatible physical displacement traces")
    return values[ids], dict(
        nodes_by_solid=counts,
        max_shared_trace_difference_mm=mismatch,
        cylindrical_trace_matches=len(radial_adjustments),
        max_radial_projection_mm=max(radial_adjustments, default=0.0),
    )
