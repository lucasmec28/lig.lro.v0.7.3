"""Compare concurrent unit-length weld actions with NBR 8800 Table 9 resistances."""

import argparse
import json
import math
from pathlib import Path

from .inspect_current import verified_run
from .rib_weld_lines import load_packaged_weld_solver
from .unit_welds import fillet_summary


def evaluate(
    directory, fw=None, rib_fy=None, flange_fy=None, local_fillets=(), local_cjps=()
):
    """Design-level applied actions and ordinary-combination factors. Diagnostic only."""
    load_packaged_weld_solver()
    from lro.column_base_weld import G1, G2, cjp_resistance, fillet_line_resistance

    def read(path):
        return json.loads(path.read_bytes())

    run, model = verified_run(directory)
    mesh_sha = run["model_sha256"]
    c = model["input"]["base"]["connection"]
    detail = c["stiffener_detail"]
    if detail not in ("web", "flange", "both"):
        raise ValueError("No modeled rib welds in the selected project")
    has_cjp = detail in ("flange", "both")
    if local_cjps and not has_cjp:
        raise ValueError("This project has no lateral CJP joints")
    from lro.models import STEELS

    selected = {"weld_fu": c.get("rib_weld_fu")}
    grades = {}
    if has_cjp:
        grades = {
            "rib_fy": c.get("rib_steel"),
            "flange_fy": c.get("column_weld", {}).get("column_steel"),
        }
        selected.update(
            {
                key: STEELS[grade].fy if grade in STEELS else None
                for key, grade in grades.items()
            }
        )
    explicit = {"weld_fu": fw, "rib_fy": rib_fy, "flange_fy": flange_fy}
    sources = {
        key: ("explicit_diagnostic" if explicit[key] is not None else "project")
        for key in selected
    }
    fw = fw if fw is not None else selected["weld_fu"]
    if has_cjp:
        rib_fy = rib_fy if rib_fy is not None else selected["rib_fy"]
        flange_fy = flange_fy if flange_fy is not None else selected["flange_fy"]
    strengths = dict(weld_fu=fw)
    if has_cjp:
        strengths.update(rib_fy=rib_fy, flange_fy=flange_fy)
    for value in strengths.values():
        if (
            isinstance(value, bool)
            or not isinstance(value, (float, int))
            or not math.isfinite(value)
            or value <= 0
        ):
            raise ValueError(
                "Positive finite material strengths in MPa are required for the active joints"
            )
    fillets = read(directory / "unit_welds.json")
    if (
        mesh_sha != fillets["model_sha256"]
        or run["output_sha256"] != fillets["output_sha256"]
    ):
        raise ValueError("Global weld records belong to different calculations")
    joints = {}
    cjp_strengths = {}
    if has_cjp:
        cjp = read(directory / "unit_cjp.json")
        if (
            mesh_sha != cjp["model_sha256"]
            or run["output_sha256"] != cjp["outputs"]
            or not cjp["joints"]
        ):
            raise ValueError(
                "Global CJP records belong to a different or incomplete calculation"
            )
        joints = cjp["joints"]
        section = cjp_resistance(
            1.0, c["flange_stiffener_t"], c["column"]["tf"], rib_fy, flange_fy
        )
        cjp_strengths = dict(normal=section["R_normal_N"], shear=section["R_shear_N"])
    leg = fillets["leg_mm"]
    if leg != c["rib_fillet_leg"]:
        raise ValueError("Reported fillet leg disagrees with project geometry")
    fillet_rd = fillet_line_resistance(leg, fw)
    global_frd = fillets["output_sha256"]["frd"]
    result = dict(
        qualified_for_design=False,
        model_sha256=mesh_sha,
        global_frd_sha256=global_frd,
        assumed_strengths_MPa=strengths,
        material_source=sources,
        project_grades=grades,
        gamma_a1=G1,
        gamma_w2=G2,
        fillet_leg_mm=leg,
        fillet_Rd_N_per_mm=fillet_rd,
        CJP_Rd_N_per_mm=cjp_strengths,
        fillets={},
        cjp={},
    )
    reports = [("global", global_frd, fillets)]
    for path in local_fillets:
        local = read(path)
        if local["source_frd_sha256"] != global_frd or local["leg_mm"] != leg:
            raise ValueError(
                "Local weld forces require matching global solution and leg"
            )
        reports.append(
            (local["solution_frd_sha256"], local["solution_frd_sha256"], local)
        )
    for tag, frd, report in reports:
        entries = []
        for name, sides in fillet_summary(report).items():
            for side, row in sides.items():
                entries.append(
                    dict(
                        joint=name,
                        side=side,
                        interval_mm=row["interval_from_root_mm"],
                        Sd_N_per_mm=row["demand_N_mm"],
                        ratio=row["demand_N_mm"] / fillet_rd,
                    )
                )
        result["fillets"][tag] = dict(
            frd_sha256=frd,
            units=entries,
            governing=max(entries, key=lambda e: e["ratio"]),
        )

    def governing_components(rows):
        ans = {}
        for component, rd in result["CJP_Rd_N_per_mm"].items():
            col = component + "_N_per_mm"
            trace, unit = max(rows, key=lambda e: abs(e[1][col]))
            ans[component] = dict(
                trace=trace,
                interval_mm=unit["height_mm"],
                normal_Sd_N_per_mm=unit["normal_N_per_mm"],
                shear_Sd_N_per_mm=unit["shear_N_per_mm"],
                ratio=abs(unit[col]) / rd,
            )
        return ans

    for joint, sections in joints.items():
        result["cjp"][joint] = governing_components(
            [
                (trace, unit)
                for trace, values in sections.items()
                for unit in values["unit_lengths"]
            ]
        )
    result["cjp_terminal"] = {}
    for path in local_cjps:
        local = read(path)
        length = local["length_mm"]
        if (
            local["parent_frd"] != global_frd
            or local["joint"] not in result["cjp"]
            or not math.isclose(length, 1.0)
            or not math.isclose(local["area_mm2"], section["A_MB_mm2"], rel_tol=1e-7)
        ):
            raise ValueError(
                "Terminal joint requires matching global source and effective unit section"
            )
        high = c["flange_stiffener_height"]
        limits = [high - length, high]
        rows = [
            (f"nodal/{name}", dict(height_mm=limits, **row))
            for name, row in local["traces"]["0.0"].items()
        ]
        for side, reading in local["rib_tip_horizontal_cut"].items():
            fx, fy, fz = reading["force_N"]
            rows.append(
                (
                    f"tip_equilibrium/{side}",
                    dict(
                        height_mm=limits,
                        normal_N_per_mm=fy / length,
                        shear_N_per_mm=math.hypot(fx, fz) / length,
                    ),
                )
            )
        tensors = {}
        for solid, properties in local["direct_tensor_traces"].items():
            fy = rib_fy if solid == "rib" else flange_fy
            vm = properties["mises_of_mean_tensor_MPa"]
            tensors[solid] = dict(**properties, elastic_average_ratio=vm / (fy / G1))
        result["cjp_terminal"][local["frd_sha256"]] = dict(
            joint=local["joint"],
            target_mm=local["target_mm"],
            margin_mm=local["margin_mm"],
            deck_sha256=local["deck_sha256"],
            components=governing_components(rows),
            elastic_tensor_check=tensors,
        )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument(
        "--fw",
        type=float,
        help="Weld ultimate strength, MPa; defaults to the project specification",
    )
    p.add_argument(
        "--rib-fy", type=float, help="Required for active lateral CJP joints"
    )
    p.add_argument(
        "--flange-fy", type=float, help="Required for active lateral CJP joints"
    )
    p.add_argument("--local-fillet", action="append", type=Path, default=[])
    p.add_argument("--local-cjp", action="append", type=Path, default=[])
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report = evaluate(
        a.directory, a.fw, a.rib_fy, a.flange_fy, a.local_fillet, a.local_cjp
    )
    a.output.write_text(json.dumps(report, allow_nan=False, indent=2) + "\n")
