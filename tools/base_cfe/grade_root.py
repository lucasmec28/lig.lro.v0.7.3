"""Concentrate a straight-element strip near the R06 rib/plate junction."""

import numpy as np
from .forces import EDGES
from .deck import TET_FACES


def grade_root(xyz, cells, groups, spc, equations, limits, strength):
    """Preserve material surfaces, contact planes, all imposed and hanging traces."""
    _, axis, y, x0, x1 = limits
    if (
        axis != 1
        or y != 6.25
        or (x0, x1) not in ((40, 90), (-90, -40))
        or not 0 < strength <= 0.9
    ):
        raise ValueError("Grading is limited to the two R06 web-rib roots")
    center = np.array([y, 25.0])
    support_radius = 2.0
    edges = np.array(EDGES)
    corners = np.unique(cells[:, :4])
    v = xyz[corners]
    yz = v[:, 1:] - center
    r = np.linalg.norm(yz, axis=1)
    # Leave the flange junction and the inclined free end outside the mapped zone.
    end_weight = np.clip(
        np.minimum(np.abs(v[:, 0]) - 42.0, 87.0 - np.abs(v[:, 0])) / 3, 0, 1
    )
    end_weight = end_weight**2 * (3 - 2 * end_weight)
    weight = strength * end_weight * np.maximum(0.0, 1 - r / support_radius) ** 2
    shift = np.zeros_like(xyz)
    shift[corners, 1:] = -yz * weight[:, None]
    affected = np.any(np.linalg.norm(shift[cells[:, :4]], axis=2) > 1e-14, axis=1)
    rows = cells[affected]
    if not len(rows):
        raise ValueError("Empty root grading zone")
    p = xyz[rows[:, :4]]
    if np.max(abs(xyz[rows[:, 4:]] - p[:, edges].mean(axis=2))) > 1e-7:
        raise ValueError("A curved CAD edge intersects the grading zone")
    before = np.linalg.det(p[:, 1:] - p[:, :1])
    q = p + shift[rows[:, :4]]
    after = np.linalg.det(q[:, 1:] - q[:, :1])
    if np.any(before <= 0) or np.min(after / before) < 0.025:
        raise ValueError("Nonpositive or collapsed graded element")
    shift[rows[:, 4:]] = shift[rows[:, :4]][:, edges].mean(axis=2)
    protected = (
        set(spc)
        | set(equations)
        | {n for masters in equations.values() for n in masters}
    )
    if protected and np.max(abs(shift[list(protected)])) > 1e-12:
        raise ValueError("The artificial boundary or a transition constraint moved")
    for name, ids in groups.items():
        local = np.asarray(ids) - 1
        local = local[affected[local]]
        if not len(local):
            continue
        mask = np.flatnonzero(affected)
        idx = np.searchsorted(mask, local)
        if not np.isclose(before[idx].sum(), after[idx].sum(), rtol=1e-10, atol=1e-8):
            raise ValueError("Volume changed in material " + name)
        # Every face with a moved corner has both owners in this set, unless
        # it is an actual exterior or material interface.
        faces = np.concatenate([cells[local][:, face] for face in TET_FACES])
        moved = np.any(np.linalg.norm(shift[faces], axis=2) > 1e-12, axis=1)
        unique, count = np.unique(
            np.sort(faces[moved], axis=1), axis=0, return_counts=True
        )
        if np.any(count > 2):
            raise ValueError("Nonmanifold affected surface")
        surf = unique[count == 1]
        if len(surf):
            v = xyz[surf]
            normal = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
            normal /= np.linalg.norm(normal, axis=1)[:, None]
            if np.max(abs(np.einsum("efi,ei->ef", shift[surf], normal))) > 1e-9:
                raise ValueError("Physical surface would move in material " + name)
    return xyz + shift, dict(
        strength=strength,
        support_radius_mm=support_radius,
        affected_cells=len(rows),
        minimum_relative_jacobian=float(min(after / before)),
        max_node_shift_mm=float(np.linalg.norm(shift, axis=1).max()),
    )
