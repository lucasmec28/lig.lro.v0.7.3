"""Resultants on the welded upper assembly from CCX integrated contact output."""

import argparse
import json
from pathlib import Path

import numpy as np
from .contact_actions import read_pairs
from .inspect_current import verified_run


def summarize(pairs, tp, expected):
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
    reduced = np.array([f[0], f[2], m[1]])
    return {
        "faces": faces,
        "contact_F_N": f.tolist(),
        "moment_at_plate_top_Nmm": m.tolist(),
        "sum_contact_and_load_Fx_Fz_My": (reduced + expected).tolist(),
    }


def current(path):
    run, model = verified_run(path)
    if not model.get("symmetry_y"):
        raise ValueError("This balance projects the y=0 half-model onto Fx, Fz, My")
    pairs = read_pairs(
        path / "base.dat", [(s["slave"], s["master"]) for s in model["contact_pairs"]]
    )
    f = run["load_equilibrium"]["force"]
    m = run["load_equilibrium"]["moment_at_plate_top"]
    return summarize(
        {"/".join(k): v for k, v in pairs.items()},
        model["input"]["base"]["connection"]["tp"],
        np.array([f[0], f[2], m[1]]),
    )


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
