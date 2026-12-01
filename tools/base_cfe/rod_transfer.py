"""Transfer the wrench from the free A4 shank to the lower plate face."""

import argparse
import json
from pathlib import Path
import numpy as np
from .anchor_equilibrium import at_origin
from .contact_actions import read_pairs
from .inspect_current import verified_run
from .results import frd_nodal
from .rod_cut import RodCut, shape
from .strip_balance import read_patch


def free_span_wrenches(coords, disp, material, bottom, top, origin, radius, order):
    """Volume mean of section wrenches at a common point in an unloaded free span."""
    lo, hi = coords[:, :, 2].min(axis=1), coords[:, :, 2].max(axis=1)
    if any(np.any((lo < z - 1e-7) & (hi > z + 1e-7)) for z in (bottom, top)):
        raise ValueError("Free shaft boundaries must coincide with element faces")
    active = (lo >= bottom - 1e-7) & (hi <= top + 1e-7)
    v, u = coords[active], disp[active]
    q, w = np.polynomial.legendre.leggauss(order)
    x, y, z = np.meshgrid((q + 1) / 2, (q + 1) / 2, (q + 1) / 2, indexing="ij")
    t = np.column_stack(
        [x.ravel(), ((1 - x) * y).ravel(), ((1 - x) * (1 - y) * z).ravel()]
    )
    weights = (np.einsum("i,j,k->ijk", w, w, w) * (1 - x) ** 2 * (1 - y) / 8).ravel()
    ns, grads = shape(t)
    span = top - bottom
    E, nu = material
    mu = E / (2 * (1 + nu))
    lam = E * nu / ((1 + nu) * (1 - 2 * nu))
    totals = np.zeros((3, 6))
    vol = 0.0
    for start in range(0, len(v), 32):
        e = v[start : start + 32]
        ue = u[start : start + 32]
        j = np.einsum("eni,qnj->eqij", e, grads)
        det = np.linalg.det(j)
        if np.any(det <= 0):
            raise ValueError("Inverted free shaft element")
        dw = det * weights
        du = np.einsum("eni,qnj->eqij", ue, grads) @ np.linalg.inv(j)
        tr = mu * (du[:, :, :, 2] + du[:, :, 2, :])
        tr[:, :, 2] += lam * np.trace(du, axis1=2, axis2=3)
        point = ns @ e
        moved = point + ns @ ue
        action = np.concatenate([tr, np.cross(moved - origin, tr)], axis=2)
        s = (point[:, :, 2] - bottom) / span
        for i, wz in enumerate((1.0, 2 * (1 - s), 2 * s)):
            totals[i] += np.sum(action * (dw * wz / span)[:, :, None], axis=(0, 1))
        vol += dw.sum()
    if not np.isclose(vol, np.pi * radius**2 * span, rtol=0.002):
        raise ValueError("Incomplete free shank volume")
    return vol, totals


def transfer(directory):
    if (directory / "mesh.json").exists():
        run, m = verified_run(directory)
        if (
            m["assembly"]["washer_welded"]
            or m["assembly"]["washer_friction"] != 0
            or m["assembly"]["shear_path"] != "anchor_bearing"
        ):
            raise ValueError("Expected the unwelded R06 bearing assembly")
        a = next(a for a in m["preparation"]["anchors"] if a["id"] == "A4")
        xy = [a["x"], a["y"]]
        radius = a["pitch_diameter"] / 2
        local = m["input"]["local"]
        material = local["steel_E"], local["steel_nu"]
        xyz = np.zeros((len(m["nodes"]) + 1, 3))
        u = np.zeros_like(xyz)
        disp = frd_nodal(directory / "base.frd", "DISP")
        for n, p in m["nodes"].items():
            xyz[int(n)] = p
            u[int(n)] = disp[int(n)]
        groups = {
            g: np.array([m["elements"][str(e)] for e in m["sets"][g]])
            for g in ("A4", "A4_WASHER", "A4_NUT", "PLATE")
        }
        contacts = read_pairs(
            directory / "base.dat",
            [(p["slave"], p["master"]) for p in m["contact_pairs"]],
        )
        frd = run["output_sha256"]["frd"]
    else:
        rec, xyz, u, groups, material, _ = read_patch(directory)
        if not rec.get("full_upper_hardware"):
            raise ValueError("The complete upper rod, nut and washer are required")
        xy = rec["cut"]["center_mm"][:2]
        radius = rec["cut"]["radius_mm"]
        contacts = {
            tuple(k.split("/")): np.array(v) for k, v in rec["contact_forces"].items()
        }
        frd = rec["frd_sha256"]
    rod = groups["A4"]
    sn = np.unique(rod)
    washer = np.unique(groups["A4_WASHER"])
    nut = np.unique(groups["A4_NUT"])
    bottom = float(xyz[washer, 2].min())
    top = float(xyz[washer, 2].max())
    if (
        not np.isclose(bottom, 25)
        or not np.isclose(top, 33)
        or np.intersect1d(sn, washer).size
        or np.intersect1d(sn, groups["PLATE"]).size
        or not np.intersect1d(washer, nut).size
    ):
        raise ValueError("Unexpected attachment or dimensions at the free shank length")
    bonded = np.intersect1d(sn, nut)
    if not len(bonded) or np.min(xyz[bonded, 2]) < top - 1e-7:
        raise ValueError("Nut overlaps the free shank section")
    # The upper free body includes the entire washer even though its material
    # surrounds the free shaft section. Its only external load is washer bearing.
    c0 = np.array([*xy, 0.0])
    base = RodCut(xyz[rod], u[rod], c0, *material)
    ids, b = base.locate(c0[None])
    if ids[0] < 0:
        raise ValueError("Missing rod axis at plate underside")
    origin = c0 + shape(b)[0][0] @ base.u[ids[0]]
    bearing = at_origin(contacts["A4_PLATE_SHAFT", "PLATE_A4_HOLE"], origin)
    washer_load = at_origin(contacts["A4_WASHER_BOTTOM", "PLATE_A4_UPPER"], origin)
    last = None
    for volume_order in (3, 5, 7):
        volume, means = free_span_wrenches(
            xyz[rod], u[rod], material, bottom, top, origin, radius, volume_order
        )
        if last is not None and np.allclose(means, last, rtol=1e-6, atol=1e-5):
            break
        last = means
    else:
        raise ValueError("Free shank volume quadrature did not stabilize")
    averaged = {
        key: (v + bearing).tolist()
        for key, v in zip(("uniform", "lower_weighted", "upper_weighted"), means)
    }
    result = {}
    for fraction in (0.25, 0.5, 0.75):
        z = bottom + fraction * (top - bottom)
        cut = RodCut(xyz[rod], u[rod], [*xy, z], *material)
        rows = []
        for order, phase in ((24, 0.5), (48, 0.5), (48, 0.0)):
            section = cut.integrate(radius, order, phase, current_origin=origin)
            free = np.r_[section["force_N"], section["moment_at_current_origin_Nmm"]]
            rows.append(
                dict(
                    order=order,
                    phase=phase,
                    area_mm2=section["area_mm2"],
                    free_shank_N_Nmm=free.tolist(),
                    at_lower_plate_N_Nmm=(free + bearing).tolist(),
                )
            )
        result[f"{z:g}"] = rows
    return dict(
        origin_mm=origin.tolist(),
        parent_frd=frd,
        shaft_bearing_N_Nmm=bearing.tolist(),
        washer_N_Nmm=washer_load.tolist(),
        upper_body_N_Nmm=(bearing + washer_load).tolist(),
        sections=result,
        volume_average_N_Nmm=averaged,
        free_steel_volume_mm3=float(volume),
        volume_quadrature_order=volume_order,
        qualified_for_design=False,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(
        json.dumps(transfer(a.directory), indent=2, allow_nan=False) + "\n"
    )
