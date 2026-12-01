"""Compare tractions on the interior portion of the imposed plate cut in the R06 model."""

import argparse
import json
from pathlib import Path

import numpy as np

from .forces import EDGES
from .inspect_current import verified_run
from .results import frd_nodal
from .rod_cut import SolidInterpolator, shape
from .section_patch import FACE6
from .strip_balance import read_patch


def stress_at(xyz, u, natural, E, nu):
    _, grad = shape(natural)
    jac = xyz.transpose(0, 2, 1) @ grad
    if np.any(np.linalg.det(jac) <= 0):
        raise ValueError("Inverted mapped element")
    strain_gradient = (u.transpose(0, 2, 1) @ grad) @ np.linalg.inv(jac)
    mu = E / (2 * (1 + nu))
    lam = E * nu / ((1 + nu) * (1 - 2 * nu))
    return mu * (strain_gradient + strain_gradient.transpose(0, 2, 1)) + lam * np.trace(
        strain_gradient, axis1=1, axis2=2
    )[:, None, None] * np.eye(3)


def parent_stresses(coords, disps, points, E, nu):
    idx = np.floor(points / 6).astype(int)
    blocks, inv = np.unique(idx, axis=0, return_inverse=True)
    out = np.empty((len(points), 3, 3))
    a, b = np.array(EDGES).T
    mids = 2 * coords[:, 4:] - (coords[:, a] + coords[:, b]) / 2
    low = np.minimum(coords[:, :4].min(axis=1), mids.min(axis=1))
    high = np.maximum(coords[:, :4].max(axis=1), mids.max(axis=1))
    for i in range(len(blocks)):
        ids = np.flatnonzero(inv == i)
        p = points[ids]
        lo, hi = p.min(axis=0) - 1e-8, p.max(axis=0) + 1e-8
        select = np.all((low <= hi) & (high >= lo), axis=1)
        field = SolidInterpolator(coords[select], disps[select], lo, hi)
        for chunk in np.array_split(ids, 1 + len(ids) // 64):
            elements, natural = field.locate(points[chunk])
            if min(elements) < 0:
                raise ValueError(
                    "A boundary sample lies outside the physical parent plate"
                )
            out[chunk] = stress_at(
                field.xyz[elements], field.u[elements], natural, E, nu
            )
    return out


def compare(directory, parent):
    r, xyz, u, groups, mat, spc = read_patch(directory)
    run, m = verified_run(parent)
    if run["output_sha256"]["frd"] != r.get("boundary_source_frd", r["parent_frd"]):
        raise ValueError("Select the solution that imposed the cut displacements")
    c = groups["PLATE"]
    support = np.zeros(len(xyz), bool)
    support[list(spc)] = True
    corners = xyz[c[:, :4]]
    face_ids = []
    owners = []
    for local in FACE6:
        rows = c[:, local]
        points = xyz[rows[:, :3]].mean(axis=1)
        # The selected faces sit inside the original plate, separated from its
        # top, bottom, symmetry plane, outside perimeter and curved shank holes.
        clear = (
            (points[:, 2] > 1)
            & (points[:, 2] < 24)
            & (abs(points[:, 0]) < 89)
            & (points[:, 1] > 1)
            & (points[:, 1] < 69)
        )
        for x in (-65, 65):
            clear &= np.hypot(points[:, 0] - x, points[:, 1] - 30) > 10
        ids = np.flatnonzero(support[rows].all(axis=1) & clear)
        face_ids.extend(rows[ids, :3])
        owners.extend(ids)
    faces = np.array(face_ids)
    owners = np.array(owners)
    # An interior element face can have all six nodes supported on a jagged
    # boundary. Count incidences before selecting actual exterior faces.
    _, group, count = np.unique(
        np.sort(faces, axis=1), axis=0, return_inverse=True, return_counts=True
    )
    faces, owners = faces[count[group] == 1], owners[count[group] == 1]
    v = xyz[c[owners]]
    local = np.argmax(c[owners, :4, None] == faces[:, None, :], axis=1)
    reference = np.vstack([np.zeros(3), np.eye(3)])
    face_ref = reference[local]
    center_ref = face_ref.mean(axis=1)
    w, grad = shape(center_ref)
    centers = np.einsum("ei,eij->ej", w, v)
    jac = v.transpose(0, 2, 1) @ grad
    tangents = jac @ (face_ref[:, 1:] - face_ref[:, :1]).transpose(0, 2, 1)
    n = np.cross(tangents[:, :, 0], tangents[:, :, 1])
    size = np.linalg.norm(n, axis=1)
    n /= size[:, None]
    opposite = 6 - local.sum(axis=1)  # Sum of the four corner indices is 6.
    inward = reference[opposite] - center_ref
    mapped = np.einsum("eij,ej->ei", jac, inward)
    n[np.sum(n * mapped, axis=1) > 0] *= -1
    distance = -np.sum(n * mapped, axis=1)
    if np.any(distance <= 1e-5):
        raise ValueError("Cut sample cannot be offset into the owning material")
    b = center_ref + (1e-5 / distance)[:, None] * inward
    points = np.einsum("ei,eij->ej", shape(b)[0], v)
    loc = stress_at(v, u[c[owners]], b, *mat) @ n[:, :, None]
    conn = np.array([m["elements"][str(e)] for e in m["sets"]["PLATE"]])
    pxyz = np.array([[m["nodes"][str(k)] for k in row] for row in conn])
    parent_u = frd_nodal(parent / "base.frd", "DISP")
    pu = np.array([[parent_u[k] for k in row] for row in conn])
    ref = parent_stresses(pxyz, pu, points, *mat) @ n[:, :, None]
    profile = []
    for lo, hi in ((1, 8), (8, 17), (17, 24), (1, 24)):
        ix = (centers[:, 2] >= lo) & (centers[:, 2] < hi)
        areas = size[ix] / 2
        if not np.any(ix):
            raise ValueError("Empty boundary depth interval")

        def rms(x):
            return float(
                np.sqrt(np.average(np.sum(x[ix] ** 2, axis=(1, 2)), weights=areas))
            )

        error = rms(loc - ref)
        base = rms(ref)
        profile.append(
            dict(
                z_mm=[lo, hi],
                faces=len(areas),
                area_mm2=float(areas.sum()),
                parent_rms_MPa=base,
                local_rms_MPa=rms(loc),
                difference_rms_MPa=error,
                relative_rms_difference_pct=100 * error / base,
            )
        )
    return dict(
        patch_frd_sha256=r["frd_sha256"],
        boundary_frd_sha256=run["output_sha256"]["frd"],
        sampling="area-weighted triangle centroid, 1e-5 mm inside cut; original surfaces excluded",
        profile=profile,
        qualified_for_design=False,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("parent", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(
        json.dumps(compare(a.directory, a.parent), indent=2, allow_nan=False) + "\n"
    )
