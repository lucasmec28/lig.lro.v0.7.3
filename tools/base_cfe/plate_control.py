"""Verify each R06 plate window from control volumes on its two sides."""

import argparse
import json
from pathlib import Path

import numpy as np

from .deck import TET_FACES
from .forces import EDGES
from .inspect_current import verified_run
from .plane_cuts import SectionField
from .results import frd_nodal
from .section_study import plate_windows
from .strip_balance import linearize_control_region, volume_shear


def coplanar_face_count(coords, window):
    """Count positive-side C3D10 faces on the section, excluding line-only contacts."""
    _, axis, level, low, high = window
    lateral = 1 - axis
    selected = coords[coords[:, :4, axis].min(axis=1) >= level - 1e-8]
    count = 0
    for face in TET_FACES:
        mid = [4 + i for i, (a, b) in enumerate(EDGES) if a in face and b in face]
        tri = selected[:, [*face, *mid]]
        on_plane = np.max(np.abs(tri[:, :, axis] - level), axis=1) <= 1e-8
        within = (tri[:, :3, lateral].min(axis=1) < high - 1e-8) & (
            tri[:, :3, lateral].max(axis=1) > low + 1e-8
        )
        count += int(np.count_nonzero(on_plane & within))
    return count


def control(directory, depth):
    run, m = verified_run(directory)
    c, local = m["input"]["base"]["connection"], m["input"]["local"]
    if not (
        0 < depth <= 2
        and m["symmetry_y"]
        and c["tp"] == 25
        and local["plate_length"] == 180
        and local["plate_width"] == 140
        and m.get("solid_rib_fillets")
        and run["contact_method"] == "penalty"
        and m["assembly"]["washer_friction"] == 0
    ):
        raise ValueError("Expected the R06 symmetric, frictionless benchmark")
    groups = m["sets"]
    ribs = {g for g in groups if g in ("NA1", "NA2", "NM2", "NM4")}
    released = {p["slave"] for p in m["contact_pairs"]}
    if len(ribs) != 4 or not all(g + "_PLATE" in released for g in ribs):
        raise ValueError("Missing released bearing surface of a rib")
    xyz = np.zeros((len(m["nodes"]) + 1, 3))
    u = np.zeros_like(xyz)
    disp = frd_nodal(directory / "base.frd", "DISP")
    for i, p in m["nodes"].items():
        xyz[int(i)] = p
        u[int(i)] = disp[int(i)]
    # Tangential top traction is transferred by the column or weld on its
    # bonded footprint. All remaining top and bottom faces are free or in
    # frictionless bearing. The shaft holes lie outside these control volumes.
    names = [
        "PLATE",
        "FLANGE1",
        "FLANGE2",
        "WEB",
        *[g for g in groups if g.startswith("W_")],
    ]
    nodes = {g: np.array([m["elements"][str(i)] for i in groups[g]]) for g in names}
    material = local["steel_E"], local["steel_nu"]
    bounds = {}
    for g, ids in nodes.items():
        corners = xyz[ids[:, :4]]
        ctrl = 2 * xyz[ids[:, 4:]] - corners[:, np.array(EDGES)].mean(axis=2)
        bounds[g] = (
            np.minimum(corners.min(axis=1), ctrl.min(axis=1)),
            np.maximum(corners.max(axis=1), ctrl.max(axis=1)),
        )

    def local_field(g, lo, hi, level):
        lower, upper = bounds[g]
        select = np.all((upper >= lo - 1e-7) & (lower <= hi + 1e-7), axis=1)
        ids = nodes[g][select]
        if not len(ids):
            return None
        coords, disps = xyz[ids], u[ids]
        field = SectionField(coords, disps, *material)
        return linearize_control_region(field, disps, material, lo, hi, level)

    tp = c["tp"]

    def evaluate(win, d, level):
        _, n, x, low, high = win
        t = 1 - n
        w = high - low
        lo = np.zeros(3)
        hi = np.zeros(3)
        h = x + d * depth
        lo[n], hi[n] = sorted((h, x))
        lo[t], hi[t], hi[2] = low, high, tp
        origin = (lo + hi) / 2
        origin[n] = x
        plate = local_field("PLATE", lo, hi, level)

        def moment(ax, pos, side, box, area):
            q = plate.cut(ax, pos, origin, side=side, bounds=box)
            if not np.isclose(q["area_mm2"], area, rtol=1e-7, atol=1e-7):
                raise ValueError("Incomplete control face")
            return np.array(q["z_first_traction_Nmm"][:2])

        other = moment(n, h, "minus" if d > 0 else "plus", [(t, low, high)], w * tp)
        direct = moment(n, x, "plus" if d > 0 else "minus", [(t, low, high)], w * tp)
        ends = np.zeros(2)
        for pos, sign, side in ((low, -1, "plus"), (high, 1, "minus")):
            if (t == 0 and abs(pos) == 90) or (t == 1 and pos == 70):
                continue
            f = moment(t, pos, side, [(n, lo[n], hi[n])], depth * tp)
            if t == 1 and pos == 0:
                f[0] = 0.0
            ends += sign * f
        vol = volume_shear(plate, lo, hi)[:2]
        top = np.zeros(2)
        covered = 0.0
        upper_lo = lo.copy()
        upper_lo[2] = tp
        for g in names[1:]:
            f = local_field(g, upper_lo, hi, level)
            if f is None:
                continue
            z = f.cut(
                2,
                tp,
                origin,
                side="plus",
                bounds=[(0, lo[0], hi[0]), (1, lo[1], hi[1])],
            )
            top += z["z_first_traction_Nmm"][:2]
            covered += z["area_mm2"]
        if covered > w * depth * (1 + 1e-7):
            raise ValueError("Overlapping bonded footprints")
        balanced = other + d * (ends + top - vol)

        def ordered(v):
            return v[[n, t]].tolist()

        return {
            "Mnn_Mnt_direct": ordered(direct / w),
            "Mnn_Mnt_equilibrium": ordered(balanced / w),
            "bonded_top_mm2": covered,
            "far_Nmm": ordered(other),
            "ends_Nmm": ordered(ends),
            "top_Nmm": ordered(top),
            "volume_shear_Nmm": ordered(vol),
        }

    results = {}
    for i, win in enumerate(plate_windows(c, local)):
        sides = {}
        for name, d in (("minus", -1), ("plus", 1)):
            previous = None
            for level in (1, 2, 3, 4):
                value = evaluate(win, d, level)
                components = np.array(
                    [value["Mnn_Mnt_direct"], value["Mnn_Mnt_equilibrium"]]
                )
                if previous is not None and np.all(
                    abs(components - previous)
                    <= 0.01 + 0.0005 * np.maximum(abs(components), abs(previous))
                ):
                    break
                previous = components
            else:
                raise ValueError("Curved control quadrature did not stabilize")
            sides[name] = {**value, "integration_level": level}
        results[str(i)] = {
            "window": win,
            "sides": sides,
            "positive_side_coplanar_faces": coplanar_face_count(
                xyz[nodes["PLATE"]], win
            ),
        }
    return {
        "parent_frd": run["output_sha256"]["frd"],
        "depth_mm": depth,
        "windows": results,
        "qualified_for_design": False,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--depth", type=float, required=True)
    parser.add_argument("--output", type=Path, required=True)
    a = parser.parse_args()
    a.output.write_text(
        json.dumps(control(a.directory, a.depth), indent=2, allow_nan=False) + "\n"
    )
