"""Membrane and bending stresses averaged on the fixed through-thickness cuts of the steel plate."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from .forces import read_stresses
from .global_weld_review import gauss_vertices
from .plane_cuts import SectionField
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


def evaluate(directory):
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
    for name, axis, level, low, high in windows_for_model(
        c, local, model["symmetry_y"]
    ):
        transverse = 1 - axis
        use = (
            (vertices[:, :, axis].min(axis=1) <= level + 1e-7)
            & (vertices[:, :, axis].max(axis=1) >= level - 1e-7)
            & (vertices[:, :, transverse].max(axis=1) > low)
            & (vertices[:, :, transverse].min(axis=1) < high)
        )
        cells = conn[use]
        field = SectionField(xyz[cells], u[cells], local["steel_E"], local["steel_nu"])
        field.stress = gauss_vertices([gp[i] for i in ids[use]], np.eye(3))
        origin = np.array([0.0, 0.0, t / 2])
        origin[axis] = level
        traces = {}
        for side in ("minus", "plus"):
            r = field.cut(
                axis,
                level,
                origin,
                bounds=[(transverse, low, high), (2, 0.0, t)],
                side=side,
                tensor_first_z=True,
            )
            area = t * (high - low)
            if not math.isclose(r["area_mm2"], area, rel_tol=1e-7):
                raise ValueError(
                    "Physical cut crossed a hole or missed steel on " + name
                )
            z_tensor = np.array(r["area_mean_z_tensor_MPa_mm"])
            if not np.allclose(
                area * z_tensor[:, axis],
                r["z_first_traction_Nmm"],
                rtol=1e-8,
                atol=1e-6,
            ):
                raise ValueError(
                    "First tensor moment does not recover the cut traction moment"
                )
            traces[side] = dict(
                faces=plate_faces(r["area_mean_tensor_MPa"], z_tensor, t),
                mean_tensor_MPa=r["area_mean_tensor_MPa"],
                mean_z_tensor_MPa_mm=z_tensor.tolist(),
            )
        out[name] = traces
    cases = [
        (row["equivalent_in_plane_MPa"], window, side, face, row)
        for window, traces in out.items()
        for side, trace in traces.items()
        for face, row in trace["faces"].items()
    ]
    _, window, side, face, row = max(cases, key=lambda entry: entry[0])
    return dict(
        qualified_for_design=False,
        model_sha256=run["model_sha256"],
        frd_sha256=run["output_sha256"]["frd"],
        full_thickness_mm=t,
        half_model=model["symmetry_y"],
        windows=out,
        governing=dict(window=window, side=side, face=face, **row),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(
        json.dumps(evaluate(a.directory), indent=2, allow_nan=False) + "\n"
    )
