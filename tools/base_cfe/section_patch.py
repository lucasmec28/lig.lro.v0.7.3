"""Nested C3D10 submodels of physical R06 sections, retaining physical contact pairs."""

import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
import re
from pathlib import Path
import subprocess

import numpy as np

from .anchor_equilibrium import at_origin
from .contact_actions import read_pairs
from .deck import TET_FACES
from .section_study import plate_windows
from .curved_plate_window import checked_window
from .plane_cuts import SectionField
from .forces import EDGES
from .inspect_current import verified_run
from .lateral_cjp import upper_end
from .results import frd_nodal
from .run import confirms_pardiso
from .rod_cut import RodCut, shape
from .boundary_transfer import boundary_values, cylinder_edge_nodes, cylinder_faces
from .grade_root import grade_root
from .strip_balance import symmetry_work

CORNERS = np.eye(4)
TETRA = np.vstack([CORNERS, [(CORNERS[a] + CORNERS[b]) / 2 for a, b in EDGES]])
OCTANTS = (
    (0, 4, 6, 7),
    (4, 1, 5, 8),
    (6, 5, 2, 9),
    (7, 8, 9, 3),
    (4, 9, 6, 7),
    (4, 9, 7, 8),
    (4, 9, 8, 5),
    (4, 9, 5, 6),
)
FACE6 = [
    (
        *f,
        *(
            4 + next(i for i, e in enumerate(EDGES) if set(e) == {a, b})
            for a, b in zip(f, (f[1], f[2], f[0]))
        ),
    )
    for f in TET_FACES
]
GROUPS = ("A4", "A4_LOWER_NUT", "PLATE", "GROUT")


def reference_children(level):
    children = [CORNERS]
    for _ in range(level):
        finer = []
        for verts in children:
            for pattern in OCTANTS:
                v = (TETRA @ verts)[list(pattern)]
                if np.linalg.det(v[1:, 1:] - v[:1, 1:]) < 0:
                    v = v[[0, 2, 1, 3]]
                finer.append(v)
        children = finer
    return children


def template(level, denom):
    children = reference_children(level)
    # Integer coefficients give identical keys from neighbouring curved C3D10
    # elements. They also preserve distinct coincident nodes across contact.
    points, locations, templates = {}, [], []
    for v in children:
        local = []
        for bary in TETRA @ v:
            key = tuple(bary)
            if key not in points:
                points[key] = len(locations)
                locations.append(bary)
            local.append(points[key])
        faces = []
        for cf, face in enumerate(TET_FACES):
            missing = np.where(np.all(v[list(face)] == 0, axis=0))[0]
            if len(missing):
                pf = next(i for i, f in enumerate(TET_FACES) if missing[0] not in f)
                faces.append((pf, cf))
        templates.append((local, faces))
    weights = shape(np.array(locations)[:, 1:])[0]
    return weights, np.rint(denom * weights).astype(int), templates, np.array(locations)


def flatten_constraints(equations):
    """Substitute dependent quadratic trace DOFs into the coarsest trace."""
    completed = {}

    def expand(n, active):
        if n in active:
            raise ValueError("Cyclic hanging-node constraint")
        if n in completed:
            return completed[n]
        coefficients = defaultdict(float)
        for master, weight in equations[n].items():
            if master in equations:
                for free, factor in expand(master, active | {n}).items():
                    coefficients[free] += weight * factor
            else:
                coefficients[master] += weight
        terms = {master: w for master, w in coefficients.items() if abs(w) > 1e-14}
        if not np.isclose(sum(terms.values()), 1.0, rtol=0, atol=1e-12):
            raise ValueError("Hanging-node trace lost its partition of unity")
        completed[n] = terms
        return terms

    for node in equations:
        expand(node, set())
    return completed


def transition_equations(transitions, *, nested=False):
    """Quadratic continuity on coarse/fine triangle interfaces in reference coordinates."""
    equations = {}
    for faces in transitions.values():
        low, high = sorted(faces, key=lambda f: f[0])
        coarse = low[1]
        coarse_nodes = {n for tri, bary in coarse for n in tri}
        fine = {
            n: pt
            for tri, bary in high[1]
            for n, pt in zip(tri, bary)
            if n not in coarse_nodes
        }
        for tri, bary in coarse:
            c = bary[:3, :2]
            for node, pos in list(fine.items()):
                b1, b2 = np.linalg.solve((c[1:] - c[0]).T, pos[:2] - c[0])
                b = np.array([1 - b1 - b2, b1, b2])
                if b.min() < -1e-9:
                    continue
                weights = np.r_[b * (2 * b - 1), 4 * b * np.roll(b, -1)]
                coeff = {n: float(w) for n, w in zip(tri, weights) if abs(w) > 1e-12}
                if node in equations and equations[node] != coeff:
                    raise ValueError(
                        "Inconsistent constraint on a shared transition edge"
                    )
                equations[node] = coeff
                del fine[node]
        if fine:
            raise ValueError("Hanging nodes outside the coarse trace")
    if set(equations) & {q for masters in equations.values() for q in masters}:
        if nested:
            return flatten_constraints(equations)
        raise ValueError("Chained hanging-node constraints")
    return equations


def patch_mesh(
    model,
    disp,
    radius,
    height,
    level,
    window=None,
    focused=False,
    tip=None,
    radial_nodes=None,
    capture_cut=False,
    root_pass=False,
    full_hardware=False,
    refine_span=False,
    complete_web_rib=False,
    section_collar=False,
    buffer_section=False,
    refine_vertical_fillet=False,
):
    xyz = np.zeros((len(model["nodes"]) + 1, 3))
    u = np.zeros_like(xyz)
    for n, pt in model["nodes"].items():
        xyz[int(n)] = pt
        u[int(n)] = disp[int(n)]
    anchor = next(a for a in model["preparation"]["anchors"] if a["id"] == "A4")
    x, y = anchor["x"], anchor["y"]
    names = (
        GROUPS
        if window is None and tip is None and not full_hardware
        else model["sets"]
    )
    groups = {
        g: np.array([model["elements"][str(e)] for e in model["sets"][g]])
        for g in names
    }
    tp = model["input"]["base"]["connection"]["tp"]
    if complete_web_rib:
        rib, weld = ("NA2", "W_NA2_P") if window[3] > 0 else ("NA1", "W_NA1_M")
        top_of_rib = xyz[groups[rib], 2].max()
    rows = []
    selected_groups = []
    outside = []
    for group, conn in groups.items():
        centers = xyz[conn[:, :4]].mean(axis=1)
        if root_pass:
            use = np.ones(len(conn), dtype=bool)
        elif tip is not None:
            x_tip, y_tip, top, extent = tip
            # Both mating parts, including the complete free rib cap on the +y side.
            use = (
                (abs(centers[:, 0] - x_tip) < extent + radius)
                & (centers[:, 1] > y_tip - radius)
                & (abs(centers[:, 2] - top) < height)
            )
        elif full_hardware:
            top = (
                tp
                + model["input"]["base"]["connection"]["anchor_washer_t"]
                + model["assembly"]["nut_height"]
            )
            use = (
                (abs(centers[:, 0] - x) < radius)
                & (abs(centers[:, 1] - y) < radius)
                & (centers[:, 2] > -height)
                & (centers[:, 2] < top + 2.0)
            )
            if group in ("A4_WASHER", "A4_NUT") and not np.all(use):
                raise ValueError("The outer cut would truncate the upper hardware")
        elif window is None:
            use = (np.hypot(centers[:, 0] - x, centers[:, 1] - y) < radius) & (
                abs(centers[:, 2]) < height
            )
        else:
            _, axis, level_mm, lo, hi = window
            if complete_web_rib or buffer_section:
                # Retain every cell touching the buffered control region. A
                # centroid cut can remove a corner of a coarse plate element
                # intersecting the far face used to check the whole weld.
                corners = xyz[conn[:, :4]]
                bezier = 2 * xyz[conn[:, 4:]] - corners[:, np.asarray(EDGES)].mean(
                    axis=2
                )
                lower = np.minimum(corners.min(axis=1), bezier.min(axis=1))
                upper = np.maximum(corners.max(axis=1), bezier.max(axis=1))
                box_low = np.empty(3)
                box_high = np.empty(3)
                box_low[axis], box_high[axis] = level_mm - radius, level_mm + radius
                box_low[1 - axis], box_high[1 - axis] = lo - radius, hi + radius
                box_low[2] = -height
                box_high[2] = (top_of_rib if complete_web_rib else tp) + height
                use = np.all((upper >= box_low) & (lower <= box_high), axis=1)
                if complete_web_rib and group in (rib, weld) and not np.all(use):
                    raise ValueError(
                        "The patch does not include the complete rib and weld"
                    )
            else:
                along = centers[:, 1 - axis]
                use = (
                    (abs(centers[:, axis] - level_mm) < radius)
                    & (along > lo - radius)
                    & (along < hi + radius)
                    & (centers[:, 2] > -height)
                    & (centers[:, 2] < tp + height)
                )
        rows.extend(conn[use])
        selected_groups.extend([group] * sum(use))
        outside.append(conn[~use, :4])
    cell_levels = [level] * len(rows)
    if refine_vertical_fillet:
        # Keep the full vertical fillet and a surrounding element ring on the
        # fine level. Interfaces between levels lie outside the measured throat.
        wing = 1 if window[3] > 0 else -1
        flange_face = model["input"]["base"]["connection"]["column"]["d"] / 2
        leg = model["solid_rib_fillets"]["leg_mm"]
        weld_corners = groups[weld][:, :4]
        distance = wing * xyz[weld_corners, 0] - flange_face
        vertical_cells = weld_corners[distance.min(axis=1) <= leg + 1e-7]
        if not len(vertical_cells):
            raise ValueError("No vertical fillet cells in the complete web-rib submodel")
        touching = np.isin(np.asarray(rows)[:, :4], np.unique(vertical_cells)).any(axis=1)
        cell_levels = np.where(touching, level, level - 1).tolist()
    elif root_pass:
        # The starting mesh is uniformly subdivided once. Subdivide its cells
        # again only in successive bands around the actual welded/contact line.
        v = xyz[np.asarray(rows)[:, :4]]
        lower, upper = v.min(axis=1), v.max(axis=1)
        axis, cut = window[1:3]
        levels = np.zeros(len(rows), dtype=int)
        bands = (1.0, 1e-7) if section_collar else (2.0, 0.45)
        for refine, band in enumerate(bands[:level], 1):
            active = (
                (lower[:, axis] <= cut + band)
                & (upper[:, axis] >= cut - band)
                & (lower[:, 2] <= tp + band)
                & (upper[:, 2] >= tp - band)
            )
            if section_collar:
                lo, hi = window[3:5]
                active = (
                    (lower[:, axis] <= cut + band)
                    & (upper[:, axis] >= cut - band)
                    & (lower[:, 1 - axis] <= hi + band)
                    & (upper[:, 1 - axis] >= lo - band)
                    & (lower[:, 2] <= tp + band)
                    & (upper[:, 2] >= -band)
                )
            levels[active] = refine
        if section_collar and level == 2:
            # Keep one intermediate ring of conforming edges between H1 and H3.
            corners = np.asarray(rows)[:, :4]
            fine_nodes = np.unique(corners[levels == 2])
            ring = np.isin(corners, fine_nodes).any(axis=1)
            levels[ring] = np.maximum(levels[ring], 1)
        cell_levels = levels.tolist()
    elif focused:
        if level < 1:
            raise ValueError("Focused subdivision needs at least one level")
        for i, row in enumerate(rows):
            vertices = xyz[row[:4]]
            if tip is not None:
                _, plane, top, _ = tip
                near = (
                    vertices[:, 1].min() <= plane + 2
                    and vertices[:, 1].max() >= plane - 2
                    and vertices[:, 2].min() <= top + 2
                    and vertices[:, 2].max() >= top - 3
                )
            elif window is None:
                near = (
                    vertices[:, 2].min() <= 1.0
                    and vertices[:, 2].max() >= -1.0
                    and np.min(np.hypot(vertices[:, 0] - x, vertices[:, 1] - y))
                    <= anchor["pitch_diameter"] / 2 + 2.0
                )
            else:
                _, axis, cut, lo, hi = window
                if section_collar:
                    near = (
                        vertices[:, axis].min() <= cut + 1e-7
                        and vertices[:, axis].max() >= cut - 1e-7
                        and vertices[:, 1 - axis].min() <= hi + 1e-7
                        and vertices[:, 1 - axis].max() >= lo - 1e-7
                        and vertices[:, 2].min() <= tp + 1e-7
                        and vertices[:, 2].max() >= -1e-7
                    )
                else:
                    near = (
                        vertices[:, axis].min() <= cut + 2.0
                        and vertices[:, axis].max() >= cut - 2.0
                        and vertices[:, 2].min() <= tp + 2.0
                        and vertices[:, 2].max() >= tp - 2.0
                    )
            if refine_span and selected_groups[i] == "A4":
                washer_t = model["input"]["base"]["connection"]["anchor_washer_t"]
                near = near or (
                    vertices[:, 2].min() <= tp + 0.875 * washer_t
                    and vertices[:, 2].max() >= tp + 0.125 * washer_t
                )
            if not near:
                cell_levels[i] = level - 1
    boundary = {}
    transitions = {}
    for i, row in enumerate(rows):
        for face, ids in enumerate(TET_FACES):
            key = tuple(sorted(row[list(ids)]))
            if key in boundary:
                other, of = boundary.pop(key)
                if cell_levels[other] != cell_levels[i]:
                    transitions[other, of] = key
                    transitions[i, face] = key
            else:
                boundary[key] = (i, face)
    outer_verts = {n for key in boundary for n in key}
    artificial = set()
    for conn in outside:
        near = np.isin(conn, list(outer_verts)).sum(axis=1) >= 3
        for row in conn[near]:
            for f in TET_FACES:
                key = tuple(sorted(row[list(f)]))
                if key in boundary:
                    artificial.add(boundary[key])
    # Face geometry was imprinted onto both contact bodies before the parent
    # nodes were separated. Pair the complete original triangle, never its centroid.
    tagged = {}
    active = []
    for pair in model["contact_pairs"]:
        names = (pair["slave"], pair["master"])
        surfaces = []
        for name in names:
            face_map = {}
            for tri in model["faces"][name]:
                key = tuple(sorted(tri[:3]))
                if key in boundary:
                    coords = tuple(sorted(tuple(np.round(xyz[n], 8)) for n in tri[:3]))
                    face_map[coords] = boundary[key]
            surfaces.append(face_map)
        common = surfaces[0].keys() & surfaces[1].keys()
        if common:
            active.append(names)
        for name, side_map in zip(names, surfaces):
            for geom, face in side_map.items():
                if geom in common:
                    tagged[face] = name
                else:
                    artificial.add(face)
    if root_pass:
        for tri in model["faces"]["INHERITED_CUT"]:
            artificial.add(boundary[tuple(sorted(tri[:3]))])
    # The patch must enclose the complete shank circumference in the cut plane.
    # All exterior nodes of this buried region are contacts or artificial cuts.
    if (
        window is None
        and tip is None
        and not full_hardware
        and set(boundary.values()) != artificial | tagged.keys()
    ) or artificial & tagged.keys():
        raise ValueError(
            "Unclassified or ambiguous free surface in the interior A4 patch"
        )
    # Remaining original free surfaces carry no traction. Reflection is handled
    # separately below. No global load, fixed support or bottom tie may be truncated.
    for name in ("FIXED", "COLUMN_TOP", "A2_BOTTOM", "A4_BOTTOM"):
        if any(
            tuple(sorted(tri[:3])) in boundary for tri in model["faces"].get(name, [])
        ):
            raise ValueError(
                "Loaded or supported parent boundary in the patch: " + name
            )
    denom = 2 ** (2 * (level + 1))
    templates_by_level = {k: template(k, denom) for k in set(cell_levels)}
    transition_geometry = defaultdict(list)
    cache, coordinates, parent_u = {}, [np.zeros(3)], [np.zeros(3)]
    cells, sets, facets, spc = [], defaultdict(list), defaultdict(list), set()
    cylinder_lookup = {}
    physical_cylinders = {}
    if radial_nodes is not None:
        anchors = [
            a["id"] for a in model["preparation"]["anchors"] if a["id"] in groups
        ]
        for aid in anchors:
            for group in (aid, aid + "_LOWER_NUT", aid + "_NUT", aid + "_WASHER", "PLATE", "GROUT"):
                if group not in groups:
                    continue
                for radius, triangles in cylinder_faces(model, group, aid).items():
                    physical_cylinders.setdefault(group, {})[aid, radius] = triangles
        for group, surfaces in physical_cylinders.items():
            cylinder_lookup[group] = {
                tuple(sorted(tri[:3])): key
                for key, tris in surfaces.items()
                for tri in tris
            }
            radial_nodes[group] = {}
    for i, (row, group) in enumerate(zip(rows, selected_groups)):
        cylinders = {}
        if group in cylinder_lookup:
            for pf, face in enumerate(TET_FACES):
                radius = cylinder_lookup[group].get(tuple(sorted(row[list(face)])))
                if radius is not None:
                    cylinders[pf] = radius
        this_level = cell_levels[i]
        weights, integers, templates, bary = templates_by_level[this_level]
        trace = {}
        mapped = []
        for j, coefficients in enumerate(integers):
            mask = coefficients != 0
            key = tuple(sorted(zip(row[mask], coefficients[mask])))
            if key not in cache:
                cache[key] = len(coordinates)
                coordinates.append(weights[j] @ xyz[row])
                parent_u.append(weights[j] @ u[row])
            mapped.append(cache[key])
        for local, faces in templates:
            ids = [mapped[j] for j in local]
            cells.append(ids)
            eid = len(cells)
            sets[group].append(eid)
            for pf, cf in faces:
                if pf in cylinders:
                    for n in FACE6[cf]:
                        radial_nodes[group][ids[n]] = cylinders[pf]
                if (i, pf) in transitions:
                    key = transitions[i, pf]
                    columns = [list(row[:4]).index(n) for n in key]
                    ns = [ids[a] for a in FACE6[cf]]
                    coords = bary[[local[a] for a in FACE6[cf]]][:, columns]
                    trace.setdefault(key, []).append((ns, coords))
                if (i, pf) in artificial:
                    spc.update(ids[a] for a in FACE6[cf])
                    if capture_cut:
                        facets["INHERITED_CUT"].append((eid, cf + 1))
                elif (i, pf) in tagged:
                    facets[tagged[i, pf]].append((eid, cf + 1))
        for key, data in trace.items():
            transition_geometry[key].append((this_level, data))
    equations = transition_equations(transition_geometry, nested=root_pass)
    if radial_nodes is not None and window is not None:
        # A cut at a plate edge may retain a node or edge of a cylinder without
        # retaining any of its incident surface facets. Use parent connectivity.
        supports = {
            node: tuple(n for n, _ in key) for key, node in cache.items() if node in spc
        }
        conn = np.asarray(cells)
        for group in radial_nodes.keys() & sets.keys():
            ids = np.intersect1d(
                np.unique(conn[np.asarray(sets[group]) - 1]), list(spc)
            )
            radial_nodes[group].update(
                cylinder_edge_nodes(
                    physical_cylinders[group], {n: supports[n] for n in ids}
                )
            )
    coordinates, parent_u = np.array(coordinates), np.array(parent_u)
    for n, masters in equations.items():
        ids = list(masters)
        w = np.array(list(masters.values()))
        if not np.allclose(
            w @ coordinates[ids], coordinates[n], rtol=0, atol=1e-9
        ) or not np.allclose(w @ parent_u[ids], parent_u[n], rtol=0, atol=1e-9):
            raise ValueError(
                "Incorrect quadratic geometry or displacement on a transition"
            )
    return (
        coordinates,
        parent_u,
        np.array(cells),
        sets,
        facets,
        sorted(spc),
        active,
        anchor,
        equations,
    )


def fine_root_mesh(
    model,
    disp,
    radius,
    height,
    level,
    window,
    *,
    section_collar=False,
    buffer_section=False,
):
    """Keep the original physical domain and re-refine the uniformly divided mesh."""
    xyz, u, cells, groups, faces, _, pairs, _, _ = patch_mesh(
        model,
        disp,
        radius,
        height,
        1,
        window,
        capture_cut=True,
        buffer_section=buffer_section,
    )
    inherited = dict(
        model,
        nodes={str(i): p for i, p in enumerate(xyz) if i},
        elements={str(i): c for i, c in enumerate(cells, 1)},
        sets=groups,
        contact_pairs=[dict(slave=s, master=m) for s, m in pairs],
        faces={
            name: [cells[e - 1, FACE6[f - 1]] for e, f in facets]
            for name, facets in faces.items()
        },
    )
    return patch_mesh(
        inherited,
        u,
        radius,
        height,
        level,
        window,
        root_pass=True,
        section_collar=section_collar,
    )


def condensed_reactions(nodal, equations, prescribed, symmetry):
    """Transpose of the displacement interpolation, i.e. virtual-work transfer.

    CCX writes element nodal forces before condensation. Hanging nodes whose
    DOF already has a prescribed value have no equation for that DOF in the deck.
    The other hanging DOFs contribute to their masters, including supported ones.
    """
    values = np.array(nodal, dtype=float, copy=True)
    fixed = np.zeros_like(values, dtype=bool)
    fixed[list(prescribed), :] = True
    fixed[list(symmetry), 1] = True
    for slave, masters in equations.items():
        active = ~fixed[slave]
        for master, weight in masters.items():
            values[master, active] += weight * values[slave, active]
        values[slave, active] = 0
    return np.where(fixed, values, 0.0)


def patch_binary(exe, parent_hash, explicit_hash, env):
    digest = sha256(exe.read_bytes()).hexdigest()
    if digest == parent_hash and explicit_hash is None:
        return digest
    if digest != explicit_hash:
        raise ValueError("Use the parent solver executable or pin the patch executable SHA-256")
    result = subprocess.run([str(exe), "-v"], env=env, capture_output=True, text=True, timeout=10)
    if result.returncode not in (0, 201) or not re.search(r"\bVersion\s+2\.24\b", result.stdout):
        raise ValueError("The alternate patch solver must be CalculiX 2.24")
    return digest



def window_box(model, index, radius, height):
    boxes = (
        [model["section_box"], *model.get("inner_section_boxes", [])]
        if "section_box" in model
        else []
    )
    box = next(
        (
            b
            for b in boxes
            if b["window"] == index and b["margin_mm"] == radius == height
        ),
        None,
    )
    if index is not None and max(radius, height) > 9 and box is None:
        raise ValueError("An extended section needs an explicit matching physical box")
    return box


def solve(
    parent,
    directory,
    exe,
    library,
    radius,
    height,
    level,
    window_id=None,
    focused=False,
    joint=None,
    reuse=False,
    boundary_parent=None,
    linear_solver="SPOOLES",
    root_grading=0.0,
    fine_root=False,
    full_hardware=False,
    refine_span=False,
    complete_web_rib=False,
    match_cylinders=False,
    section_mesh=None,
    section_collar=False,
    buffer_section=False,
    refine_vertical_fillet=False,
    patch_executable_sha256=None,
):
    if (
        level not in (range(4) if joint or section_collar else range(3))
        or (
            joint is not None
            and (
                joint not in ("NM2", "NM4")
                or window_id is not None
                or not (4 <= radius <= 16 and 4 <= height <= 16)
            )
        )
        or not np.isfinite([radius, height]).all()
        or (
            joint is None
            and window_id is None
            and not full_hardware
            and not (12 <= radius <= 20 and 8 <= height <= 16)
        )
        or (
            window_id is not None
            and not (0 <= window_id < 11 and 2 <= radius and 2 <= height
                     and (max(radius,height) <= 9 or (section_mesh is not None and radius == height and level == 0)))
        )
    ):
        raise ValueError("Section or mesh parameters outside the R06 benchmark range")
    if refine_span and not (full_hardware and focused):
        raise ValueError(
            "Free shank refinement needs the complete upper hardware and a focused mesh"
        )
    if complete_web_rib and (
        window_id not in (9, 10) or radius < 8 or fine_root or full_hardware or joint
    ):
        raise ValueError(
            "The complete web-rib control requires window 9 or 10 and at least 8 mm lateral margin"
        )
    if refine_vertical_fillet and (not complete_web_rib or level != 2 or focused or section_collar):
        raise ValueError("Vertical-fillet refinement requires the two-level complete web-rib domain")
    if full_hardware and (
        window_id is not None
        or joint
        or boundary_parent
        or not (21 <= radius <= 28 and 12 <= height <= 22)
    ):
        raise ValueError("Invalid A4 full-hardware domain or boundary transfer")
    run, m = verified_run(parent)
    geometry_hash = run["model_sha256"]
    if section_mesh is not None:
        if boundary_parent or window_id is None or fine_root or root_grading:
            raise ValueError(
                "An independent plate mesh needs one verified global boundary source"
            )
        boundary_parent = parent
        m = json.loads(section_mesh.read_text())
        if not m.get("aligned_plate_sections") or m["minimum_jacobian"] <= 0:
            raise ValueError("Expected an aligned positive-Jacobian plate mesh")
        geometry_hash = sha256(
            json.dumps(m, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    box = window_box(m,window_id,radius,height)
    if (
        m["assembly"]["shear_path"] != "anchor_bearing"
        or not m.get("solid_rib_fillets")
        or m["input"]["base"]["connection"]["tp"] != 25.0
        or m["assembly"]["lower_nut_diameter"] != 30.0
    ):
        raise ValueError("This patch requires the R06 synthetic fixture")
    c, local = m["input"]["base"]["connection"], m["input"]["local"]
    symmetric_model = m["symmetry_y"]
    window = None if window_id is None else list(plate_windows(c, local))[window_id]
    if buffer_section and window is None:
        raise ValueError("A buffered cut requires a plate window")
    if section_collar and not (window and focused and m.get("aligned_plate_sections")):
        raise ValueError(
            "Full-thickness refinement needs an aligned window and a focused subdivision"
        )
    tip = None
    if joint:
        column = c["column"]
        flange = "FLANGE1" if joint == "NM2" else "FLANGE2"
        x = (-1 if joint == "NM2" else 1) * (column["d"] - column["tf"]) / 2
        y = column["bf"] / 2
        tip = (
            x,
            y,
            c["tp"] + c["flange_stiffener_height"],
            max(column["tf"], c["flange_stiffener_t"]) / 2,
        )
    if match_cylinders and boundary_parent is None:
        raise ValueError(
            "Cylinder trace matching requires an independent boundary source"
        )
    radial_nodes = (
        {}
        if boundary_parent is not None
        and (match_cylinders or (window is None and tip is None))
        else None
    )
    parent_disp = (
        defaultdict(lambda: (0.0, 0.0, 0.0))
        if section_mesh is not None
        else frd_nodal(parent / "base.frd", "DISP")
    )
    if section_collar and level == 3:
        # R09 windows 3 and 5 lie away from all anchor cylinders. Verify that
        # the inherited, subdivided boundary has no such contact pair.
        if window_id not in (3, 5) or complete_web_rib:
            raise ValueError(
                "Nested section refinement is only defined for windows 3 and 5"
            )
        mesh = fine_root_mesh(
            m,
            parent_disp,
            radius,
            height,
            2,
            window,
            section_collar=True,
            buffer_section=buffer_section,
        )
        if any(
            {"A2", "A4"}.intersection(name.split("_"))
            for pair in mesh[6]
            for name in pair
        ):
            raise ValueError("Nested section refinement touches an anchor contact")
    elif fine_root:
        if (
            window_id not in (9, 10)
            or level not in (1, 2)
            or focused
            or root_grading
            or boundary_parent
        ):
            raise ValueError(
                "Fine root study needs the unchanged parent C contour and a web-rib window"
            )
        mesh = fine_root_mesh(m, parent_disp, radius, height, level, window)
    else:
        mesh = patch_mesh(
            m,
            parent_disp,
            radius,
            height,
            level,
            window,
            focused,
            tip,
            radial_nodes,
            full_hardware=full_hardware,
            refine_span=refine_span,
            complete_web_rib=complete_web_rib,
            section_collar=section_collar,
            buffer_section=buffer_section,
            refine_vertical_fillet=refine_vertical_fillet,
        )
    xyz, global_u, cells, sets, facets, spc, pairs, anchor, equations = mesh
    box_audit = None
    if box:
        if buffer_section or complete_web_rib:
            raise ValueError(
                "A fitted box uses its imprinted faces and centroid selection"
            )
        pmin, pmax = np.asarray(box["bounds_mm"])
        positions = xyz[spc]
        plane_distances = np.column_stack(
            (abs(positions - pmin), abs(positions - pmax))
        )
        error = plane_distances.min(axis=1).max()
        ids = np.unique(cells[np.array(sets["PLATE"]) - 1])
        if (
            error > 1e-6
            or np.min(xyz[ids] - pmin) < -1e-6
            or np.min(pmax - xyz[ids]) < -1e-6
        ):
            raise ValueError("The prescribed cut is not the specified physical box")
        box_audit = dict(
            bounds_mm=box["bounds_mm"],
            max_cut_node_distance_mm=float(error),
            cut_nodes_on_each_plane=(plane_distances < 1e-6).sum(axis=0).tolist(),
        )
    if section_collar:
        _, normal, pos, low, high = window
        on_plane = (
            (abs(xyz[:, normal] - pos) < 1e-7)
            & (xyz[:, 1 - normal] >= low - 1e-7)
            & (xyz[:, 1 - normal] <= high + 1e-7)
            & (xyz[:, 2] >= -1e-7)
            & (xyz[:, 2] <= c["tp"] + 1e-7)
        )
        if any(
            on_plane[n] or any(on_plane[j] for j in masters)
            for n, masters in equations.items()
        ):
            raise ValueError(
                "A hanging-node constraint intersects the section test function"
            )
    if complete_web_rib:
        wing = 1 if window_id == 10 else -1
        rib, weld = ("NA2", "W_NA2_P") if wing > 0 else ("NA1", "W_NA1_M")
        if any(np.isin(cells[np.array(sets[g]) - 1], spc).any() for g in (rib, weld)):
            raise ValueError(
                "An artificial prescribed displacement acts inside the complete rib or weld"
            )
    del parent_disp, mesh
    grading = None
    if root_grading:
        if window_id not in (9, 10):
            raise ValueError("Root grading requires one of the two web-rib windows")
        xyz, grading = grade_root(
            xyz, cells, sets, spc, equations, window, root_grading
        )
    source_run = run
    imposed = global_u.copy()
    mapping = {}
    if boundary_parent is not None:
        source_run, source_model = verified_run(boundary_parent)
        for key in ("leg_mm", "upper_washer_gap_mm"):
            if m["solid_rib_fillets"][key] != source_model["solid_rib_fillets"][key]:
                raise ValueError("Different physical weld or washer gap: " + key)
        for key in (
            "input",
            "assembly",
            "contact_pairs",
            "symmetry_y",
            "formulation",
            "idealizations",
        ):
            if m[key] != source_model[key]:
                raise ValueError(
                    "Different physical problem in boundary parent: " + key
                )
        for key in ("contact_method", "normal_penalty_N_per_mm3", "executable_sha256"):
            if run[key] != source_run[key]:
                raise ValueError("Incompatible parent analysis: " + key)
        other_u = frd_nodal(boundary_parent / "base.frd", "DISP")
        imposed[spc], mapping = boundary_values(
            source_model, other_u, xyz, cells, sets, spc, radial_nodes
        )
        # Trace DOFs on a coarse/fine intersection use the same quadratic
        # interpolation as the interior MPC, also when the source mesh differs.
        fixed_nodes = set(spc)
        changes = []
        for node, masters in equations.items():
            if node in fixed_nodes:
                if not masters.keys() <= fixed_nodes:
                    raise ValueError("Incomplete prescribed coarse trace")
                new_value = sum(weight * imposed[n] for n, weight in masters.items())
                changes.append(float(np.linalg.norm(imposed[node] - new_value)))
                imposed[node] = new_value
        mapping["max_constraint_projection_mm"] = max(changes, default=0.0)
        del source_model, other_u
    symmetry = (
        set(np.flatnonzero(abs(xyz[:, 1]) < 1e-8)) - {0} - set(spc)
        if m["symmetry_y"]
        else set()
    )
    local = m["input"]["local"]
    lines = ["*HEADING", "R06 physical section submodel", "*NODE"]
    lines.extend(
        f"{i},{p[0]:.14g},{p[1]:.14g},{p[2]:.14g}" for i, p in enumerate(xyz) if i
    )
    for group, ids in sets.items():
        lines.append("*ELEMENT,TYPE=C3D10,ELSET=" + group)
        lines.extend(str(i) + "," + ",".join(map(str, cells[i - 1])) for i in ids)
        material = "grout" if group == "GROUT" else "steel"
        lines.extend(
            [
                "*MATERIAL,NAME=M_" + group,
                "*ELASTIC",
                f"{local[material + '_E']},{local[material + '_nu']}",
                "*SOLID SECTION,ELSET=" + group + ",MATERIAL=M_" + group,
            ]
        )
    for name, faces in facets.items():
        lines.append("*SURFACE,NAME=" + name)
        lines.extend(f"{eid},S{f}" for eid, f in faces)
    for i, (slave, master) in enumerate(pairs):
        lines.extend(
            [
                f"*CONTACT PAIR,INTERACTION=PAIR{i},TYPE=SURFACE TO SURFACE",
                slave + "," + master,
                f"*SURFACE INTERACTION,NAME=PAIR{i}",
                "*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR",
                str(run["normal_penalty_N_per_mm3"]),
            ]
        )
    prescribed = set(spc)
    for node, masters in equations.items():
        for dof in (1, 2, 3):
            fixed = prescribed | symmetry if dof == 2 else prescribed
            if node in fixed:
                if not set(masters) <= fixed:
                    raise ValueError(
                        "Hanging boundary node has an unconstrained coarse trace"
                    )
                continue
            data = [(node, dof, 1.0)] + [(n, dof, -w) for n, w in masters.items()]
            lines.extend(["*EQUATION", str(len(data))])
            for k in range(0, len(data), 4):
                lines.append(
                    ",".join(f"{n},{j},{w:.14g}" for n, j, w in data[k : k + 4])
                )
    if linear_solver not in ("SPOOLES", "PARDISO", "ITERATIVE CHOLESKY"):
        raise ValueError("Unknown patch solver")
    static = (
        "*STATIC,SOLVER=" + linear_solver
    )
    lines.extend(["*STEP,NLGEOM=NO,INC=100", static, "1.,1.,1e-6,1.", "*BOUNDARY"])
    lines.extend(f"{n},2,2,0." for n in sorted(symmetry))
    for n in spc:
        lines.extend(
            f"{n},{j},{j},{value:.13g}" for j, value in enumerate(imposed[n], 1)
        )
    lines.extend(["*NODE FILE,FREQUENCY=999", "U,RF"])
    if section_collar:
        lines.extend(["*EL PRINT,ELSET=PLATE,FREQUENCY=999", "S"])
    for slave, master in pairs:
        lines.extend(
            [f"*CONTACT PRINT,SLAVE={slave},MASTER={master},FREQUENCY=999", "CF"]
        )
    lines.append("*END STEP")
    deck = directory / "patch.inp"
    content = ("\n".join(lines) + "\n").encode()
    # Large global dictionaries and per-line strings are unnecessary during the
    # external sparse solve, when peak memory is governed by contact allocation.
    del lines, m
    env = dict(os.environ, OMP_NUM_THREADS="2", CCX_NPROC_RESULTS="2")
    if library:
        env["LD_LIBRARY_PATH"] = str(library)
    digest = patch_binary(exe, run["executable_sha256"], patch_executable_sha256, env)
    if reuse and digest != run["executable_sha256"]:
        prior = directory / "results.json"
        if not prior.is_file() or json.loads(prior.read_text()).get("solver_sha256") != digest:
            raise ValueError("Unrecorded alternate binary for the reused patch")
    if reuse:
        saved = deck.read_bytes()
        if (
            window is None
            and tip is None
            and saved.startswith(b"*HEADING\nA4 local refinement\n")
        ):
            saved = saved.replace(
                b"*HEADING\nA4 local refinement\n",
                b"*HEADING\nR06 physical section submodel\n",
                1,
            )
        if saved != content:
            raise ValueError("Existing submodel has a different input deck")
    else:
        directory.mkdir(parents=True, exist_ok=False)
        deck.write_bytes(content)
        with (directory / "solver.log").open("w") as log:
            subprocess.run(
                [str(exe), "-i", "patch"],
                cwd=directory,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
                timeout=5400,
                env=env,
            )
    solver_log = (directory / "solver.log").read_text()
    if (
        float((directory / "patch.sta").read_text().splitlines()[-1].split()[4]) != 1.0
        or "*ERROR" in solver_log
        or "Job finished" not in solver_log
        or (linear_solver == "PARDISO" and not confirms_pardiso(solver_log))
    ):
        raise ValueError("Incomplete submodel solution")
    nodal = frd_nodal(directory / "patch.frd", "DISP")
    u = np.array([[0.0, 0.0, 0.0]] + [nodal[i] for i in range(1, len(xyz))])
    if np.max(abs(u[spc] - imposed[spc])) > 2e-6:
        raise ValueError("Mapped boundary values not recovered")
    rf = frd_nodal(directory / "patch.frd", "FORC")
    reactions = condensed_reactions(
        [[0.0, 0.0, 0.0]] + [rf[i] for i in range(1, len(xyz))],
        equations,
        spc,
        symmetry,
    )
    rib_work = None
    if complete_web_rib:
        group_cells = {g: cells[np.asarray(eids) - 1] for g, eids in sets.items()}
        rib_work = symmetry_work(group_cells, xyz, reactions, rib, wing)
    origin = (
        [anchor["x"], anchor["y"], 1e-4] if window is None else [0.0, 0.0, c["tp"] / 2]
    )
    if tip is not None:
        origin = [tip[0], tip[1], tip[2] - 0.5]
    moments = np.cross(xyz - origin, reactions)
    residuals = [
        float(np.linalg.norm(v.sum(axis=0)) / np.linalg.norm(v, axis=1).sum())
        for v in (reactions, moments)
    ]
    if not np.isfinite(residuals).all() or max(residuals) > 1e-4:
        raise ValueError("Patch reactions do not equilibrate: " + str(residuals))
    contacts = read_pairs(directory / "patch.dat", pairs)
    rod_upper = None
    rod_lower = None
    if tip is not None:
        fields = []
        for group in (joint, flange):
            ids = cells[np.array(sets[group]) - 1]
            fields.append(
                SectionField(xyz[ids], u[ids], local["steel_E"], local["steel_nu"])
            )
        cut = upper_end(
            *fields, *tip[:3], min(column["tf"], c["flange_stiffener_t"]), 1
        )
    elif window is None:
        ids = cells[np.array(sets["A4"]) - 1]
        field = RodCut(xyz[ids], u[ids], origin, local["steel_E"], local["steel_nu"])
        cut = field.integrate(anchor["pitch_diameter"] / 2, 48, 0.5)
        # For the upper part of this truncated shank the only loads are the
        # artificial boundary actions and the local shank/plate contact.
        supports = np.intersect1d(np.unique(ids), spc)
        if np.any(abs(xyz[supports, 2]) < 1e-4):
            raise ValueError("A prescribed boundary intersects the A4 section")
        supports = supports[xyz[supports, 2] > 0]
        located, natural = field.locate(np.array([origin]))
        if located[0] < 0:
            raise ValueError("Missing A4 centre")
        moved = (
            np.array([*origin[:2], 0.0]) + shape(natural)[0][0] @ field.u[located[0]]
        )
        if full_hardware:
            hardware = np.unique(cells[np.r_[sets["A4_NUT"], sets["A4_WASHER"]] - 1])
            if len(supports) or np.intersect1d(hardware, spc).size:
                raise ValueError(
                    "An artificial support lies on the physical upper free body"
                )
            cap_force = at_origin(contacts["A4_WASHER_BOTTOM", "PLATE_A4_UPPER"], moved)
        else:
            f = reactions[supports]
            moments = np.cross((xyz + u)[supports] - moved, f).sum(axis=0)
            cap_force = np.r_[f.sum(axis=0), moments]
        wrench = cap_force + at_origin(
            contacts["A4_PLATE_SHAFT", "PLATE_A4_HOLE"], moved
        )
        if full_hardware:
            lower_ids = np.unique(cells[np.r_[sets["A4"], sets["A4_LOWER_NUT"]] - 1])
            lower_supports = np.intersect1d(lower_ids, spc)
            if not len(lower_supports) or np.any(xyz[lower_supports, 2] >= -1e-4):
                raise ValueError(
                    "The lower free body must have an isolated artificial cut below the plate"
                )
            forces = reactions[lower_supports]
            boundary = np.r_[
                forces.sum(axis=0),
                np.cross((xyz + u)[lower_supports] - moved, forces).sum(axis=0),
            ]
            opposite = -(
                boundary
                - at_origin(contacts["PLATE_A4_LOWER", "A4_LOWER_TOP"], moved)
                + at_origin(contacts["A4_GROUT_SHAFT", "GROUT_A4_SHAFT"], moved)
                + at_origin(contacts["A4_LOWER_GROUT", "GROUT_A4_LOWER"], moved)
            )
            rod_lower = dict(
                origin_mm=moved.tolist(),
                opposite_force_N=opposite[:3].tolist(),
                opposite_moment_Nmm=opposite[3:].tolist(),
                upper_minus_opposite=(wrench - opposite).tolist(),
            )
        rod_upper = dict(
            origin_mm=moved.tolist(),
            force_N=wrench[:3].tolist(),
            moment_Nmm=wrench[3:].tolist(),
        )

    else:
        ids = cells[np.array(sets["PLATE"]) - 1]
        field = SectionField(xyz[ids], u[ids], local["steel_E"], local["steel_nu"])
        cut = checked_window(
            field, u[ids], (local["steel_E"], local["steel_nu"]), *window[1:], c["tp"]
        )
    return dict(
        parent_mesh=geometry_hash,
        parent_frd=run["output_sha256"]["frd"] if section_mesh is None else None,
        boundary_source_mesh=source_run["model_sha256"],
        boundary_source_frd=source_run["output_sha256"]["frd"],
        mapping=mapping,
        # Only imposed DOF values can differ between runs with the same signature.
        topology_sha256=sha256(
            content.split(b"*BOUNDARY\n")[0]
            + " ".join(map(str, spc)).encode()
            + b"|"
            + " ".join(map(str, sorted(symmetry))).encode()
        ).hexdigest(),
        deck_sha256=sha256(deck.read_bytes()).hexdigest(),
        linear_solver=linear_solver,
        root_grading=grading,
        full_upper_hardware=full_hardware,
        refined_free_span=refine_span,
        complete_web_rib=complete_web_rib,
        refined_vertical_fillet=refine_vertical_fillet,
        conforming_section_collar=section_collar,
        buffered_section=buffer_section,
        fitted_box=box_audit,
        symmetry_y=symmetric_model,
        plate_xy_bounds_mm=[
            -local["plate_length"] / 2,
            local["plate_length"] / 2,
            0.0 if symmetric_model else -local["plate_width"] / 2,
            local["plate_width"] / 2,
        ],
        rib_symmetry_work_N=rib_work,
        refinement_bands_mm=[2.0, 0.45][:level] if fine_root else None,
        solver_sha256=digest,
        global_solver_sha256=run["executable_sha256"],
        boundary_source_solver_sha256=source_run["executable_sha256"],
        frd_sha256=sha256((directory / "patch.frd").read_bytes()).hexdigest(),
        plate_gauss_dat_sha256=sha256(
            (directory / "patch.dat").read_bytes()
        ).hexdigest()
        if section_collar
        else None,
        cells=len(cells),
        nodes=len(xyz) - 1,
        boundary_nodes=len(spc),
        radius_mm=radius,
        vertical_margin_mm=height,
        subdivisions=level,
        focused=focused,
        transition_nodes=len(equations),
        window=window,
        joint=joint,
        reaction_residuals=residuals,
        max_displacement_change_mm=(
            float(np.max(np.linalg.norm(u - global_u, axis=1)))
            if section_mesh is None
            else None
        ),
        contacts=[list(p) for p in pairs],
        contact_forces={s + "/" + q: v.tolist() for (s, q), v in contacts.items()},
        rod_upper_free_body=rod_upper,
        rod_lower_free_body=rod_lower,
        cut=cut,
        qualified_for_design=False,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("parent", type=Path)
    p.add_argument("directory", type=Path)
    p.add_argument("--executable", type=Path, required=True)
    p.add_argument("--library-dir", type=Path)
    p.add_argument("--patch-executable-sha256", help="Pin an independent CalculiX 2.24 binary when comparing sparse solvers")
    p.add_argument("--radius", type=float, required=True)
    p.add_argument("--height", type=float, required=True)
    p.add_argument("--level", type=int, required=True)
    p.add_argument(
        "--boundary-parent",
        type=Path,
        help="Independent global solution for the same physical fixture",
    )
    p.add_argument(
        "--linear-solver", choices=("SPOOLES", "PARDISO", "ITERATIVE CHOLESKY"), default="SPOOLES"
    )
    p.add_argument("--refine-free-shank", action="store_true")
    p.add_argument("--full-upper-hardware", action="store_true")
    p.add_argument("--complete-web-rib", action="store_true")
    p.add_argument(
        "--buffer-section",
        action="store_true",
        help="Keep every cell intersecting the buffered physical section",
    )
    p.add_argument(
        "--section-collar",
        action="store_true",
        help="Refine all cells incident on a section through the full plate thickness",
    )
    p.add_argument(
        "--section-mesh",
        type=Path,
        help="Aligned mesh.json providing topology only; the parent supplies all boundary displacements",
    )
    p.add_argument(
        "--match-cylinder-traces",
        action="store_true",
        help="Transfer identified anchor cylindrical nodes at equal height and azimuth",
    )
    p.add_argument("--refine-vertical-fillet", action="store_true",
                   help="Use H2 on the vertical fillet and adjoining cells, H1 in the rest of the complete rib patch")
    p.add_argument("--fine-root", action="store_true")
    p.add_argument("--root-grading", type=float, default=0.0)
    p.add_argument("--window", type=int)
    p.add_argument("--joint", choices=("NM2", "NM4"))
    p.add_argument("--focused", action="store_true")
    p.add_argument(
        "--reuse",
        action="store_true",
        help="Re-read a finished solve after verifying the exact deck",
    )
    a = p.parse_args()
    output = solve(
        a.parent,
        a.directory,
        a.executable,
        a.library_dir,
        a.radius,
        a.height,
        a.level,
        a.window,
        a.focused,
        a.joint,
        a.reuse,
        a.boundary_parent,
        a.linear_solver,
        a.root_grading,
        a.fine_root,
        a.full_upper_hardware,
        a.refine_free_shank,
        a.complete_web_rib,
        a.match_cylinder_traces,
        a.section_mesh,
        a.section_collar,
        a.buffer_section,
        a.refine_vertical_fillet,
        a.patch_executable_sha256,
    )
    (a.directory / "results.json").write_text(
        json.dumps(output, indent=2, allow_nan=False) + "\n"
    )
