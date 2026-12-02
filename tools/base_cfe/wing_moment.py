"""External moment of the overhanging plate and ribs about the flange face, N and mm."""

import argparse
import json
from pathlib import Path

import numpy as np

from .bearing_balance import model_balance
from .contact_actions import read_pairs
from .forces import read_stresses
from .global_weld_review import gauss_vertices
from .plane_cuts import SectionField, UnsupportedSection
from .plate_nodal import global_fields, internal


def pressure_bounds(force, centroid, half_length, cut):
    """Extrema of the overhang moment of a nonnegative pressure of known first moment."""
    if not (
        np.isfinite([force, centroid, half_length, cut]).all()
        and force >= 0
        and -half_length <= centroid <= half_length
        and 0 < cut < half_length
    ):
        raise ValueError("Invalid unilateral pressure or cut geometry")
    # Lower envelope from convexity. The upper chord represents bearing at the two edges.
    return (
        force * max(centroid - cut, 0.0),
        force * (centroid + half_length) / (2 * half_length) * (half_length - cut),
    )


def external_bounds(
    faces, direction, anchor_extents, half_length, cut, symmetry_factor
):
    if direction not in (-1, 1) or symmetry_factor not in (1, 2):
        raise ValueError("Invalid wing or symmetry factor")
    grout = faces["PLATE_BOTTOM/GROUT_TOP"]["action_on_upper_N_Nmm"]
    if grout[2] == 0 and abs(grout[4]) <= 1e-8:
        bounds = (0.0, 0.0)
    elif grout[2] > 0:
        bounds = pressure_bounds(
            grout[2], -direction * grout[4] / grout[2], half_length, cut
        )
    else:
        raise ValueError("Invalid unilateral grout resultant")
    hardware = 0.0
    for name, data in faces.items():
        if name == "PLATE_BOTTOM/GROUT_TOP":
            continue
        anchor = next((tag for tag in anchor_extents if tag + "_" in name), None)
        if anchor is None:
            raise ValueError("Unknown hardware face: " + name)
        low, high = sorted(direction * x for x in anchor_extents[anchor])
        if low <= cut <= high:
            raise UnsupportedSection(
                "Plane crosses a hardware interface; its resultant cannot be allocated"
            )
        if low > cut:
            v = data["action_on_upper_N_Nmm"]
            hardware += -direction * v[4] - cut * v[2]
    return dict(
        grout_bounds_Nmm=[symmetry_factor * b for b in bounds],
        hardware_Nmm=symmetry_factor * hardware,
        total_bounds_Nmm=[symmetry_factor * (b + hardware) for b in bounds],
    )


def grout_nodal_loads(m, xyz, u, grout, stresses):
    top = np.unique(np.asarray(m["faces"]["GROUT_TOP"]))
    selected = np.isin(grout, top).any(axis=1)
    cells = grout[selected]
    eids = np.asarray(m["sets"]["GROUT"])[selected]
    local = m["input"]["local"]
    loads = internal(
        xyz,
        u,
        cells,
        (local["grout_E"], local["grout_nu"]),
        np.asarray([stresses[i] for i in eids]),
    )
    nodal = np.zeros(len(xyz))
    # Negative vertical action on grout gives grout action on the upper assembly.
    np.add.at(nodal, cells.ravel(), -loads[:, :, 2].ravel())
    return xyz[top, 0], nodal[top]


def plane_section_reference(pieces, external_wing_moment):
    """Common axial strain and curvature for an equal-E built-up section.

    Use the recovered steel axial force and the moment from the external wing loads.
    Keep the local response available to quantify departure from the beam idealization.
    """
    area = sum(p["area_mm2"] for p in pieces.values())
    z0 = sum(p["area_mm2"] * p["centroid_z_mm"] for p in pieces.values()) / area
    inertia = sum(
        p["inertia_y_mm4"] + p["area_mm2"] * (p["centroid_z_mm"] - z0) ** 2
        for p in pieces.values()
    )
    axial = sum(p["axial_N"] for p in pieces.values())
    moment = -external_wing_moment - z0 * axial
    members = {}
    for name, part in pieces.items():
        strain_stress = axial / area + moment / inertia * (part["centroid_z_mm"] - z0)
        members[name] = dict(
            axial_N_at_common_curvature=strain_stress * part["area_mm2"],
            moment_Nmm_at_own_centroid=moment * part["inertia_y_mm4"] / inertia,
        )
    return dict(
        area_mm2=area,
        centroid_z_mm=z0,
        inertia_y_mm4=inertia,
        axial_from_steel_N=axial,
        moment_from_external_at_centroid_Nmm=moment,
        members=members,
    )


def review(directory, offset=0.0):
    run, m, xyz, u, groups = global_fields(directory)
    local = m["input"]["local"]
    c = m["input"]["base"]["connection"]
    half_length = local["plate_length"] / 2
    cut = c["column"]["d"] / 2 + offset
    if not np.isfinite(offset) or not 0 <= offset < half_length - c["column"]["d"] / 2:
        raise ValueError("The transverse cut must lie within the plate overhang")
    factor = 2 if m["symmetry_y"] else 1
    pairs = read_pairs(
        directory / "base.dat", [(p["slave"], p["master"]) for p in m["contact_pairs"]]
    )
    balance = model_balance(run, m, pairs)
    faces = balance["faces"]
    bounds = {}
    for face, nodes in m["faces"].items():
        if face.endswith(("_LOWER_TOP", "_WASHER_BOTTOM", "_PLATE_SHAFT")):
            anchor = face.split("_")[0]
            arr = xyz[np.unique(np.asarray(nodes)), 0]
            a, b = bounds.get(anchor, (np.inf, -np.inf))
            bounds[anchor] = (min(a, arr.min()), max(b, arr.max()))
    report = {}
    stresses = read_stresses(directory / "base.dat")
    top_x, top_force = grout_nodal_loads(m, xyz, u, groups["GROUT"], stresses)
    for sign in (-1, 1):
        x = sign * cut
        external = external_bounds(faces, sign, bounds, half_length, cut, factor)
        contributions = {}
        for name, conn in groups.items():
            if name in ("FOOTING", "GROUT") or name.startswith("A"):
                continue
            coord = xyz[conn[:, :4], 0]
            intersects = (
                (coord.min(axis=1) <= x + 1e-7) & (coord.max(axis=1) > x + 1e-7)
                if sign == 1
                else (coord.min(axis=1) < x - 1e-7) & (coord.max(axis=1) >= x - 1e-7)
            )
            if not intersects.any():
                continue
            cells = conn[intersects]
            field = SectionField(
                xyz[cells], u[cells], local["steel_E"], local["steel_nu"]
            )
            if not np.all(field.straight):
                raise UnsupportedSection("Curved cell in flange-face cut")
            ids = np.asarray(m["sets"][name])[intersects]
            field.stress = gauss_vertices([stresses[i] for i in ids], np.eye(3))
            result = field.cut(
                0,
                x,
                [x, 0.0, 0.0],
                side="plus" if sign == 1 else "minus",
                z_geometry=True,
            )
            if result["area_mm2"] > 1e-8:
                contributions[name] = dict(
                    area_mm2=factor * result["area_mm2"],
                    moment_Nmm=-factor * result["moment_Nmm"][1],
                )
                area = factor * result["area_mm2"]
                axial = factor * result["force_N"][0]
                zc = result["centroid_z_mm"]
                inertia = factor * result["centroidal_int_z2_mm4"]
                local_bend = factor * result["moment_Nmm"][1] - zc * axial
                record = contributions[name]
                record.update(
                    axial_N=axial,
                    centroid_z_mm=zc,
                    inertia_y_mm4=inertia,
                    axial_mean_MPa=axial / area,
                    signed_My_at_own_centroid_Nmm=local_bend,
                )
                if name in ("NA1", "NA2", "PLATE"):
                    depth = c["tp"] if name == "PLATE" else c["stiffener_height"]
                    if name in ("NA1", "NA2") and offset > c["stiffener_flat"]:
                        flat = c["stiffener_flat"]
                        length = (local["plate_length"] - c["column"]["d"]) / 2
                        depth -= (depth - flat) * (offset - flat) / (length - flat)
                    if not np.isclose(inertia, area * depth**2 / 12, rtol=1e-7):
                        raise ValueError(
                            "Expected a full rectangular plate or web-rib root"
                        )
                    fiber = local_bend * (depth / 2) / inertia
                    record["linearized_sigma_xx_bottom_top_MPa"] = [
                        axial / area - fiber,
                        axial / area + fiber,
                    ]
        if "PLATE" not in contributions:
            raise ValueError("Missing plate from full steel cut")
        total = sum(v["moment_Nmm"] for v in contributions.values())
        lo, hi = external["total_bounds_Nmm"]
        ground = factor * np.dot(np.maximum(sign * top_x - cut, 0.0), top_force)
        nodal_wing = float(ground + external["hardware_Nmm"])
        whole_grout = faces["PLATE_BOTTOM/GROUT_TOP"]["action_on_upper_N_Nmm"]
        contact_control = dict(
            top_grout_Fz_N=float(factor * sum(top_force)),
            contact_Fz_N=factor * whole_grout[2],
            top_grout_first_x_Nmm=float(factor * (top_x @ top_force)),
            contact_first_x_Nmm=-factor * whole_grout[4],
            grout_wing_Nmm=float(ground),
            hardware_and_grout_Nmm=nodal_wing,
            relative_difference_to_steel_percent=100
            * abs(nodal_wing - total)
            / max(abs(nodal_wing), abs(total))
            if total or nodal_wing
            else 0.0,
        )
        report[str(sign)] = dict(
            external=external,
            recovered_contact=contact_control,
            steel=contributions,
            plane_section_reference=plane_section_reference(contributions, nodal_wing),
            steel_total_Nmm=total,
            inside_external_bounds=bool(lo <= total <= hi),
        )
    return dict(
        qualified_for_design=False,
        run={k: run[k] for k in ("model_sha256", "input_sha256", "output_sha256")},
        full_width=True,
        symmetry_factor=factor,
        nominal_load_plus_contact=balance["nominal_load_plus_contact"],
        relative_nominal_residual=balance["relative_nominal_residual"],
        full_width_contact_Fz_by_interface_N={
            k: factor * v
            for k, v in balance["vertical_force_on_modeled_upper_N"].items()
        },
        origin_z_mm=0.0,
        cut_x_abs_mm=cut,
        wings=report,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument(
        "--offset",
        type=float,
        default=0.0,
        help="Cut distance outward from the flange face, mm",
    )
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    args.output.write_text(
        json.dumps(review(args.directory, args.offset), indent=2, allow_nan=False)
        + "\n"
    )
