"""Recover the terminal unit-length CJP force using virtual work on both solids.

A continuous lift on the shared joint nodes has a small transition around the
lower limit of the terminal strip. Correct its work only over that transition
to integrate the original rectangular strip. The remaining faces in the
support of the lift are free. A horizontal cut through the rib tip supplies a
separate check on the three resultant forces.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .plane_cuts import SectionField, _clip
from .plate_nodal import face_loads, internal
from .results import frd_nodal
from .section_patch import FACE6


def read_tip(directory):
    r = json.loads((directory / "results.json").read_text())
    if (
        max(r["reaction_balance"][k] for k in ("normalized_force", "normalized_moment"))
        >= 1e-4
    ):
        raise ValueError("Unequilibrated tip submodel")
    for ext, key in (("inp", "deck_sha256"), ("frd", "frd_sha256")):
        if sha256((directory / ("weld." + ext)).read_bytes()).hexdigest() != r[key]:
            raise ValueError("Changed submodel " + ext)
    nodes = {}
    cells = []
    fixed = set()
    mat = None
    for line in (directory / "weld.inp").read_text().splitlines():
        if line.startswith("*"):
            block = line
        elif line and block == "*NODE":
            n, *v = line.split(",")
            nodes[int(n)] = np.array(v, float)
        elif line and block == "*ELEMENT,TYPE=C3D10,ELSET=STEEL":
            cells.append([int(n) for n in line.split(",")[1:]])
        elif line and block == "*BOUNDARY":
            fixed.add(int(line.split(",")[0]))
        elif line and block == "*ELASTIC":
            mat = tuple(map(float, line.split(",")))
    if len(cells) != r["cells"] or len(nodes) != r["nodes"] or mat is None:
        raise ValueError("Incomplete tip submodel deck")
    xyz = np.zeros((max(nodes) + 1, 3))
    u = np.zeros_like(xyz)
    values = frd_nodal(directory / "weld.frd", "DISP")
    for n, p in nodes.items():
        xyz[n] = p
        u[n] = values[n]
    return r, xyz, u, np.asarray(cells), mat, fixed


def joined_faces(xyz, conn, y, low):
    z = xyz[conn[:, :4], 2]
    if np.any(
        (xyz[conn[:, :4], 1].min(axis=1) < y - 1e-7)
        & (xyz[conn[:, :4], 1].max(axis=1) > y + 1e-7)
    ):
        raise ValueError("Element straddles the butt joint")
    side = xyz[conn[:, :4], 1].mean(axis=1) > y
    faces = {}
    for f, ix in enumerate(FACE6):
        on = (z.max(axis=1) > low - 1) & (abs(xyz[conn[:, ix], 1] - y) < 1e-7).all(
            axis=1
        )
        for e in np.flatnonzero(on):
            key = tuple(sorted(conn[e, ix]))
            faces.setdefault(key, []).append((e, f))
    shared = {}
    for k, owners in faces.items():
        if len(owners) == 1:
            continue
        if len(owners) != 2 or side[owners[0][0]] == side[owners[1][0]]:
            raise ValueError("Ambiguous joint face")
        shared[k] = sorted(owners, key=lambda ef: bool(side[ef[0]]))
    if not shared:
        raise ValueError("Unconnected CJP surfaces")
    return side, shared


def exact_strip_face(field, e, ids, low, high):
    tri = field.xyz[e, list(ids[:3])]
    poly = _clip(_clip(tri, 2, low, 1), 2, high, -1)
    force = np.zeros(3)
    area = 0.0
    for a, b in zip(poly[1:-1], poly[2:]):
        size = np.linalg.norm(np.cross(a - poly[0], b - poly[0])) / 2
        pt = (poly[0] + a + b) / 3
        v = field.inverse[e] @ (pt - field.xyz[e, 0])
        sigma = np.r_[1 - v.sum(), v] @ field.stress[e, :, :, 1]
        area += size
        force += size * sigma
    return area, force


def recover(
    xyz, u, conn, material, fixed, origin, length, common_area, widths=(0.0, 0.4, 0.8)
):
    x, y, z = origin
    low, high = z - length / 2, z + length / 2
    side, shared = joined_faces(xyz, conn, y, low)
    joint_nodes = np.unique(list(shared))
    if abs(np.max(xyz[joint_nodes, 2]) - high) > 1e-7:
        raise ValueError("Expected the free upper end of the joint")
    # Use straight-sided C3D10 in the steel. No projections across the joint.
    interface = np.unique([e for pair in shared.values() for e, _ in pair])
    field = SectionField(xyz[conn[interface]], u[conn[interface]], *material)
    if not field.straight.all():
        raise ValueError("Nonaffine CJP facet")
    areas = []
    exact = {}
    facet = {}
    for key, pair in shared.items():
        for j, (e, f) in enumerate(pair):
            form = int(np.searchsorted(interface, e))
            area, force = exact_strip_face(field, form, FACE6[f], low, high)
            exact[e, f] = force
            facet[e, f] = face_loads(xyz, u, conn[e], f, material)[0]
            if j == 0:
                areas.append(area)
    if not np.isclose(sum(areas), common_area, rtol=1e-7):
        raise ValueError("Incomplete CJP unit-length strip")
    outer = joint_nodes[xyz[joint_nodes, 2] > low - max(widths) / 2 - 1e-8]
    if np.intersect1d(outer, list(fixed)).size:
        raise ValueError("Lift touches the imposed boundary")
    rows = np.flatnonzero(np.isin(conn, outer).any(axis=1))
    nodal = internal(xyz, u, conn[rows], material)
    result = {}
    for width in widths:
        if width < 0 or width >= 2 * length:
            raise ValueError("Invalid transition width")
        scores = np.zeros(len(xyz))
        if width:
            scores[joint_nodes] = np.clip(
                0.5 + (xyz[joint_nodes, 2] - low) / width, 0, 1
            )
        else:
            scores[joint_nodes] = xyz[joint_nodes, 2] >= low - 1e-8
        answers = {}
        for j, label in enumerate(("flange", "rib")):
            mask = side[rows] == bool(j)
            weight = scores[conn[rows[mask]]]
            sign = 1 if j == 0 else -1
            work = sign * np.einsum("en,eni->i", weight, nodal[mask])
            correction = np.zeros(3)
            for pair in shared.values():
                e, f = pair[j]
                node = conn[e, FACE6[f]]
                w = scores[node]
                zv = xyz[node, 2]
                if (w.min() == 1 and zv.min() >= low - 1e-8) or (
                    w.max() == 0 and zv.max() <= low + 1e-8
                ):
                    continue
                correction += exact[e, f] - sign * w @ facet[e, f]
            force = work + correction
            answers[label] = dict(
                lift_work_N=work.tolist(),
                transition_correction_N=correction.tolist(),
                force_N=force.tolist(),
                normal_N_per_mm=float(force[1] / length),
                shear_N_per_mm=float(np.hypot(force[0], force[2]) / length),
            )
        result[str(width)] = answers
    return dict(
        area_mm2=sum(areas), length_mm=length, origin_mm=list(origin), traces=result
    )


def evaluate(directory):
    r, xyz, u, cells, mat, fixed = read_tip(directory)
    cut = r["cut"]
    area = cut["traces"]["rib"]["area_mm2"]
    out = recover(xyz, u, cells, mat, fixed, cut["origin_mm"], cut["length_mm"], area)
    from .plane_cuts import SectionField

    x, y, z = cut["origin_mm"]
    length = cut["length_mm"]
    thickness = area / length
    bounds = [
        (0, x - thickness / 2, x + thickness / 2),
        (2, z - length / 2, z + length / 2),
    ]
    corners = xyz[cells[:, :4], 1]
    section_cells = cells[
        (corners.min(axis=1) <= y + 1e-7) & (corners.max(axis=1) >= y - 1e-7)
    ]
    field = SectionField(xyz[section_cells], u[section_cells], *mat)
    tensors = {}
    for side, name in (("plus", "rib"), ("minus", "flange")):
        val = field.cut(1, y, [x, y, z], bounds=bounds, side=side, mean_tensor=True)
        if not np.isclose(val["area_mm2"], area, rtol=1e-7) or not np.allclose(
            np.array(val["area_mean_tensor_MPa"])[:, 1] * area,
            cut["traces"][name]["force_N"],
            rtol=1e-5,
            atol=1e-3,
        ):
            raise ValueError(
                "Averaged CJP stress tensor disagrees with its direct force trace"
            )
        tensors[name] = {
            key: val[key]
            for key in ("area_mean_tensor_MPa", "mises_of_mean_tensor_MPa")
        }
    out.update(
        direct_tensor_traces=tensors,
        joint=r["joint"],
        target_mm=r["target_mm"],
        edge_target_mm=r.get("edge_target_mm"),
        margin_mm=r["margin_mm"],
        parent_frd=r["parent_frd"],
        frd_sha256=r["frd_sha256"],
        deck_sha256=r["deck_sha256"],
        qualified_for_design=False,
        rib_tip_horizontal_cut=cut["horizontal_cut"],
        direct_stress_traces=cut["traces"],
    )
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.output.write_text(
        json.dumps(evaluate(args.directory), indent=2, allow_nan=False) + "\n"
    )
