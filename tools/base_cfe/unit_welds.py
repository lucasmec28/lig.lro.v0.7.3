"""Evaluate concurrent force vectors per unit of actual rib fillet and CJP length."""

import argparse
import json
from pathlib import Path

import numpy as np

from .forces import read_stresses
from .global_weld_review import throat_cut, throats, whole_rib_throats
from .plate_nodal import global_fields


def review_fillets(directory):
    run, model, xyz, u, groups = global_fields(directory)
    local = model["input"]["local"]
    material = (local["steel_E"], local["steel_nu"])
    leg = model["solid_rib_fillets"]["leg_mm"]
    stresses = read_stresses(directory / "base.dat")
    results = {}
    for name, cells in groups.items():
        if not name.startswith("W_"):
            continue
        gauss = [stresses[i] for i in model["sets"][name]]
        for attachment, *geometry in throats(model, name):
            results[name + "/" + attachment] = throat_cut(
                xyz[cells],
                u[cells],
                material,
                leg,
                *geometry,
                gauss=gauss,
                unit_lengths=True,
            )
    if not results:
        raise ValueError("The requested case has no modeled fillets")
    return dict(
        qualified_for_design=False,
        model_sha256=run["model_sha256"],
        input_sha256=run["input_sha256"],
        output_sha256=run["output_sha256"],
        leg_mm=leg,
        throats=results,
    )


def fillet_summary(report):
    t = report["leg_mm"] / np.sqrt(2.0)
    if not np.isfinite(t) or t <= 0:
        raise ValueError("Invalid throat size")
    out = {}
    for name, sides in report["throats"].items():
        rows = {}
        for side, record in sides.items():
            critical = max(
                record["unit_lengths"], key=lambda r: r["resultant_N_per_mm"]
            )
            normalised = critical["resultant_N_per_mm"] / t
            rows[side] = dict(
                interval_from_root_mm=critical["length_interval_mm"],
                whole_mean_MPa=record["mean_MPa"],
                peak_unit_mean_MPa=normalised,
                demand_N_mm=critical["resultant_N_per_mm"],
                required_fw_over_gamma_w2_MPa=normalised / 0.6,
            )
        out[name] = rows
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument(
        "--whole-rib-mesh", type=Path, help="Geometry of a complete web-rib submodel"
    )
    args = p.parse_args()
    report = (
        whole_rib_throats(args.directory, args.whole_rib_mesh, unit_lengths=True)
        if args.whole_rib_mesh
        else review_fillets(args.directory)
    )
    report["governing_unit_per_side"] = fillet_summary(report)
    args.output.write_text(
        json.dumps(report, separators=(",", ":"), allow_nan=False) + "\n"
    )
