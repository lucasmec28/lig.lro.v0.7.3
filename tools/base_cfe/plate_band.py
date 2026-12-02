"""Full-thickness equilibrium of a bare plate strip at an aligned flange-end section.

A linear ramp vanishes at the far plane and equals one at the section. Its
product with z-t/2 gives an exact continuum identity for the two first stress
moments on that section. Horizontal actions on the bare frictionless seat and
free top, bottom and outer edge vanish. The transverse interior face is kept.
"""

import argparse
import json
from pathlib import Path

import numpy as np

from .forces import POINTS
from .plane_cuts import SectionField, _clip
from .section_patch import FACE6
from .plate_nodal import global_fields
from .section_study import plate_windows
from .strip_balance import clip_tetrahedra, read_patch

TOL = 1e-7
TET_RULE = np.column_stack((1 - POINTS.sum(axis=1), POINTS))
TRI_RULE = np.array(
    [[1 / 3, 1 / 3, 1 / 3], [0.6, 0.2, 0.2], [0.2, 0.6, 0.2], [0.2, 0.2, 0.6]]
)
TRI_WEIGHTS = np.array([-27, 25, 25, 25]) / 48


def polygon_rule(triangle, low, high):
    polygon = triangle
    for axis in (0, 1, 2):
        polygon = _clip(polygon, axis, low[axis], 1)
        polygon = _clip(polygon, axis, high[axis], -1)
    for a, b in zip(polygon[1:-1], polygon[2:]):
        tri = np.array([polygon[0], a, b])
        area = np.linalg.norm(np.cross(a - tri[0], b - tri[0])) / 2
        if area > 1e-14:
            yield area, TRI_RULE @ tri


def barycentric(field, owners, pts):
    coords = np.einsum(
        "eij,eqj->eqi", field.inverse[owners], pts - field.xyz[owners, 0, None]
    )
    return np.concatenate((1 - coords.sum(axis=2, keepdims=True), coords), axis=2)


def volume_work(field, low, high, cut, sign, length):
    owners = np.flatnonzero(
        np.all((field.hi > low + 1e-12) & (field.lo < high - 1e-12), axis=1)
    )
    if not field.straight[owners].all():
        raise ValueError("A curved cell intersects the strip")
    v = field.xyz[owners, :4]
    for axis in range(3):
        v, owners = clip_tetrahedra(v, owners, axis, low[axis], 1)
        v, owners = clip_tetrahedra(v, owners, axis, high[axis], -1)
    vols = abs(np.linalg.det(v[:, 1:] - v[:, :1])) / 6
    if not np.isclose(vols.sum(), np.prod(high - low), rtol=1e-8, atol=1e-8):
        raise ValueError("Incomplete control volume")
    pts = TET_RULE @ v
    bary = barycentric(field, owners, pts)
    stresses = np.einsum("eqk,ekij->eqij", bary, field.stress[owners, :, :2])
    z = pts[:, :, 2] - high[2] / 2
    ramp = 1 - sign * (pts[:, :, 0] - cut) / length
    avg = np.einsum("e,eq,eqi->i", vols, z / length, stresses[:, :, :, 0]) / 4
    shear = np.einsum("e,eq,eqi->i", vols, ramp, stresses[:, :, :, 2]) / 4
    return avg, shear, float(vols.sum())


def transverse_work(field, low, high, cut, sign, length, trace):
    level = low[1]
    faces = ((0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3))
    active = (field.hi[:, 0] > low[0] + 1e-12) & (field.lo[:, 0] < high[0] - 1e-12)
    active &= (field.xyz[:, :4, 1].mean(axis=1) - level) * trace > TOL
    total = np.zeros(2)
    area = 0.0
    for ids in faces:
        on_plane = np.all(abs(field.xyz[:, ids, 1] - level) < TOL, axis=1)
        for e in np.flatnonzero(active & on_plane):
            if not field.straight[e]:
                raise ValueError("A curved element touches the transverse control face")
            for a, pts in polygon_rule(field.xyz[e, list(ids)], low, high):
                bary = barycentric(field, np.array([e]), pts[None])[0]
                traction = bary @ field.stress[e, :, :2, 1]
                ramp = 1 - sign * (pts[:, 0] - cut) / length
                # Outward normal of the control region is -e_y.
                total -= a * (TRI_WEIGHTS * ramp * (pts[:, 2] - high[2] / 2)) @ traction
                area += a
    if not np.isclose(area, length * high[2], rtol=1e-8, atol=1e-8):
        raise ValueError("Incomplete transverse control face")
    return total


def bonded_triangles(xyz, groups, tp):
    def horizontal_faces(conn):
        for ix in FACE6:
            ids = conn[:, ix]
            yield from ids[np.all(abs(xyz[ids, 2] - tp) < TOL, axis=1)]

    plate = {tuple(sorted(row)) for row in horizontal_faces(groups["PLATE"])}
    for name, conn in groups.items():
        if name in ("WEB", "FLANGE1", "FLANGE2") or name.startswith(("W_", "NA", "NM")):
            for ids in horizontal_faces(conn):
                if tuple(sorted(ids)) in plate:
                    pts = xyz[ids]
                    if (
                        np.max(
                            abs(pts[3:] - (pts[:3] + np.roll(pts[:3], -1, axis=0)) / 2)
                        )
                        > TOL
                    ):
                        raise ValueError("Curved bonded top footprint")
                    yield pts[:3]


def balance(field, bonded, window, tp, outer, sign, length):
    _, axis, cut, start, end = window
    if (
        axis != 0
        or not np.isclose(end, outer)
        or start <= 0
        or sign not in (-1, 1)
        or length <= 0
    ):
        raise ValueError("Expected a strip terminating at a free lateral edge")
    a, b = sorted((cut, cut + sign * length))
    low = np.array([a, start, 0.0])
    high = np.array([b, end, tp])
    for tri in bonded:
        if (
            tri[:, 0].max() <= a + TOL
            or tri[:, 0].min() >= b - TOL
            or tri[:, 1].max() <= start + TOL
            or tri[:, 1].min() >= end - TOL
        ):
            continue
        if any(area > TOL for area, _ in polygon_rule(tri, low, high)):
            raise ValueError("Bonded steel intersects the top of the bare-seat control")
    avg, shear, vol = volume_work(field, low, high, cut, sign, length)
    out = {}
    for tr, name in ((1, "interior"), (-1, "adjacent")):
        end_work = transverse_work(field, low, high, cut, sign, length, tr)
        out[name] = ((avg + sign * (end_work - shear)) / (end - start)).tolist()
    return dict(volume_mm3=vol, length_mm=length, sign=sign, Mnn_Mnt=out)


def evaluate(directory, depths, global_window=None):
    if global_window is None:
        r, xyz, u, groups, mat, _ = read_patch(directory)
        tp = 2 * r["cut"]["origin_mm"][2]
        outer = r["plate_xy_bounds_mm"][3]
        window, source = r["window"], r["frd_sha256"]
    else:
        run, m, xyz, u, groups = global_fields(directory)
        c, local = m["input"]["base"]["connection"], m["input"]["local"]
        window = list(plate_windows(c, local))[global_window]
        tp, outer = c["tp"], local["plate_width"] / 2
        source = run["output_sha256"]["frd"]
        mat = (local["steel_E"], local["steel_nu"])
    field = SectionField(xyz[groups["PLATE"]], u[groups["PLATE"]], *mat)
    bonded = list(bonded_triangles(xyz, groups, tp))
    return dict(
        window=window,
        solution_frd_sha256=source,
        qualified_for_design=False,
        strips={
            str(d): balance(field, bonded, window, tp, outer, int(np.sign(d)), abs(d))
            for d in depths
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument(
        "--depths",
        nargs="+",
        type=float,
        required=True,
        help="Signed distance on each side in mm",
    )
    p.add_argument("--global-window", type=int, choices=(2, 5))
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.output.write_text(
        json.dumps(
            evaluate(args.directory, args.depths, args.global_window),
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )
