"""Resultants on the welded upper assembly from CCX integrated contact output."""

import argparse
import json
import re
from pathlib import Path

import numpy as np
from .contact_actions import read_pairs
from .inspect_current import verified_run


def summarize(pairs, tp, expected, *, anchor_ids=None, plate_length=None):
    """Use first-surface action as printed by CCX. Rebase moments to plate top."""
    faces = {}
    for name, values in pairs.items():
        slave, master = name.split("/")
        if slave.startswith("PLATE_") and (
            master == "GROUT_TOP" or master.endswith("_LOWER_TOP")
        ):
            sign = 1
            face_z = 0.0
        elif master.startswith("PLATE_") and slave.endswith("_WASHER_BOTTOM"):
            sign = -1
            face_z = tp
        elif (
            master.startswith("PLATE_")
            and master.endswith("_HOLE")
            and slave.endswith("_PLATE_SHAFT")
        ):
            sign = -1
            face_z = None
        else:
            continue
        v = sign * np.asarray(values, dtype=float)
        if v.shape != (6,) or not np.isfinite(v).all():
            raise ValueError("Invalid contact resultant")
        faces[name] = {"action_on_upper_N_Nmm": v.tolist()}
        if face_z is not None and abs(v[2]) > 1.0e-8:
            # Effective location in the nominal face plane from the contact wrench.
            faces[name]["effective_x_mm"] = (face_z * v[0] - v[4]) / v[2]
            faces[name]["effective_y_mm"] = (v[3] + face_z * v[1]) / v[2]
    anchors = {
        p.split("/")[0][: -len("_GROUT_SHAFT")] for p in pairs if "_GROUT_SHAFT/" in p
    }
    if anchor_ids is not None and anchors != set(anchor_ids):
        raise ValueError("Incomplete anchor contact inventory")
    expected_faces = {"PLATE_BOTTOM/GROUT_TOP"}
    for a in anchors:
        expected_faces.update(
            (
                f"PLATE_{a}_LOWER/{a}_LOWER_TOP",
                f"{a}_WASHER_BOTTOM/PLATE_{a}_UPPER",
                f"{a}_PLATE_SHAFT/PLATE_{a}_HOLE",
            )
        )
    if not anchors or set(faces) != expected_faces:
        raise ValueError("Incomplete upper assembly face inventory")
    total = np.sum([v["action_on_upper_N_Nmm"] for v in faces.values()], axis=0)
    f = total[:3]
    m = total[3:] - np.cross([0.0, 0.0, tp], f)
    expected = np.asarray(expected, dtype=float)
    wrench = np.r_[f, m]
    if expected.shape == (6,):
        components = np.arange(6)
    elif expected.shape == (3,):
        components = np.array([0, 2, 4])
    else:
        raise ValueError("Expected three symmetry components or all six components")
    if not np.isfinite(expected).all():
        raise ValueError("Invalid applied load")
    residual = wrench[components] + expected
    labels = ("Fx_N", "Fy_N", "Fz_N", "Mx_Nmm", "My_Nmm", "Mz_Nmm")
    by_family = dict(grout=0.0, lower_nuts=0.0, washers=0.0, shaft_bearing=0.0)
    for name, value in faces.items():
        if name == "PLATE_BOTTOM/GROUT_TOP":
            family = "grout"
        elif name.endswith("_LOWER_TOP"):
            family = "lower_nuts"
        elif "_WASHER_BOTTOM/" in name:
            family = "washers"
        else:
            family = "shaft_bearing"
        by_family[family] += value["action_on_upper_N_Nmm"][2]
    result = {
        "faces": faces,
        "contact_F_N": f.tolist(),
        "moment_at_plate_top_Nmm": m.tolist(),
        "nominal_load_plus_contact": dict(
            zip((labels[i] for i in components), residual.tolist())
        ),
        "vertical_force_on_modeled_upper_N": by_family,
        "sum_contact_and_load_Fx_Fz_My": residual[
            [0, 2, 4] if expected.size == 6 else [0, 1, 2]
        ].tolist(),
    }
    if plate_length is not None:
        if not np.isfinite(plate_length) or plate_length <= 0:
            raise ValueError("Invalid plate length")
        scale = np.where(components < 3, 1.0, plate_length)
        reference = max(abs(expected / scale))
        if reference:
            result["relative_nominal_residual"] = float(
                max(abs(residual / scale)) / reference
            )
    return result


def model_balance(run, model, pairs):
    c = model["input"]["base"]["connection"]
    if c["shear_path"] != "anchors":
        raise ValueError("This upper-body balance requires shear by anchor bearing")
    f = run["load_equilibrium"]["force"]
    m = run["load_equilibrium"]["moment_at_plate_top"]
    expected = [f[0], f[2], m[1]] if model["symmetry_y"] else [*f, *m]
    return summarize(
        {"/".join(k): v for k, v in pairs.items()},
        c["tp"],
        expected,
        anchor_ids=[k for k in model["sets"] if re.fullmatch(r"A\d+", k)],
        plate_length=model["input"]["local"]["plate_length"],
    )


def current(path):
    run, model = verified_run(path)
    pairs = read_pairs(
        path / "base.dat", [(s["slave"], s["master"]) for s in model["contact_pairs"]]
    )
    return model_balance(run, model, pairs)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--r09", required=True, type=Path)
    p.add_argument("--model", type=Path, action="append", default=[])
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    historical = json.loads(args.r09.read_text())
    if (
        historical["case"][:13] != "Synthetic NMV"
        or historical["global_models"]["E"]["run"]["input_sha256"]
        != "7a228d104f3b6208d479a8ae234d0de631d55a4f5c8c59cac2ea1ee80d7e86db"
    ):
        raise ValueError("Expected archived R09 NMV case")
    data = {
        k: summarize(
            model["contact_N_Nmm"], 25.0, np.array([1000.0, -20000.0, 1500000.0])
        )
        for k, model in historical["global_models"].items()
    }
    for path in args.model:
        if path.name in data:
            raise ValueError("Duplicate model name")
        data[path.name] = current(path)
    args.output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
