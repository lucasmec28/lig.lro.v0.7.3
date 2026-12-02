"""Compare the same physical fillet throats and fixed one-millimetre intervals in two global meshes."""

import argparse
import json
from pathlib import Path

from .inspect_current import verified_run
from .section_review import change


def paired_units(before, after, tolerance):
    if (
        before["leg_mm"] != after["leg_mm"]
        or before["throats"].keys() != after["throats"].keys()
    ):
        raise ValueError("Fillet size or physical throat set changed")
    if not 0 < tolerance < 100:
        raise ValueError("Invalid mesh tolerance")
    result = {}
    for name, sides in before["throats"].items():
        other = after["throats"][name]
        if sides.keys() != other.keys():
            raise ValueError("Physical trace set changed")
        for side, record in sides.items():
            next_record = other[side]
            rows = record["unit_lengths"]
            next_rows = next_record["unit_lengths"]
            if not rows or (
                [r["length_interval_mm"] for r in rows]
                != [r["length_interval_mm"] for r in next_rows]
            ):
                raise ValueError("Physical intervals changed")
            mean = change(record["mean_MPa"], next_record["mean_MPa"])
            old = max(rows, key=lambda r: r["resultant_N_per_mm"])
            new = max(next_rows, key=lambda r: r["resultant_N_per_mm"])
            peak_change = change(old["resultant_N_per_mm"], new["resultant_N_per_mm"])
            fixed = [
                dict(
                    interval_mm=row["length_interval_mm"],
                    **change(row["resultant_N_per_mm"], revised["resultant_N_per_mm"]),
                )
                for row, revised in zip(rows, next_rows)
            ]
            result[name + "/" + side] = dict(
                whole_mean_MPa=mean,
                peak_N_per_mm=peak_change,
                peak_intervals_mm=[
                    old["length_interval_mm"],
                    new["length_interval_mm"],
                ],
                fixed_units=len(fixed),
                exceeding_units=sum(v["percent"] > tolerance for v in fixed),
                worst_fixed_unit=max(fixed, key=lambda v: v["percent"]),
            )
    return result


def compare(first, second):
    def load_case(directory):
        run, model = verified_run(directory)
        units = json.loads((directory / "unit_welds.json").read_text())
        if (
            run["model_sha256"] != units["model_sha256"]
            or run["output_sha256"] != units["output_sha256"]
        ):
            raise ValueError("Results are from a different solver output")
        inputs = (
            model["input"],
            model["assembly"],
            model["symmetry_y"],
            run["contact_method"],
            run["normal_penalty_N_per_mm3"],
        )
        return inputs, units

    a, first_report = load_case(first)
    b, second_report = load_case(second)
    if a != b or first_report["model_sha256"] == second_report["model_sha256"]:
        raise ValueError(
            "Expected distinct meshes of the same physical connection and loads"
        )
    tol = a[0]["local"]["convergence_percent"]
    values = paired_units(first_report, second_report, tol)
    return dict(
        qualified_for_design=False,
        tolerance_percent=tol,
        global_mesh_sha256=[
            first_report["model_sha256"],
            second_report["model_sha256"],
        ],
        throats=values,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(
        json.dumps(compare(a.first, a.second), indent=2, allow_nan=False) + "\n"
    )
