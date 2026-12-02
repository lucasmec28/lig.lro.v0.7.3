"""Signed contributions to one physical plate cut, split by width and thickness."""

import argparse
import json
from pathlib import Path

import numpy as np
from .plane_cuts import SectionField
from .strip_balance import read_patch


def evaluate(directory, across=8, deep=5):
    if across < 1 or deep < 1:
        raise ValueError("Positive subdivision counts required")
    rec, xyz, u, groups, material, _ = read_patch(directory)
    _, axis, level, lo, hi = rec["window"]
    t = 2 * rec["cut"]["origin_mm"][2]
    transverse = 1 - axis
    plate = groups["PLATE"]
    x = xyz[plate[:, :4], axis]
    cells = plate[(x.min(axis=1) <= level + 1e-7) & (x.max(axis=1) >= level - 1e-7)]
    field = SectionField(xyz[cells], u[cells], *material)
    width = hi - lo
    origin = np.array([0.0, 0.0, t / 2])
    origin[axis] = level
    edges = np.linspace(lo, hi, across + 1)
    zedges = np.linspace(0, t, deep + 1)
    result = {}
    for side in ("minus", "plus"):
        vals = []
        for low, high in zip(edges, edges[1:]):
            row = []
            for bottom, top in zip(zedges, zedges[1:]):
                bounds = [(transverse, low, high), (2, bottom, top)]
                a = field.cut(axis, level, origin, bounds=bounds, side=side)
                if not np.isclose(
                    a["area_mm2"], (high - low) * (top - bottom), rtol=1e-7
                ):
                    raise ValueError("Incomplete tile area")
                row.append(a["z_first_traction_Nmm"][transverse] / width)
            vals.append(row)
        entire = field.cut(
            axis, level, origin, bounds=[(transverse, lo, hi), (2, 0.0, t)], side=side
        )
        total = entire["z_first_traction_Nmm"][transverse] / width
        if not np.isclose(np.sum(vals), total, rtol=1e-8, atol=1e-8):
            raise ValueError("The tiles do not reproduce the original signed action")
        result[side] = dict(contributions=vals, total=total)
    return dict(
        source_frd_sha256=rec["frd_sha256"],
        width_edges_mm=edges.tolist(),
        depth_edges_mm=zedges.tolist(),
        Mnt_Nmm_per_mm=result,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(json.dumps(evaluate(a.directory), allow_nan=False) + "\n")
