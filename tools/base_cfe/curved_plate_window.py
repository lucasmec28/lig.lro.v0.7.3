"""Refine the integration of a physical plate cut crossing curved C3D10 cells."""

import numpy as np

from .forces import EDGES
from .plane_cuts import SectionField
from .rod_cut import shape
from .section_study import plate_window

_EDGES = np.array(EDGES)
_UNIT = np.vstack([np.zeros(3), np.eye(3)])
_OCTANTS = np.array(
    [
        [0, 4, 6, 7],
        [4, 1, 5, 8],
        [6, 5, 2, 9],
        [7, 8, 9, 3],
        [4, 9, 6, 7],
        [4, 9, 7, 8],
        [4, 9, 8, 5],
        [4, 9, 5, 6],
    ]
)


def with_midpoints(corners):
    return np.concatenate((corners, corners[:, _EDGES].mean(axis=2)), axis=1)


def crossing_children(xyz, u, material, axis, level, depth, *, vertex_stress=None):
    natural = _UNIT[None, :, :]
    for _ in range(depth):
        natural = with_midpoints(natural)[:, _OCTANTS].reshape(-1, 4, 3)
        # Always give the affine child a positive orientation.
        reverse = np.linalg.det(natural[:, 1:] - natural[:, :1]) < 0
        natural[reverse] = natural[reverse][:, [0, 2, 1, 3]]
        points = with_midpoints(natural)
        values, grads = shape(points.reshape(-1, 3))
        mapped = (values @ xyz).reshape(-1, 10, 3)
        corners = mapped[:, :4, axis]
        control = 2 * mapped[:, 4:, axis] - corners[:, _EDGES].mean(axis=2)
        bounds = np.column_stack((corners, control))
        keep = (bounds.min(axis=1) <= level + 1e-9) & (bounds.max(axis=1) >= level - 1e-9)
        if not np.any(keep):
            return None
        natural = natural[keep]
    corners = mapped[keep, :4]
    grads = grads.reshape(-1, 10, 10, 3)[keep, :4]
    jac = xyz.T @ grads
    if np.any(np.linalg.det(jac) <= 0):
        raise ValueError("Nonpositive curved-cell Jacobian")
    if vertex_stress is not None:
        # Extrapolated Gauss stresses are linear in the natural coordinates of
        # the true parent. Evaluate them before approximating each child cut.
        q = natural
        bary = np.concatenate((1 - q.sum(axis=2, keepdims=True), q), axis=2)
        return with_midpoints(corners), np.einsum("eqk,kij->eqij", bary, vertex_stress)
    du = (u.T @ grads) @ np.linalg.inv(jac)
    E, nu = material
    mu = E / (2 * (1 + nu))
    lame = E * nu / ((1 + nu) * (1 - 2 * nu))
    stress = mu * (du + du.swapaxes(-2, -1)) + lame * np.trace(du, axis1=-2, axis2=-1)[
        :, :, None, None
    ] * np.eye(3)
    return with_midpoints(corners), stress


def checked_window(field, u, material, axis, level, low, high, thickness):
    transverse = 1 - axis
    active = (
        (field.lo[:, axis] <= level + field.tol)
        & (field.hi[:, axis] >= level - field.tol)
        & (field.hi[:, transverse] > low)
        & (field.lo[:, transverse] < high)
    )
    curved = np.flatnonzero(active & ~field.straight)
    if not len(curved):
        return plate_window(field, axis, level, low, high, thickness)
    straight = active & field.straight
    previous = None
    for depth in (2, 3, 4, 5, 6):
        parts = [crossing_children(field.xyz[i], u[i], material, axis, level, depth) for i in curved]
        parts = [part for part in parts if part is not None]
        # Straight cells keep their original stresses. Child vertices use strains
        # in the true isoparametric parent, independently of the linear facet.
        xyz = np.concatenate([field.xyz[straight], *[part[0] for part in parts]])
        refined = SectionField(xyz, np.zeros_like(xyz), *material)
        refined.stress = np.concatenate([field.stress[straight], *[part[1] for part in parts]])
        result = plate_window(refined, axis, level, low, high, thickness)
        values = np.array(
            [
                [result["limits"][s][m] for m in ("Mnn_Nmm_per_mm", "Mnt_Nmm_per_mm")]
                for s in ("minus", "plus")
            ]
        )
        if previous is not None:
            delta = abs(values - previous)
            if np.all(delta <= 0.01 + 0.0005 * np.maximum(abs(values), abs(previous))):
                result["curved_integration"] = dict(
                    parent_cells=len(curved),
                    subdivision_depth=depth,
                    previous_absolute_change_Nmm_per_mm=delta.tolist(),
                    absolute_tolerance_Nmm_per_mm=0.01,
                    relative_tolerance=0.0005,
                )
                return result
        previous = values
    raise ValueError("Curved plate-window quadrature did not stabilize")
