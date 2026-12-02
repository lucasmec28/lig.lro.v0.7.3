"""Membrane and bending stresses averaged on the fixed through-thickness cuts of the steel plate."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from .forces import read_stresses
from .global_weld_review import gauss_vertices
from .plane_cuts import SectionField, UnsupportedSection
from .plate_nodal import global_fields
from .section_study import plate_windows


def plate_faces(stress, stress_z, thickness):
    """Least-squares linearization on a constant-width, complete rectangular cut."""
    average = np.asarray(stress)[np.ix_([0, 1], [0, 1])]
    bending = 6 / thickness * np.asarray(stress_z)[np.ix_([0, 1], [0, 1])]
    out = {}
    for surface, tensor in (("bottom", average - bending), ("top", average + bending)):
        sx, sy, txy = tensor[0, 0], tensor[1, 1], tensor[0, 1]
        equivalent = math.sqrt((sx - sy) ** 2 + sx * sy + 3 * txy**2)
        out[surface] = dict(
            sigma_x_MPa=sx,
            sigma_y_MPa=sy,
            tau_xy_MPa=txy,
            equivalent_in_plane_MPa=equivalent,
        )
    return out


def windows_for_model(connection, local, half):
    for name, axis, level, low, high in plate_windows(connection, local):
        yield (name, axis, level, low, high)
        if not half:
            if axis == 0:
                yield (name + " reflected y", axis, level, -high, -low)
            else:
                yield (name + " reflected y", axis, -level, low, high)


def net_ligaments(axis, level, low, high, centers, radius):
    """Intervals left by the real fabrication holes on this one section plane."""
    gaps = []
    for center in centers:
        offset = level - center[axis]
        if abs(offset) >= radius:
            continue
        half = math.sqrt((radius - abs(offset)) * (radius + abs(offset)))
        left, right = (
            max(low, center[1 - axis] - half),
            min(high, center[1 - axis] + half),
        )
        if left < right:
            gaps.append((left, right))
    first = low
    for left, right in sorted(gaps):
        if left > first:
            yield first, left
        first = max(first, right)
    if first < high:
        yield first, high


def tensor_cut(field, axis, level, low, high, t):
    transverse = 1 - axis
    origin = np.array([0.0, 0.0, t / 2])
    origin[axis] = level
    traces = {}
    area = t * (high - low)
    for side in ("minus", "plus"):
        r = field.cut(
            axis,
            level,
            origin,
            bounds=[(transverse, low, high), (2, 0.0, t)],
            side=side,
            tensor_first_z=True,
        )
        if not math.isclose(r["area_mm2"], area, rel_tol=1e-7):
            raise UnsupportedSection(
                "The planned physical rectangle does not recover its net steel area"
            )
        z_tensor = np.array(r["area_mean_z_tensor_MPa_mm"])
        if not np.allclose(
            area * z_tensor[:, axis], r["z_first_traction_Nmm"], rtol=1e-8, atol=1e-6
        ):
            raise ValueError(
                "First tensor moment does not recover the cut traction moment"
            )
        traces[side] = dict(
            faces=plate_faces(r["area_mean_tensor_MPa"], z_tensor, t),
            mean_tensor_MPa=r["area_mean_tensor_MPa"],
            mean_z_tensor_MPa_mm=z_tensor.tolist(),
        )
    return traces


def curved_tensor_cut(field, u, material, axis, level, low, high, t):
    """Refine only curved cells intersecting this ligament. Control both face tensors."""
    from .curved_plate_window import crossing_children

    transverse = 1 - axis
    active = (
        (field.lo[:, axis] <= level + field.tol)
        & (field.hi[:, axis] >= level - field.tol)
        & (field.hi[:, transverse] > low)
        & (field.lo[:, transverse] < high)
    )
    curved = np.flatnonzero(active & ~field.straight)
    straight = active & field.straight
    previous = None
    for depth in (2, 3, 4, 5):
        parts = [
            crossing_children(
                field.xyz[i],
                u[i],
                material,
                axis,
                level,
                depth,
                vertex_stress=field.stress[i],
            )
            for i in curved
        ]
        parts = [p for p in parts if p is not None]
        xyz = np.concatenate([field.xyz[straight], *[p[0] for p in parts]])
        child = SectionField(xyz, np.zeros_like(xyz), *material)
        child.stress = np.concatenate([field.stress[straight], *[p[1] for p in parts]])
        report = tensor_cut(child, axis, level, low, high, t)
        vector = np.array(
            [
                list(row.values())
                for side in report.values()
                for row in side["faces"].values()
            ]
        )
        if previous is not None:
            delta = np.abs(vector - previous)
            if np.all(delta <= 0.005 + 0.0005 * np.maximum(abs(vector), abs(previous))):
                return report, dict(
                    curved_cells=len(curved),
                    depth=depth,
                    max_component_change_MPa=float(delta.max()),
                )
        previous = vector
    raise UnsupportedSection("Curved ligament integration did not reach its tolerance")


def evaluate(directory, *, allow_partial=False, net_sections=False):
    run, model, xyz, u, groups = global_fields(directory)
    c = model["input"]["base"]["connection"]
    if c["stiffener_detail"] != "both":
        raise ValueError("These physical windows apply to the six-rib geometry")
    local = model["input"]["local"]
    gp = read_stresses(directory / "base.dat")
    t = c["tp"]
    conn = groups["PLATE"]
    ids = np.array(model["sets"]["PLATE"])
    vertices = xyz[conn[:, :4]]
    out = {}
    missing = []
    physical_sections = {}
    centers = [(a["x"], a["y"]) for a in model["preparation"]["anchors"]]
    radius = model["assembly"]["plate_hole"] / 2
    material = (local["steel_E"], local["steel_nu"])
    # Bernstein bounds retain a curved edge that bulges past the corner coordinates.
    x = xyz[conn]
    if net_sections:
        from .curved_plate_window import _EDGES

        hull = np.concatenate(
            (vertices, 2 * x[:, 4:] - vertices[:, _EDGES].mean(axis=2)), axis=1
        )
    else:
        hull = vertices
    for name, axis, level, low, high in windows_for_model(
        c, local, model["symmetry_y"]
    ):
        transverse = 1 - axis
        use = (
            (hull[:, :, axis].min(axis=1) <= level + 1e-7)
            & (hull[:, :, axis].max(axis=1) >= level - 1e-7)
            & (hull[:, :, transverse].max(axis=1) > low)
            & (hull[:, :, transverse].min(axis=1) < high)
        )
        cells = conn[use]
        field = SectionField(xyz[cells], u[cells], *material)
        field.stress = gauss_vertices([gp[i] for i in ids[use]], np.eye(3))
        segments = (
            list(net_ligaments(axis, level, low, high, centers, radius))
            if net_sections
            else [(low, high)]
        )
        if not segments:
            missing.append(name)
        for lo, hi in segments:
            tag = (
                name
                if (lo, hi) == (low, high)
                else f"{name} · ligamento [{lo:g},{hi:g}]"
            )
            quadrature = None
            try:
                try:
                    result = tensor_cut(field, axis, level, lo, hi, t)
                except UnsupportedSection:
                    if not net_sections:
                        raise
                    result, quadrature = curved_tensor_cut(
                        field, u[cells], material, axis, level, lo, hi, t
                    )
            except UnsupportedSection:
                if not allow_partial:
                    raise
                missing.append(tag)
                continue
            out[tag] = result
            if (lo, hi) != (low, high) or quadrature is not None:
                physical_sections[tag] = dict(
                    original_window=name,
                    interval_mm=[lo, hi],
                    area_mm2=t * (hi - lo),
                    quadrature=quadrature,
                )
    cases = [
        (row["equivalent_in_plane_MPa"], window, side, face, row)
        for window, traces in out.items()
        for side, trace in traces.items()
        for face, row in trace["faces"].items()
    ]
    peak = None
    if cases:
        _, window, side, face, row = max(cases, key=lambda entry: entry[0])
        peak = dict(window=window, side=side, face=face, **row)
    return dict(
        qualified_for_design=False,
        model_sha256=run["model_sha256"],
        frd_sha256=run["output_sha256"]["frd"],
        full_thickness_mm=t,
        half_model=model["symmetry_y"],
        windows=out,
        missing_windows=missing,
        physical_ligaments=physical_sections,
        governing=peak,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument(
        "--net-sections",
        action="store_true",
        help="Integrate separate physical ligaments around the fabrication holes",
    )
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(
        json.dumps(
            evaluate(a.directory, net_sections=a.net_sections),
            indent=2,
            allow_nan=False,
        )
        + "\n"
    )
