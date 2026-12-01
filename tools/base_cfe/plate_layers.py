"""Resolve the contribution to plate bending and torsion by physical depth."""

import argparse
import json
from itertools import pairwise
from pathlib import Path

import numpy as np

from .curved_plate_window import checked_window
from .plane_cuts import SectionField
from .strip_balance import read_patch


def width_bands(directory, count):
    """Partition the same physical cut to identify cancellation of signed moments."""
    if count < 1:
        raise ValueError("At least one interval is required")
    record, xyz, u, groups, material, _ = read_patch(directory)
    _, axis, level, low, high = record["window"]
    ids = groups["PLATE"]
    field = SectionField(xyz[ids], u[ids], *material)
    edges = np.linspace(low, high, count + 1)
    thickness = 2 * record["cut"]["origin_mm"][2]
    limits = {side: [] for side in ("minus", "plus")}
    keys = ("Mnn_Nmm_per_mm", "Mnt_Nmm_per_mm")
    for start, end in pairwise(edges):
        cut = checked_window(
            field, u[ids], material, axis, level, start, end, thickness
        )
        for side, rows in limits.items():
            fraction = (end - start) / (high - low)
            rows.append(
                {
                    "transverse_mm": [start, end],
                    "fraction_of_width": fraction,
                    "contribution": {
                        k: cut["limits"][side][k] * fraction for k in keys
                    },
                }
            )
    for side, rows in limits.items():
        for key in keys:
            total = sum(row["contribution"][key] for row in rows)
            if not np.isclose(
                total, record["cut"]["limits"][side][key], rtol=0.0005, atol=0.01
            ):
                raise ValueError("Width intervals do not recover the verified section")
    return {
        "frd_sha256": record["frd_sha256"],
        "window": record["window"],
        "limits": limits,
    }


def layers(directory):
    record, xyz, u, groups, material, _ = read_patch(directory)
    _, axis, level, low, high = record["window"]
    limits = (0.0, 12.5, 20.0, 23.0, 24.0, 24.75, 25.0)
    width = high - low
    cells = groups["PLATE"]
    coords = xyz[cells[:, :4], axis]
    candidate = (coords.min(axis=1) <= level + 1e-8) & (
        coords.max(axis=1) >= level - 1e-8
    )
    cells = cells[candidate]
    field = SectionField(xyz[cells], u[cells], *material)
    result = {}
    for side, total in record["cut"]["limits"].items():
        values = []
        for start, end in pairwise(limits):
            v = field.cut(
                axis,
                level,
                record["cut"]["origin_mm"],
                side=side,
                bounds=[(1 - axis, low, high), (2, start, end)],
            )
            if not np.isclose(v["area_mm2"], width * (end - start), rtol=1e-7):
                raise ValueError("Incomplete plate depth interval")
            m = np.array(v["z_first_traction_Nmm"]) / width
            values.append(
                {
                    "z_mm": [start, end],
                    "Mnt_Nmm_per_mm": m[1 - axis],
                    "Mnn_Nmm_per_mm": m[axis],
                }
            )
        for term in ("Mnt_Nmm_per_mm", "Mnn_Nmm_per_mm"):
            if not np.isclose(
                sum(v[term] for v in values), total[term], rtol=1e-7, atol=1e-6
            ):
                raise ValueError(
                    "Depth intervals do not recover the complete verified section"
                )
        result[side] = values
    return {
        "frd_sha256": record["frd_sha256"],
        "window": record["window"],
        "limits": result,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--width-bands", type=int, help="Split the width into equal intervals"
    )
    parser.add_argument("--output", type=Path, required=True)
    a = parser.parse_args()
    result = (
        layers(a.directory)
        if a.width_bands is None
        else width_bands(a.directory, a.width_bands)
    )
    a.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
