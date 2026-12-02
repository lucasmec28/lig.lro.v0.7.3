"""Compare two load-increment schedules on one identical nonlinear contact mesh."""

import argparse
import json
from pathlib import Path

from .inspect_current import verified_run
from .section_review import change
from .unit_convergence import paired_units


def normalized_deck(directory):
    text = (directory / "base.inp").read_text().splitlines()
    indices = [i for i, line in enumerate(text) if line.upper().startswith("*STATIC")]
    if len(indices) != 1:
        raise ValueError("Expected one static step")
    i = indices[0] + 1
    dt, duration, minimum, maximum = map(float, text[i].split(","))
    if dt != maximum:
        raise ValueError("Expected equal initial and maximum increments")
    text[i] = repr((duration, minimum))
    return text, maximum


def compare(first, second):
    records = []
    for directory in (first, second):
        run, mesh = verified_run(directory)
        deck, increment = normalized_deck(directory)
        if increment != run.get("maximum_load_increment", 0.25):
            raise ValueError("The step controls do not match the solver receipt")

        def read(name):
            return json.loads((directory / (name + ".json")).read_bytes())

        windows, fillets, anchors = (
            read("nodal"),
            read("unit_welds"),
            read("all_anchors"),
        )
        frd = run["output_sha256"]["frd"]
        if (
            windows["solution_frd_sha256"] != frd
            or fillets["output_sha256"] != run["output_sha256"]
            or fillets["model_sha256"] != run["model_sha256"]
            or any(a["solution_frd_sha256"] != frd for a in anchors["anchors"].values())
        ):
            raise ValueError("Section records do not match the solved case")
        records.append(
            (run, deck, increment, windows["windows"], fillets, anchors["anchors"])
        )
        tolerance = mesh["input"]["local"]["convergence_percent"]
        del mesh
    a, b = records
    if (
        a[0]["model_sha256"] != b[0]["model_sha256"]
        or a[0]["executable_sha256"] != b[0]["executable_sha256"]
        or a[1] != b[1]
        or a[2] == b[2]
        or a[3].keys() != b[3].keys()
        or a[5].keys() != b[5].keys()
    ):
        raise ValueError(
            "Use the same mesh, loading, contacts, solver and sections, with different step sizes"
        )
    windows = {}
    for name in a[3]:
        windows[name] = {}
        for side in ("minus", "plus"):
            values = [
                v[3][name]["sides"][side]["weak_balanced_Mnn_Mnt"] for v in records
            ]
            windows[name][side] = [change(x, y)["percent"] for x, y in zip(*values)]
    anchors = {}
    for name in a[5]:
        values = [v[5][name]["nodal_section_N_Nmm"] for v in records]
        anchors[name] = dict(
            wrenches_N_Nmm=values,
            absolute_difference=[abs(x - y) for x, y in zip(*values)],
        )
    keys = (
        "model_sha256",
        "input_sha256",
        "output_sha256",
        "executable_sha256",
        "maximum_load_increment",
        "elapsed_seconds",
        "normalized_equilibrium_error",
    )
    return dict(
        qualified_for_design=False,
        runs=[{k: v[0][k] for k in keys} for v in records],
        windows=windows,
        anchors=anchors,
        throats=paired_units(a[4], b[4], tolerance),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(
        json.dumps(compare(args.first, args.second), allow_nan=False, indent=2) + "\n"
    )
