"""Independent graded mesh of the uppermost millimetre of the R06 lateral butt weld."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

from .inspect_current import verified_run
from .lateral_cjp import upper_end
from .plane_cuts import SectionField
from .results import frd_nodal
from .rod_cut import shape
from .forces import EDGES


def graded_mesh(x, y, z, tf, tr, reach, h, flat, margin, target, edge_target=None):
    """Actual coplanar solids at the free end including the rib overhang and chamfer."""
    import gmsh

    if not 1 < margin < h - flat or flat <= 0 or reach <= flat:
        raise ValueError("The cut must be above the lower flat of the rib")
    length_at_lower_cut = flat + margin * (reach - flat) / (h - flat)
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal", 0)
        gmsh.option.setNumber("General.NumThreads", 1)
        gmsh.model.add("CJP")
        occ = gmsh.model.occ
        flange = occ.addBox(x - tf / 2, y - margin, z - margin, tf, margin, 2 * margin)
        pts = [
            occ.addPoint(x - tr / 2, a, b)
            for a, b in (
                (y, z - margin),
                (y + length_at_lower_cut, z - margin),
                (y + flat, z),
                (y, z),
            )
        ]
        lines = [occ.addLine(i, j) for i, j in zip(pts, pts[1:] + pts[:1])]
        face = occ.addPlaneSurface([occ.addCurveLoop(lines)])
        rib = next(i for dim, i in occ.extrude([(2, face)], tr, 0, 0) if dim == 3)
        _, mapping = occ.fragment([(3, flange)], [(3, rib)])
        occ.synchronize()

        def local_size(dim, tag, X, Y, Z, original):
            gap_z = max(0.0, Z - z, z - 1.0 - Z)
            size = min(2.5, target + 0.45 * math.hypot(Y - y, gap_z))
            if edge_target is not None:
                top_edge = math.hypot(Y - y, Z - z)
                side_edge = math.hypot(Y - y, abs(X - x) - min(tf, tr) / 2, gap_z)
                size = min(size, edge_target + 0.42 * min(top_edge, side_edge))
            return size

        gmsh.model.mesh.setSizeCallback(local_size)
        for key in (
            "Mesh.MeshSizeFromPoints",
            "Mesh.MeshSizeFromCurvature",
            "Mesh.MeshSizeExtendFromBoundary",
        ):
            gmsh.option.setNumber(key, 0)
        gmsh.model.mesh.generate(3)
        gmsh.model.mesh.setOrder(2)
        nt, raw, _ = gmsh.model.mesh.getNodes()
        nodes = dict(zip(map(int, nt), raw.reshape(-1, 3)))
        elements, groups = {}, []
        for volumes in mapping:
            group = []
            for dim, vol in volumes:
                types, ids, conn = gmsh.model.mesh.getElements(dim, vol)
                if list(types) != [11]:
                    raise ValueError("Expected C3D10 solids")
                for eid, row in zip(ids[0], conn[0].reshape(-1, 10)):
                    elements[int(eid)] = row[[0, 1, 2, 3, 4, 5, 6, 7, 9, 8]].tolist()
                    group.append(int(eid))
            groups.append(group)
        return nodes, elements, groups
    finally:
        gmsh.finalize()


def interpolate(xyz, u, points):
    """Recover quadratic parent displacement in the straight-sided flange or rib."""
    corners = xyz[:, :4]
    if any(
        not np.allclose(
            xyz[:, 4 + k], (corners[:, i] + corners[:, j]) / 2, atol=1e-7, rtol=0
        )
        for k, (i, j) in enumerate(EDGES)
    ):
        raise ValueError("Curved tetrahedron in the CJP interpolation domain")
    inv = np.linalg.inv((corners[:, 1:] - corners[:, :1]).transpose(0, 2, 1))
    lo, hi = corners.min(axis=1) - 1e-8, corners.max(axis=1) + 1e-8
    out = []
    for point in points:
        ids = np.flatnonzero(np.all((lo <= point) & (point <= hi), axis=1))
        b = np.einsum("ijk,ik->ij", inv[ids], point - corners[ids, 0])
        valid = (b.min(axis=1) >= -1e-8) & (b.sum(axis=1) <= 1 + 1e-8)
        if not valid.any():
            raise ValueError("Boundary outside the parent solid: " + str(point))
        w, _ = shape(b[valid])
        mapped = np.einsum("ij,ijk->ik", w, u[ids[valid]])
        if not np.allclose(mapped, mapped[0], rtol=0, atol=1e-8):
            raise ValueError("Parent traces disagree at a cut node")
        out.append(mapped[0])
    return out


def review(parent, directory, exe, library, joint, margin, target, edge_target=None):
    from .rib_weld_submodel import solve, reaction_balance

    run, m = verified_run(parent)
    c, local = m["input"]["base"]["connection"], m["input"]["local"]
    if (
        joint not in ("NM2", "NM4")
        or not 4 <= margin <= 15
        or not 0.05 <= target <= 2
        or (edge_target is not None and not 0.008 <= edge_target <= target)
        or not m.get("solid_rib_fillets")
        or not m["symmetry_y"]
    ):
        raise ValueError("Unsupported R06 CJP submodel")
    col = c["column"]
    tf = col["tf"]
    tr = c["flange_stiffener_t"]
    h = c["flange_stiffener_height"]
    flat = c["flange_stiffener_flat"]
    reach = (local["plate_width"] - col["bf"]) / 2
    x = (-1 if joint == "NM2" else 1) * (col["d"] - tf) / 2
    y, z = col["bf"] / 2, c["tp"] + h
    if (
        y - margin <= c["stiffener_t"] / 2 + c["rib_fillet_leg"]
        or h - margin <= c["rib_fillet_leg"]
        or sha256(exe.read_bytes()).hexdigest() != run["executable_sha256"]
    ):
        raise ValueError("Parent fixture, free surfaces or solver do not match")
    nodes, elements, groups = graded_mesh(
        x, y, z, tf, tr, reach, h, flat, margin, target, edge_target
    )
    boundary = {}
    parent_u = frd_nodal(parent / "base.frd", "DISP")
    for ids, solid in zip(groups, ("FLANGE1" if joint == "NM2" else "FLANGE2", joint)):
        group_nodes = sorted({n for i in ids for n in elements[i]})
        fixed = [
            n
            for n in group_nodes
            if abs(abs(nodes[n][2] - z) - margin) < 1e-7
            or abs(nodes[n][1] - (y - margin)) < 1e-7
        ]
        conn = np.array([m["elements"][str(e)] for e in m["sets"][solid]])
        xyz = np.array([[m["nodes"][str(n)] for n in row] for row in conn])
        sel = (xyz[:, :, 2].max(axis=1) >= z - margin - 1e-7) & (
            xyz[:, :, 2].min(axis=1) <= z + margin + 1e-7
        )
        u = np.array([[parent_u[n] for n in row] for row in conn[sel]])
        values = interpolate(xyz[sel], u, [nodes[n] for n in fixed])
        for n, v in zip(fixed, values):
            if n in boundary and not np.allclose(boundary[n], v, rtol=0, atol=1e-8):
                raise ValueError(
                    "A common interface node has conflicting boundary conditions"
                )
            boundary[n] = v
    E, nu = local["steel_E"], local["steel_nu"]
    disp = solve(
        directory, exe, library, nodes, elements, {"rib": []}, boundary, set(), E, nu
    )
    if max(np.linalg.norm(disp[n] - v) for n, v in boundary.items()) > 2e-6:
        raise ValueError("Imposed displacement not recovered")
    balance = reaction_balance(
        directory, nodes, boundary, set(), np.array([x, y, z - 0.5])
    )
    fields = []
    for ids in groups:
        conn = [elements[i] for i in ids]
        fields.append(
            SectionField(
                [[nodes[n] for n in row] for row in conn],
                [[disp[n] for n in row] for row in conn],
                E,
                nu,
            )
        )
    cut = upper_end(fields[1], fields[0], x, y, z, min(tf, tr), 1)
    expected = tr * (flat + (reach - flat) / (h - flat))
    if not math.isclose(
        cut["horizontal_cut"]["plus"]["area_mm2"], expected, rel_tol=1e-7
    ):
        raise ValueError("Free body does not span the entire rib tip")
    return dict(
        joint=joint,
        margin_mm=margin,
        target_mm=target,
        edge_target_mm=edge_target,
        nodes=len(nodes),
        cells=len(elements),
        reaction_balance=balance,
        cut=cut,
        parent_mesh=run["model_sha256"],
        parent_frd=run["output_sha256"]["frd"],
        solver_sha256=run["executable_sha256"],
        deck_sha256=sha256((directory / "weld.inp").read_bytes()).hexdigest(),
        frd_sha256=sha256((directory / "weld.frd").read_bytes()).hexdigest(),
        qualified_for_design=False,
    )


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("parent", type=Path)
    a.add_argument("directory", type=Path)
    a.add_argument("--joint", choices=["NM2", "NM4"], required=True)
    a.add_argument("--target", type=float, required=True)
    a.add_argument("--edge-target", type=float)
    a.add_argument("--margin", type=float, required=True)
    a.add_argument("--executable", type=Path, required=True)
    a.add_argument("--library-dir", type=Path)
    p = a.parse_args()
    result = review(
        p.parent,
        p.directory,
        p.executable,
        p.library_dir,
        p.joint,
        p.margin,
        p.target,
        p.edge_target,
    )
    (p.directory / "results.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
