"""Shank section wrench at z=0 from upper-body element nodal forces and shaft bearing.

A continuous virtual displacement equals rigid translation/rotation on the
rod section and every shaft/plate contact facet. It vanishes on the washer
contact. This admits the complete printed bearing wrench without assigning
contact forces to individual edge nodes.
"""

import argparse
import json
from pathlib import Path
import numpy as np
from .anchor_equilibrium import at_origin
from .contact_actions import read_pairs
from .forces import read_stresses
from .inspect_current import verified_run
from .plate_nodal import internal
from .results import frd_nodal
from .rod_cut import RodCut, shape
from .section_patch import FACE6


def rod_trace(xyz, conn, radius, center):
    z = xyz[conn[:, :4], 2]
    tol = 1e-7
    if np.any((z.min(axis=1) < -tol) & (z.max(axis=1) > tol)):
        raise ValueError("The z=0 rod section cuts through an element")
    upper = z.mean(axis=1) > 0
    traces = []
    for mask in (~upper, upper):
        faces = set()
        for ids in FACE6:
            rows = conn[mask][:, ids]
            faces.update(
                tuple(sorted(face))
                for face in rows[np.all(abs(xyz[rows, 2]) < tol, axis=1)]
            )
        traces.append(faces)
    if not traces[0] or traces[0] != traces[1]:
        raise ValueError("Disconnected rod section")
    active = np.unique(list(traces[0]))
    if abs(np.max(np.linalg.norm(xyz[active, :2] - center, axis=1)) - radius) > tol:
        raise ValueError("Incomplete shank perimeter")
    # Quadratic planar triangles approximate the circular perimeter with
    # isoparametric edges. Integrate the actual mesh face geometry.
    from .plate_nodal import FACE_RULES

    area = 0.0
    for f, ids in enumerate(FACE6):
        rows = conn[upper]
        rows = rows[np.all(abs(xyz[rows[:, ids], 2]) < tol, axis=1)]
        _, grads, tangents, weight = FACE_RULES[f]
        jac = np.einsum("eni,qnj->eqij", xyz[rows], grads)
        norm = np.linalg.norm(np.cross(jac @ tangents[0], jac @ tangents[1]), axis=2)
        area += np.sum(norm @ weight)
    if not np.isclose(area, np.pi * radius**2, rtol=1e-3):
        raise ValueError("Rod section area does not match the nominal circle")
    return upper, active, float(area), len(traces[0])


def review(directory, *, all_anchors=False):
    run, m = verified_run(directory)
    if (
        m["assembly"]["washer_welded"]
        or m["assembly"]["washer_friction"]
        or m["assembly"]["shear_path"] != "anchor_bearing"
        or run["contact_method"] != "penalty"
    ):
        raise ValueError("Expected the R06 bearing assembly")
    xyz = np.zeros((len(m["nodes"]) + 1, 3))
    u = np.zeros_like(xyz)
    du = frd_nodal(directory / "base.frd", "DISP")
    for k, v in m["nodes"].items():
        xyz[int(k)] = v
        u[int(k)] = du[int(k)]
    pairs = read_pairs(
        directory / "base.dat", [(p["slave"], p["master"]) for p in m["contact_pairs"]]
    )
    gauss = read_stresses(directory / "base.dat")
    anchors = {a["id"]: a for a in m["preparation"]["anchors"] if a["id"] in m["sets"]}
    if not all_anchors:
        return anchor_section(run, m, xyz, u, pairs, gauss, anchors["A4"])
    if not anchors:
        raise ValueError("No modeled anchors")
    return {
        "qualified_for_design": False,
        "symmetry_y": m["symmetry_y"],
        "section_z_mm": 0.0,
        "anchors": {
            name: anchor_section(run, m, xyz, u, pairs, gauss, a)
            for name, a in anchors.items()
        },
    }


def anchor_section(run, m, xyz, u, pairs, gauss, a):
    name = a["id"]
    center = np.array([a["x"], a["y"]])
    radius = a["pitch_diameter"] / 2
    ids = np.array(m["sets"][name])
    rod = np.array([m["elements"][str(e)] for e in ids])
    keep, trace, area, face_count = rod_trace(xyz, rod, radius, center)
    local = m["input"]["local"]
    mat = (local["steel_E"], local["steel_nu"])
    ref = np.r_[center, 0.0]
    field = RodCut(xyz[rod], u[rod], ref, *mat)
    ix, nat = field.locate(ref[None])
    if ix[0] < 0:
        raise ValueError("Missing shank axis at z=0")
    origin = ref + shape(nat)[0][0] @ field.u[ix[0]]
    ids = np.r_[ids[keep], m["sets"][f"{name}_NUT"], m["sets"][f"{name}_WASHER"]]
    conn = np.array([m["elements"][str(e)] for e in ids])
    bearing = np.unique(m["faces"][f"{name}_PLATE_SHAFT"])
    washer = np.unique(m["faces"][f"{name}_WASHER_BOTTOM"])
    active = np.union1d(bearing, trace)
    if not np.isin(active, conn).all() or np.intersect1d(active, washer).size:
        raise ValueError("Virtual lift cannot separate the washer and shaft contacts")
    upper_contacts = set()
    for pair in pairs:
        for face in pair:
            if (
                face.startswith(name + "_")
                and np.isin(np.unique(m["faces"][face]), conn).all()
            ):
                upper_contacts.add(face)
    if upper_contacts != {f"{name}_PLATE_SHAFT", f"{name}_WASHER_BOTTOM"}:
        raise ValueError("Unknown upper-body contact")
    bearing_force = at_origin(
        pairs[f"{name}_PLATE_SHAFT", f"PLATE_{name}_HOLE"], origin
    )
    washer_force = at_origin(
        pairs[f"{name}_WASHER_BOTTOM", f"PLATE_{name}_UPPER"], origin
    )
    rows = np.flatnonzero(np.isin(conn, active).any(axis=1))
    block = conn[rows]
    gp = np.array([gauss[e] for e in ids[rows]])
    nodal = internal(xyz, u, block, mat, gp)
    mask = np.isin(block, active)
    forces = nodal[mask]
    arms = (xyz + u)[block[mask]] - origin
    work = np.r_[forces.sum(axis=0), np.cross(arms, forces).sum(axis=0)]
    return dict(
        solution_frd_sha256=run["output_sha256"]["frd"],
        dat_sha256=run["output_sha256"]["dat"],
        qualified_for_design=False,
        anchor_id=name,
        section_z_mm=0.0,
        origin_mm=origin.tolist(),
        mesh_area_mm2=area,
        nominal_area_mm2=float(np.pi * radius**2),
        paired_faces=face_count,
        shared_nodes=len(trace),
        lift_nodes=len(active),
        selected_upper_elements=len(rows),
        virtual_work_N_Nmm=work.tolist(),
        shaft_bearing_N_Nmm=bearing_force.tolist(),
        nodal_section_N_Nmm=(bearing_force - work).tolist(),
        upper_body_N_Nmm=(bearing_force + washer_force).tolist(),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument(
        "--all-anchors",
        action="store_true",
        help="Recover each physically modeled shank",
    )
    args = p.parse_args()
    args.output.write_text(
        json.dumps(
            review(args.directory, all_anchors=args.all_anchors),
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )
