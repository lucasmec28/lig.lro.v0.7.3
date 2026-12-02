"""Recover work-conjugate section moments on a continuous face-aligned C3D10 plate."""

import argparse
import json
from hashlib import sha256
from collections import defaultdict
from pathlib import Path

import numpy as np

from .forces import POINTS, read_stresses
from .inspect_current import verified_run
from .results import frd_nodal
from .rod_cut import shape
from .plate_flux import equilibrated_section
from .section_patch import FACE6
from .section_study import plate_windows
from .strip_balance import read_patch

TOL = 1e-7
TET = np.vstack((np.zeros(3), np.eye(3)))
_, GP_GRADS = shape(POINTS)
STRESS_INDEX = np.array([[0, 3, 4], [3, 1, 5], [4, 5, 2]])


def facet_rule(face, order=4):
    # Boundary face order in the CCX tetrahedron is inward for each S1...S4.
    q, w = np.polynomial.legendre.leggauss(order)
    a, b = np.meshgrid((q + 1) / 2, (q + 1) / 2, indexing="ij")
    b = (1 - a) * b
    corners = TET[list(face[:3])]
    tangents = corners[1:] - corners[0]
    natural = (
        corners[0] + a.ravel()[:, None] * tangents[0] + b.ravel()[:, None] * tangents[1]
    )
    return (*shape(natural), tangents, (np.outer(w, w) * (1 - a) / 4).ravel())


FACE_RULES = [facet_rule(f) for f in FACE6]


def state(x, u, grads, material):
    jac = np.einsum("...ni,qnj->...qij", x, grads)
    grad = grads @ np.linalg.inv(jac)
    du = np.einsum("...ni,...qnj->...qij", u, grad)
    young, nu = material
    mu = young / (2 * (1 + nu))
    lame = young * nu / ((1 + nu) * (1 - 2 * nu))
    stress = mu * (du + du.swapaxes(-1, -2)) + lame * np.trace(du, axis1=-2, axis2=-1)[
        ..., None, None
    ] * np.eye(3)
    return jac, grad, stress


def internal(xyz, u, conn, material, printed=None):
    result = np.empty((len(conn), 10, 3))
    for start in range(0, len(conn), 768):
        block = conn[start : start + 768]
        jac, grad, stress = state(xyz[block], u[block], GP_GRADS, material)
        det = np.linalg.det(jac)
        if np.any(det <= 0):
            raise ValueError("Nonpositive Jacobian in section recovery")
        if printed is not None:
            stress = printed[start : start + len(block)][:, :, STRESS_INDEX]
        result[start : start + len(block)] = np.einsum(
            "eqni,eqij,eq->enj", grad, stress, det / 24
        )
    return result


def face_loads(xyz, u, row, face, material):
    ns, grads, tangents, weight = FACE_RULES[face]
    jac, _, stress = state(xyz[row], u[row], grads, material)
    normal = -np.cross(jac @ tangents[0], jac @ tangents[1])
    traction = (stress @ normal[:, :, None])[:, :, 0]
    indices = list(FACE6[face])
    return (
        ns[:, indices].T @ (weight[:, None] * traction),
        (ns[:, indices] ** 2).T @ (weight * np.linalg.norm(normal, axis=1)),
        weight @ np.linalg.norm(normal, axis=1),
    )


def planar_window_faces(xyz, plate, window, thickness):
    _, n, cut, low, high = window
    t = 1 - n
    sides = {s: {} for s in (-1, 1)}
    for f, local in enumerate(FACE6):
        ids = plate[:, local]
        near = np.all(abs(xyz[ids, n] - cut) < TOL, axis=1)
        for e in np.flatnonzero(near):
            strip = xyz[ids[e], t]
            if strip.max() <= low + TOL or strip.min() >= high - TOL:
                continue
            if strip.min() < low - TOL or strip.max() > high + TOL:
                raise ValueError("A face crosses a section endpoint")
            s = 1 if xyz[plate[e, :4], n].mean() > cut else -1
            key = tuple(sorted(ids[e]))
            if key in sides[s]:
                raise ValueError("Duplicate face on one side of the section")
            sides[s][key] = (e, f)
    if not sides[1] or sides[1].keys() != sides[-1].keys():
        raise ValueError("Section does not share the same six face nodes on both sides")
    # Positions of all six nodes certify planar affine area for these control faces.
    values = []
    for e, f in sides[1].values():
        v = xyz[plate[e, FACE6[f]]]
        if np.max(abs(v[3:] - (v[:3] + np.roll(v[:3], -1, axis=0)) / 2)) > TOL:
            raise ValueError("Curved section facet needs its own area quadrature")
        values.append(np.linalg.norm(np.cross(v[1] - v[0], v[2] - v[0])) / 2)
    area = sum(values)
    if not np.isclose(area, (high - low) * thickness, rtol=1e-8):
        raise ValueError("Incomplete or overlapping physical section")
    return sides, area


def row_lookup(conn, affected, group):
    rows = np.flatnonzero(np.isin(conn, affected).any(axis=1))
    lookup = defaultdict(list)
    for e in rows:
        for f, local in enumerate(FACE6):
            ids = conn[e, local]
            lookup[tuple(sorted(ids))].append((group, e, f))
    return rows, lookup


def section(
    xyz,
    u,
    groups,
    material,
    window,
    thickness,
    prescribed=(),
    gauss=None,
    symmetric=True,
    xy_bounds=None,
):
    """Each side has an independent velocity lift. Subtract the work on its perimeter."""
    _, n, cut, low, high = window
    t = 1 - n
    width = high - low
    plate = groups["PLATE"]
    sides, area = planar_window_faces(xyz, plate, window, thickness)
    active = np.unique(list(sides[1]))
    if np.intersect1d(active, list(prescribed)).size:
        raise ValueError("Prescribed cut-boundary nodes touch the section")
    weights = np.zeros(len(xyz))
    weights[active] = xyz[active, 2] - thickness / 2
    rows, lookup = row_lookup(plate, active, "PLATE")
    if xy_bounds is None:
        corners = xyz[np.unique(plate)]
        xy_bounds = (
            corners[:, 0].min(),
            corners[:, 0].max(),
            corners[:, 1].min(),
            corners[:, 1].max(),
        )
    for key, owners in lookup.items():
        face = np.array(key)
        if len(owners) != 1 or not np.any(weights[face]):
            continue
        surfaces = (
            (0, xy_bounds[0]),
            (0, xy_bounds[1]),
            (1, xy_bounds[2]),
            (1, xy_bounds[3]),
            (2, 0.0),
            (2, thickness),
        )
        if not any(
            np.all(abs(xyz[face, axis] - level) < TOL) for axis, level in surfaces
        ):
            raise ValueError(
                "Unclassified plate boundary in the support of the section test function"
            )
    selected = {}
    for s in (-1, 1):
        coords = xyz[plate[rows, :4]]
        inside = (
            ((s * (coords[:, :, n] - cut)).min(axis=1) >= -TOL)
            & (coords[:, :, t].min(axis=1) >= low - TOL)
            & (coords[:, :, t].max(axis=1) <= high + TOL)
        )
        selected[s] = set(rows[inside])
    solid_faces = {}
    top_nodes = active[np.isclose(xyz[active, 2], thickness, atol=TOL, rtol=0)]
    steel_action = np.zeros((len(xyz), 3))
    for g, conn in groups.items():
        if g not in ("WEB", "FLANGE1", "FLANGE2") and not g.startswith(
            ("W_", "NA", "NM")
        ):
            continue
        touched, adjacent = row_lookup(conn, top_nodes, g)
        if not len(touched):
            continue
        nodal = internal(xyz, u, conn[touched], material)
        np.add.at(steel_action, conn[touched].ravel(), -nodal.reshape(-1, 3))
        for key, owners in adjacent.items():
            if (
                key in lookup
                and len(owners) == 1
                and np.all(abs(xyz[list(key), 2] - thickness) < TOL)
            ):
                if key in solid_faces:
                    raise ValueError("Ambiguous bonded top face")
                solid_faces[key] = owners[0]
    # Discrete steel-on-plate action is unique at a shared node. At a junction
    # of bonded facets, preserve that action and expose the allocation sensitivity.
    top_prior = np.zeros_like(steel_action)
    top_measure = np.zeros(len(xyz))
    top_incidence = np.zeros(len(xyz))
    top = {}
    for key, (g, e, f) in solid_faces.items():
        ids = groups[g][e, FACE6[f]]
        force, measure, _ = face_loads(xyz, u, groups[g][e], f, material)
        top_prior[ids] -= force
        top_measure[ids] += measure
        top_incidence[ids] += 1
        top[key] = (ids, -force, measure)
    top_residual = steel_action - top_prior
    if symmetric:
        # Normal support at y=0 cannot be split between tied steel bodies.
        # Use the adjacent solid traction for this component on the symmetry line.
        top_residual[abs(xyz[:, 1]) < TOL, 1] = 0.0
    results = {}
    all_nodal = internal(
        xyz, u, plate[rows], material, gauss[rows] if gauss is not None else None
    )
    face_cache = {}

    def plate_work(e, f):
        if (e, f) not in face_cache:
            face_cache[e, f] = face_loads(xyz, u, plate[e], f, material)
        return face_cache[e, f]

    flux = equilibrated_section(
        xyz,
        plate,
        rows,
        lookup,
        sides[-1],
        active,
        weights,
        all_nodal,
        top,
        top_residual,
        top_measure,
        top_incidence,
        plate_work,
        n,
        width,
        symmetric,
    )

    def face_work(g, e, f):
        conn = groups[g][e]
        v, _, _ = plate_work(e, f)
        return weights[conn[list(FACE6[f])]] @ v

    for s, label in ((-1, "minus"), (1, "plus")):
        elems = np.array(sorted(selected[s]))
        ids = plate[elems]
        loads = all_nodal[np.searchsorted(rows, elems)]
        raw = (loads * weights[ids, None]).sum(axis=(0, 1))
        printed_work = raw if gauss is not None else None
        displacement_work = raw
        if gauss is not None:
            displacement_work = (
                internal(xyz, u, ids, material) * weights[ids, None]
            ).sum(axis=(0, 1))
        outside = np.zeros(3)
        inside = np.zeros(3)
        bonded = np.zeros(3)
        recovered = np.zeros(3)
        counted = np.zeros(3)
        direct = np.zeros(3)
        for key, owners in lookup.items():
            hits = [v for v in owners if v[1] in selected[s]]
            if len(hits) != 1 or not np.any(weights[list(key)]):
                continue
            g, e, f = hits[0]
            if key in sides[s]:
                direct += face_work(g, e, f)
                continue
            if len(owners) == 2:
                other = next(a for a in owners if a != hits[0])
                outside -= face_work(*other)
                inside += face_work(g, e, f)
            elif key in top:
                ns, prior, measure = top[key]
                bonded += weights[ns] @ prior
                recovered += (weights[ns] * measure / top_measure[ns]) @ top_residual[
                    ns
                ]
                counted += (weights[ns] / top_incidence[ns]) @ top_residual[ns]
            elif symmetric and np.all(abs(xyz[list(key), 1]) < TOL):
                val = face_work(g, e, f)
                outside[1] += val[1]
                inside[1] += val[1]
            # Remaining real outer faces are free or bear without friction.
            # The six section DOFs are screened for intersection with artificial cuts.

        def out(v, sign=s):
            return (-sign * v[[n, t]] / width).tolist()

        results[label] = dict(
            direct_Mnn_Mnt=out(direct),
            internal_Mnn_Mnt=out(displacement_work),
            solver_internal_Mnn_Mnt=out(printed_work)
            if printed_work is not None
            else None,
            perimeter_inside_Mnn_Mnt=out(inside),
            perimeter_adjacent_Mnn_Mnt=out(outside),
            bonded_traction_Mnn_Mnt=out(bonded),
            bonded_correction_Mnn_Mnt=out(recovered),
            weak_traction_Mnn_Mnt=out(raw - outside - bonded),
            weak_balanced_Mnn_Mnt=out(raw - outside - bonded - recovered),
            weak_displacement_Mnn_Mnt=out(
                displacement_work - outside - bonded - recovered
            ),
            weak_interior_Mnn_Mnt=out(raw - inside - bonded - recovered),
            weak_equal_facets_Mnn_Mnt=out(raw - outside - bonded - counted),
        )
    return dict(
        window=list(window),
        area_mm2=area,
        paired_faces=len(sides[1]),
        shared_nodes=len(active),
        sides=results,
        equilibrated=flux,
    )


def global_fields(directory):
    run, m = verified_run(directory)
    xyz = np.zeros((len(m["nodes"]) + 1, 3))
    u = np.zeros_like(xyz)
    du = frd_nodal(directory / "base.frd", "DISP")
    for n, p in m["nodes"].items():
        xyz[int(n)] = p
        u[int(n)] = du[int(n)]
    groups = {
        g: np.array([m["elements"][str(e)] for e in v]) for g, v in m["sets"].items()
    }
    return run, m, xyz, u, groups


def evaluate(directory):
    if (directory / "mesh.json").exists():
        run, m, xyz, u, groups = global_fields(directory)
        local = m["input"]["local"]
        c = m["input"]["base"]["connection"]
        windows = list(enumerate(plate_windows(c, local)))
        tp = c["tp"]
        symmetric_model = bool(m["symmetry_y"])
        xy_bounds = (
            -local["plate_length"] / 2,
            local["plate_length"] / 2,
            0.0 if symmetric_model else -local["plate_width"] / 2,
            local["plate_width"] / 2,
        )
        material = local["steel_E"], local["steel_nu"]
        stresses = read_stresses(directory / "base.dat")
        gp = np.array([stresses[e] for e in m["sets"]["PLATE"]])
        fixed = set()
        source = run["output_sha256"]["frd"]
    else:
        rec, xyz, u, groups, material, fixed = read_patch(directory)
        xy_bounds = rec["plate_xy_bounds_mm"]
        symmetric_model = rec.get("symmetry_y", xy_bounds[2] == 0.0)
        if rec.get("transition_nodes") and not rec.get("conforming_section_collar"):
            raise ValueError(
                "Nodal recovery requires compatible interface test functions; use a uniform patch mesh"
            )
        windows = [("local", rec["window"])]
        tp = 2 * rec["cut"]["origin_mm"][2]
        gp = None
        source = rec["frd_sha256"]
        if rec.get("plate_gauss_dat_sha256"):
            dat = directory / "patch.dat"
            if sha256(dat.read_bytes()).hexdigest() != rec["plate_gauss_dat_sha256"]:
                raise ValueError("Changed printed plate stresses")
            stresses = read_stresses(dat, "PLATE")
            plate_ids = []
            in_plate = False
            for line in (directory / "patch.inp").read_text().splitlines():
                if line.startswith("*"):
                    in_plate = line == "*ELEMENT,TYPE=C3D10,ELSET=PLATE"
                elif in_plate:
                    plate_ids.append(int(line.split(",", 1)[0]))
            if set(stresses) != set(plate_ids):
                raise ValueError(
                    "Printed stresses do not cover the original patch plate elements"
                )
            gp = np.array([stresses[e] for e in plate_ids])
    return dict(
        solution_frd_sha256=source,
        qualified_for_design=False,
        windows={
            str(i): section(
                xyz,
                u,
                groups,
                material,
                w,
                tp,
                fixed,
                gp,
                symmetric=symmetric_model,
                xy_bounds=xy_bounds,
            )
            for i, w in windows
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(
        json.dumps(evaluate(a.directory), indent=2, allow_nan=False) + "\n"
    )
