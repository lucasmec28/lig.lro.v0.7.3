"""Concurrent shank, wing and weld demands for independently solved load cases of one assembly."""

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from math import hypot
from pathlib import Path

from .inspect_current import verified_run


def case_signature(model, run):
    settings = deepcopy(model["input"])
    connection = settings["base"]["connection"]
    actions = {k: connection.pop(k) for k in ("N", "M", "V")}
    spec = [
        settings,
        model["assembly"],
        model["symmetry_y"],
        run["contact_method"],
        run["normal_penalty_N_per_mm3"],
        run["kinematics"],
        model["formulation"],
    ]
    return sha256(
        json.dumps(spec, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest(), actions


def case_record(directory):
    def read(name):
        return json.loads((directory / name).read_bytes())

    run, model = verified_run(directory)
    signature, actions = case_signature(model, run)
    digest = run["output_sha256"]
    geometry = run["model_sha256"]
    rods = read("all_anchors.json")
    wing = read("wing.json")
    resistance = read("unit_resistance.json")
    if (
        not rods["anchors"]
        or any(
            r["solution_frd_sha256"] != digest["frd"]
            or r["dat_sha256"] != digest["dat"]
            or r["anchor_id"] != name
            for name, r in rods["anchors"].items()
        )
        or wing["run"]["output_sha256"] != digest
        or wing["run"]["model_sha256"] != geometry
        or resistance["global_frd_sha256"] != digest["frd"]
        or resistance["model_sha256"] != geometry
    ):
        raise ValueError("Component results do not match the completed calculation")
    anchors = {}
    for name, rod in rods["anchors"].items():
        fx, fy, fz, mx, my, mz = rod["nodal_section_N_Nmm"]
        anchors[name] = dict(
            xy_mm=rod["origin_mm"][:2],
            wrench_N_Nmm=[fx, fy, fz, mx, my, mz],
            tension_N=max(0.0, fz),
            compression_N=max(0.0, -fz),
            shear_N=hypot(fx, fy),
            bending_Nmm=hypot(mx, my),
            torsion_Nmm=abs(mz),
        )
    demands = {}
    for name, rod in anchors.items():
        for metric in (
            "tension_N",
            "compression_N",
            "shear_N",
            "bending_Nmm",
            "torsion_Nmm",
        ):
            demands["shank/" + name + "/" + metric] = dict(
                value=rod[metric], wrench_N_Nmm=rod["wrench_N_Nmm"]
            )
    for side, value in wing["wings"].items():
        signed = value["steel_total_Nmm"]
        demands["wing/" + side + "/moment_Nmm"] = dict(
            value=abs(signed),
            signed_Nmm=signed,
            reaction_moment_Nmm=value["recovered_contact"]["hardware_and_grout_Nmm"],
        )
    for record in resistance["fillets"].values():
        for unit in record["units"]:
            key = "fillet/" + unit["joint"] + "/" + unit["side"]
            if key not in demands or unit["ratio"] > demands[key]["value"]:
                demands[key] = dict(
                    value=unit["ratio"], **unit, source_frd=record["frd_sha256"]
                )
    for joint, readings in resistance["cjp"].items():
        for component, row in readings.items():
            demands["cjp/" + joint + "/" + component] = dict(
                value=row["ratio"], **row, source_frd=digest["frd"]
            )
    for local_frd, record in resistance["cjp_terminal"].items():
        for component, row in record["components"].items():
            key = "cjp/" + record["joint"] + "/" + component
            if row["ratio"] > demands[key]["value"]:
                demands[key] = dict(value=row["ratio"], **row, source_frd=local_frd)
    return dict(
        signature=signature,
        actions=actions,
        model_sha256=geometry,
        frd_sha256=digest["frd"],
        assumed_strengths_MPa=resistance["assumed_strengths_MPa"],
        demands=demands,
        interface_Fz_N=wing["full_width_contact_Fz_by_interface_N"],
    )


def envelope(cases):
    if len(cases) < 2:
        raise ValueError("At least two independently solved load cases are required")
    base = next(iter(cases.values()))
    rows = {}
    actions = set()
    for label, case in cases.items():
        if (
            case["signature"] != base["signature"]
            or case["assumed_strengths_MPa"] != base["assumed_strengths_MPa"]
            or case["demands"].keys() != base["demands"].keys()
        ):
            raise ValueError(
                "Connection, supports, materials or component inventory changed"
            )
        key = tuple(case["actions"][k] for k in ("N", "M", "V"))
        if key in actions:
            raise ValueError(
                "Duplicate load case; use a mesh comparison for repeated loads"
            )
        actions.add(key)
        for component, data in case["demands"].items():
            if component not in rows or data["value"] > rows[component]["value"]:
                rows[component] = dict(case=label, actions=case["actions"], **data)
    return dict(
        qualified_for_design=False,
        units="N mm MPa",
        assembly_sha256=base["signature"],
        assumed_strengths_MPa=base["assumed_strengths_MPa"],
        cases={
            k: {
                f: v[f]
                for f in ("actions", "model_sha256", "frd_sha256", "interface_Fz_N")
            }
            for k, v in cases.items()
        },
        governing=rows,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directories", type=Path, nargs="+")
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    if len({d.name for d in a.directories}) != len(a.directories):
        p.error("Use different case names")
    result = envelope({d.name: case_record(d) for d in a.directories})
    a.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
