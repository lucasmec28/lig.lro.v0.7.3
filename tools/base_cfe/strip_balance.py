"""Weighted force balance on a full-thickness plate strip at an R06 web-rib toe."""

import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from .contact_actions import read_pairs
from .curved_plate_window import _OCTANTS, _UNIT, with_midpoints
from .forces import EDGES
from .inspect_current import verified_run
from .plane_cuts import SectionField
from .results import frd_nodal
from .rod_cut import shape
from .section_study import plate_windows


def clip_tetrahedra(vertices, parents, axis, bound, sign):
    """Keep sign*(x-bound)>=0; split intersected convex cells into tetrahedra."""
    d = sign * (vertices[:, :, axis] - bound)
    inside = d >= 0
    count = inside.sum(axis=1)
    points, owners = [vertices[count == 4]], [parents[count == 4]]
    for number in (1, 2, 3):
        keep = count == number
        if not np.any(keep):
            continue
        order = np.argsort(~inside[keep], axis=1, kind="stable")
        idx = np.arange(len(order))[:, None]
        v = vertices[keep][idx, order]
        ds = d[keep][idx, order]

        def intersection(a, b, ds=ds, v=v):
            t = ds[:, a] / (ds[:, a] - ds[:, b])
            return v[:, a] + t[:, None] * (v[:, b] - v[:, a])

        a, b, c, _ = v.transpose(1, 0, 2)
        if number == 1:
            pieces = [(a, intersection(0, 1), intersection(0, 2), intersection(0, 3))]
        elif number == 2:
            ac, ad, bc, bd = (
                intersection(i, j) for i, j in ((0, 2), (0, 3), (1, 2), (1, 3))
            )
            pieces = [(a, ac, ad, bd), (a, ac, bd, bc), (a, b, bc, bd)]
        else:
            ad, bd, cd = (intersection(i, 3) for i in range(3))
            pieces = [(a, b, c, cd), (a, b, cd, bd), (a, ad, bd, cd)]
        for tetra in pieces:
            points.append(np.stack(tetra, axis=1))
            owners.append(parents[keep])
    return np.concatenate(points), np.concatenate(owners)


def volume_traction(field, low, high, normal, expected_volume):
    """Integrate sigma_i,n over straight C3D10 cells and check physical coverage."""
    low, high = np.asarray(low), np.asarray(high)
    owners = np.flatnonzero(np.all((field.hi > low) & (field.lo < high), axis=1))
    if not field.straight[owners].all():
        raise ValueError("Control volume intersects a curved cell")
    v = field.xyz[owners, :4]
    for axis in range(3):
        v, owners = clip_tetrahedra(v, owners, axis, low[axis], 1)
        v, owners = clip_tetrahedra(v, owners, axis, high[axis], -1)
    vols = np.abs(np.linalg.det(v[:, 1:] - v[:, :1])) / 6
    if not np.isclose(vols.sum(), expected_volume, rtol=1e-7):
        raise ValueError("The plate does not cover the full control volume")
    b = np.einsum(
        "eij,ej->ei", field.inverse[owners], v.mean(axis=1) - field.xyz[owners, 0]
    )
    weights = np.column_stack([1 - b.sum(axis=1), b])
    return np.einsum("e,ei,eij->j", vols, weights, field.stress[owners, :, :, normal])


def volume_shear(field, low, high):
    return volume_traction(field, low, high, 2, np.prod(np.subtract(high, low)))


def read_patch(directory):
    r = json.loads((directory / "results.json").read_text())
    for name, key in (("inp", "deck_sha256"), ("frd", "frd_sha256")):
        with (directory / ("patch." + name)).open("rb") as f:
            if sha256(f.read()).hexdigest() != r[key]:
                raise ValueError("Patch file differs from accepted run")
    xyz = np.zeros((r["nodes"] + 1, 3))
    groups = {}
    active = ""
    materials = {}
    sections = {}
    prescribed = set()
    with (directory / "patch.inp").open() as lines:
        for line in lines:
            val = line.strip()
            if val.startswith("*"):
                active = val
                if val.startswith("*ELEMENT,TYPE=C3D10,ELSET="):
                    group = val.split("=")[-1]
                    groups[group] = []
                if val.startswith("*MATERIAL,NAME="):
                    material_name = val.split("=", 1)[1]
                elif val.startswith("*SOLID SECTION,"):
                    params = dict(entry.split("=") for entry in val.split(",")[1:])
                    sections[params["ELSET"]] = params["MATERIAL"]
                continue
            if active == "*NODE":
                n, *p = val.split(",")
                xyz[int(n)] = np.array(p, float)
            elif active.startswith("*ELEMENT,TYPE=C3D10,ELSET="):
                groups[group].append([int(i) for i in val.split(",")[1:]])
            elif active == "*BOUNDARY" and val.split(",")[1:3] == ["1", "1"]:
                prescribed.add(int(val.split(",")[0]))
            elif active == "*ELASTIC":
                materials[material_name] = tuple(map(float, val.split(",")))
    steels = {
        materials[sections[g]] for g in groups if g in ("PLATE", "W_NA1_M", "W_NA2_P")
    }
    if len(steels) != 1:
        raise ValueError("Expected the benchmark plate and weld material")
    u = np.zeros_like(xyz)
    for n, v in frd_nodal(directory / "patch.frd", "DISP").items():
        u[n] = v
    return (
        r,
        xyz,
        u,
        {g: np.asarray(v) for g, v in groups.items()},
        steels.pop(),
        prescribed,
    )


def symmetry_work(groups, xyz, forces, rib, wing):
    """Work of the y restraint on nodes belonging exclusively to a single rib."""
    ids = np.unique(groups[rib])
    ids = ids[np.abs(xyz[ids, 1]) < 1e-8]
    for group, conn in groups.items():
        if group != rib and np.isin(conn, ids).any():
            raise ValueError(
                "The rib symmetry reaction shares nodes with another solid"
            )
    if not len(ids) or min(wing * xyz[ids, 0]) < 40.0 - 1e-7:
        raise ValueError("Invalid rib symmetry footprint")
    reactions = np.array([forces[n][1] for n in ids])
    distance = wing * xyz[ids, 0] - 40.0
    return {
        f"{l:g}": float(reactions @ np.clip(distance / l, 0, 1))
        for l in (2.0, 4.0, 6.0, 8.0)
    }


def whole_rib_transfer(xyz, u, groups, material, wing, contact, symmetry_weights):
    """Resultant delivered to the plate by the complete, unloaded rib and weld."""
    rib, weld = ("NA2", "W_NA2_P") if wing > 0 else ("NA1", "W_NA1_M")
    side = "plus" if wing > 0 else "minus"
    origin = [40.0 * wing, 0.0, 25.0]
    flange = np.zeros(2)
    for g, area in ((rib, 250.0), (weld, 240.0)):
        ids = groups[g]
        field = SectionField(xyz[ids], u[ids], *material)
        cut = field.cut(0, origin[0], origin, side=side)
        if not np.isclose(cut["area_mm2"], area):
            raise ValueError("Incomplete vertical rib or weld footprint")
        flange -= wing * np.array(cut["force_N"][:2])
        if g == rib:
            plane = field.cut(1, 0.0, origin, side="plus")
            symmetry = np.array([0.0, -plane["force_N"][1]])
            rib_face = -wing * np.array(cut["force_N"][:2])
    # A section in the rib interior transfers the outer portion of the foot.
    # Only the short strip between this section and the flange needs a weld-foot
    # stress integral. These controls avoid both the toe trace in the plate and
    # the concentrated actions at the flange/rib intersection.
    offsets = {}
    rf, wf = [
        SectionField(xyz[groups[g]], u[groups[g]], *material) for g in (rib, weld)
    ]
    for dx in (1.0, 2.0, 4.0, 6.0, 8.0):
        section = wing * (40.0 + dx)
        low, high = sorted((section, wing * 90.0))
        x0, x1 = sorted((wing * 40.0, section))
        fs = np.zeros(2)
        # The vertical and horizontal triangles of the continuous 6 mm fillet
        # overlap at the heel. At this offset their union has the following area.
        h = max(0.0, 6.0 - dx)
        for f, area in ((rf, 250.0), (wf, 18.0 + 34.0 * h + 0.5 * h * h)):
            v = f.cut(0, section, origin, side=side)
            if not np.isclose(v["area_mm2"], area):
                raise ValueError("Incomplete rib interior section")
            fs -= wing * np.array(v["force_N"][:2])
        sym = rf.cut(1, 0.0, origin, side="plus", bounds=[(0, low, high)])
        fs[1] -= sym["force_N"][1]
        foot = wf.cut(2, 25.0, origin, side="plus", bounds=[(0, x0, x1)])
        if not np.isclose(foot["area_mm2"], 6.0 * dx):
            raise ValueError("Missing inner weld strip")
        offsets[f"{dx:g}"] = fs + np.array(foot["force_N"][:2])
    # Average the exact free-body identity over every cut between 0 and L.
    # Fubini turns its interior section term into a volume stress integral.
    # The inner weld strip has triangular weight (1-s/L), s measured from
    # the flange. All physical cut positions, including the free toe, enter.
    distributed = {}
    by_reaction = {}

    def inner_weight(field, axis, value, bounds, length):
        cut = field.cut(axis, value, origin, side="plus", bounds=bounds, first_axis=0)
        return (
            np.array(cut["force_N"][:2])
            - wing * np.array(cut["first_traction_Nmm"][:2]) / length
        )

    for length in (2.0, 4.0, 6.0, 8.0):
        x0, x1 = sorted((40.0 * wing, (40.0 + length) * wing))
        h = max(0.0, 6.0 - length)
        weld_volume = 18 * length + 17 * (36 - h * h) + (216 - h**3) / 6
        fxy = np.zeros(2)
        for field, volume in ((rf, 250.0 * length), (wf, weld_volume)):
            integral = volume_traction(
                field, [x0, 0.0, 25.0], [x1, 12.25, 65.0], 0, volume
            )
            fxy -= wing * integral[:2] / length

        fxy += inner_weight(wf, 2, 25.0, [(0, x0, x1)], length)
        by_reaction[f"{length:g}"] = fxy + np.array(
            [0.0, symmetry_weights[f"{length:g}"]]
        )
        fxy[1] += symmetry[1] + inner_weight(rf, 1, 0.0, [(0, x0, x1)], length)[1]
        distributed[f"{length:g}"] = fxy
    return (
        flange,
        symmetry,
        flange - rib_face + contact[:2],
        offsets,
        distributed,
        by_reaction,
    )


def linearize_control_region(field, displacements, material, low, high, depth):
    """Linear subcells sample the true isoparametric stress in curved parent cells."""
    elems = np.flatnonzero(~field.straight)
    if not len(elems):
        return field
    xyz_parts, stress_parts = (
        [field.xyz[field.straight]],
        [field.stress[field.straight]],
    )
    edges = np.array(EDGES)
    E, nu = material
    mu, lam = E / (2 * (1 + nu)), E * nu / ((1 + nu) * (1 - 2 * nu))
    for e in elems:
        natural = _UNIT[None]
        for _ in range(depth):
            natural = with_midpoints(natural)[:, _OCTANTS].reshape(-1, 4, 3)
            rev = np.linalg.det(natural[:, 1:] - natural[:, :1]) < 0
            natural[rev] = natural[rev][:, [0, 2, 1, 3]]
            values, _ = shape(with_midpoints(natural).reshape(-1, 3))
            mapped = (values @ field.xyz[e]).reshape(-1, 10, 3)
            corners = mapped[:, :4]
            ctrl = 2 * mapped[:, 4:] - corners[:, edges].mean(axis=2)
            keep = np.all(
                (np.minimum(corners.min(axis=1), ctrl.min(axis=1)) <= high + 1e-8)
                & (np.maximum(corners.max(axis=1), ctrl.max(axis=1)) >= low - 1e-8),
                axis=1,
            )
            natural = natural[keep]
            if not len(natural):
                break
        if len(natural):
            _, gradients = shape(natural.reshape(-1, 3))
            jac = field.xyz[e].T @ gradients
            if np.any(np.linalg.det(jac) <= 0):
                raise ValueError("Invalid curved-cell Jacobian")
            du = (displacements[e].T @ gradients) @ np.linalg.inv(jac)
            stress = mu * (du + du.transpose(0, 2, 1)) + lam * np.trace(
                du, axis1=1, axis2=2
            )[:, None, None] * np.eye(3)
            xyz_parts.append(with_midpoints(corners[keep]))
            stress_parts.append(stress.reshape(-1, 4, 3, 3))
    coords = np.concatenate(xyz_parts)
    result = SectionField(coords, np.zeros_like(coords), *material)
    result.stress = np.concatenate(stress_parts)
    return result


def _check(directory, depth, global_window, curve_level):
    if global_window is None:
        r, xyz, u, groups, material, _ = read_patch(directory)
        if depth == 6.0 and r.get("complete_web_rib"):
            contacts = {
                tuple(key.split("/")): np.array(v)
                for key, v in r["contact_forces"].items()
            }
    else:
        run, m = verified_run(directory)
        c, local = m["input"]["base"]["connection"], m["input"]["local"]
        if (
            global_window not in (9, 10)
            or not m["symmetry_y"]
            or c["tp"] != 25
            or not m.get("solid_rib_fillets")
        ):
            raise ValueError("Requires the symmetric R06 global fixture")
        r = {
            "window": list(plate_windows(c, local))[global_window],
            "frd_sha256": run["output_sha256"]["frd"],
        }
        xyz = np.zeros((len(m["nodes"]) + 1, 3))
        u = np.zeros_like(xyz)
        disp = frd_nodal(directory / "base.frd", "DISP")
        for n, point in m["nodes"].items():
            xyz[int(n)] = point
            u[int(n)] = disp[int(n)]
        groups = {
            g: np.array([m["elements"][str(i)] for i in m["sets"][g]])
            for g in ("PLATE", "W_NA1_M", "W_NA2_P", "NA1", "NA2")
        }
        material = local["steel_E"], local["steel_nu"]
        if depth == 6.0:
            contacts = read_pairs(
                directory / "base.dat",
                [(p["slave"], p["master"]) for p in m["contact_pairs"]],
            )
    full_seat = depth == 6.25
    full_weld = depth == 6.0 and (
        global_window is not None or r.get("complete_web_rib")
    )
    _, axis, y, x0, x1 = r["window"]
    if (
        axis != 1
        or y != 6.25
        or (x0, x1) not in ((40, 90), (-90, -40))
        or not (0 < depth < 6 or full_seat or full_weld)
    ):
        raise ValueError("Requires a web-rib toe of the R06 plate, outside the shaft")
    w = x1 - x0
    tp = 25.0
    origin = np.array([(x0 + x1) / 2, y, tp / 2])

    def solid(name):
        ids = groups[name]
        low = np.array([x0, y if full_weld else y - depth, 0.0])
        high = np.array([x1, y if full_seat else y + depth, tp])
        corners = xyz[ids[:, :4]]
        controls = 2 * xyz[ids[:, 4:]] - corners[:, np.array(EDGES)].mean(axis=2)
        select = np.all(
            (np.maximum(corners.max(axis=1), controls.max(axis=1)) >= low - 1e-8)
            & (np.minimum(corners.min(axis=1), controls.min(axis=1)) <= high + 1e-8),
            axis=1,
        )
        coords, disps = xyz[ids[select]], u[ids[select]]
        field = SectionField(coords, disps, *material)
        return (
            linearize_control_region(field, disps, material, low, high, curve_level)
            if full_weld
            else field
        )

    plate = solid("PLATE")
    weld = None if full_seat else solid("W_NA2_P" if x0 > 0 else "W_NA1_M")
    out = {}
    for direction in (-1,) if full_seat else ((1,) if full_weld else (-1, 1)):
        yother = y + direction * depth
        yl, yh = sorted((y, yother))

        def face(field, ax, level, side, bounds, area):
            v = field.cut(ax, level, origin, side=side, bounds=bounds)
            if not np.isclose(v["area_mm2"], area, rtol=1e-7, atol=1e-7):
                raise ValueError("Incomplete control face")
            return np.asarray(v["z_first_traction_Nmm"])[:2]

        # Weighted equilibrium: integral (z-t/2)*traction_i = integral sigma_i,z dV.
        # Face yother: read inside the slab, same +y stress convention as target.
        other = face(
            plate,
            1,
            yother,
            "minus" if direction > 0 else "plus",
            [(0, x0, x1)],
            w * tp,
        )
        raw_far = other.copy()
        if full_seat:
            # Symmetry y=0 imposes tau_xy=0; the normal traction there can be nonzero.
            other[0] = 0.0
        target = face(
            plate, 1, y, "plus" if direction > 0 else "minus", [(0, x0, x1)], w * tp
        )
        inner = x0 if x0 > 0 else x1
        end_sign = -1 if x0 > 0 else 1
        side = face(
            plate, 0, inner, "plus" if x0 > 0 else "minus", [(1, yl, yh)], depth * tp
        )
        # Outer x edge is traction-free. At the plate bottom, tangential tractions
        # vanish in frictionless contact. The upper face is either a frictionless
        # rib seat or the welded foot, read independently from the weld material.
        top = (
            face(weld, 2, tp, "plus", [(0, x0, x1), (1, yl, yh)], depth * w)
            if direction > 0
            else np.zeros(2)
        )
        vol = volume_shear(plate, [x0, yl, 0], [x1, yh, tp])[:2]
        rib_check = {}
        if full_weld:
            rib, flange_id = ("NA2", "FLANGE2") if x0 > 0 else ("NA1", "FLANGE1")
            # Use the solver's integrated normal compression on the bare rib face
            # as a second measurement of that contact. The adjoining weld is bonded.
            contact = contacts[(rib + "_" + flange_id, flange_id + "_" + rib)]
            seat_contact = contacts[(rib + "_PLATE", "PLATE_" + rib)]
            wing = 1 if x0 > 0 else -1
            if global_window is None:
                sy_work = r["rib_symmetry_work_N"]
            else:
                rf = frd_nodal(directory / "base.frd", "FORC")
                all_groups = {
                    g: np.array([m["elements"][str(e)] for e in el])
                    for g, el in m["sets"].items()
                }
                sy_work = symmetry_work(all_groups, xyz, rf, rib, wing)
            flange, symmetry, from_contact, offsets, distributed, by_reaction = (
                whole_rib_transfer(xyz, u, groups, material, wing, contact, sy_work)
            )
            top_from_rib = (tp / 2) * (flange + symmetry)
            rib_check = {
                "flange_on_rib_N": flange.tolist(),
                "weighted_rib_symmetry_reactions_N": sy_work,
                "balanced_using_rib_volume_and_reactions_Mnt_Mnn": {
                    width: (
                        (other + end_sign * side + (tp / 2) * force - vol) / w
                    ).tolist()
                    for width, force in by_reaction.items()
                },
                "balanced_using_rib_volume_Mnt_Mnn": {
                    width: (
                        (other + end_sign * side + (tp / 2) * force - vol) / w
                    ).tolist()
                    for width, force in distributed.items()
                },
                "balanced_using_interior_rib_Mnt_Mnn": {
                    dx: ((other + end_sign * side + (tp / 2) * f - vol) / w).tolist()
                    for dx, f in offsets.items()
                },
                "bare_flange_contact_N": contact[:3].tolist(),
                "bare_seat_contact_N": seat_contact[:3].tolist(),
                "balanced_using_flange_contact_Mnt_Mnn": (
                    (
                        other
                        + end_sign * side
                        + (tp / 2) * (from_contact + symmetry + seat_contact[:2])
                        - vol
                    )
                    / w
                ).tolist(),
                "symmetry_on_rib_N": symmetry.tolist(),
                "plate_weld_N": (top / (tp / 2)).tolist(),
                "balanced_using_whole_rib_Mnt_Mnn": (
                    (other + end_sign * side + top_from_rib - vol) / w
                ).tolist(),
            }
        balanced = (other + direction * (end_sign * side + top - vol)) / w
        out["weld_side" if direction > 0 else "seat_side"] = dict(
            through_section_Mnt_Mnn=(target / w).tolist(),
            balanced_Mnt_Mnn=balanced.tolist(),
            far_face=other.tolist(),
            raw_far_face=raw_far.tolist(),
            inner_end=side.tolist(),
            upper_traction=top.tolist(),
            volume_shear=vol.tolist(),
            residual_Mnt_Mnn=(balanced - target / w).tolist(),
            **rib_check,
        )
    return {
        "window": r["window"],
        "depth_mm": depth,
        "parent_patch_frd_sha256": r["frd_sha256"],
        "sides": out,
        "qualified_for_design": False,
    }


def check(directory, depth, global_window=None):
    if depth != 6.0:
        return _check(directory, depth, global_window, 0)
    previous = None
    for level in (1, 2, 3, 4):
        result = _check(directory, depth, global_window, level)
        side = result["sides"]["weld_side"]
        values = np.array(
            [
                side[k]
                for k in (
                    "through_section_Mnt_Mnn",
                    "balanced_Mnt_Mnn",
                    "balanced_using_whole_rib_Mnt_Mnn",
                )
            ]
        )
        if previous is not None and np.all(
            np.abs(values - previous)
            <= 0.01 + 0.0005 * np.maximum(np.abs(values), np.abs(previous))
        ):
            result["curved_subdivision"] = {
                "level": level,
                "maximum_change_Nmm_per_mm": float(np.max(np.abs(values - previous))),
            }
            return result
        previous = values
    raise ValueError("Curved-cell control volume integration did not stabilize")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--depth", type=float, required=True)
    p.add_argument("--global-window", type=int, choices=(9, 10))
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(
        json.dumps(
            check(a.directory, a.depth, a.global_window), indent=2, allow_nan=False
        )
        + "\n"
    )
