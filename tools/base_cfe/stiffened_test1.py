"""Independent elastic rigid-plate comparison with published Test #1 (DOI 10.1177/87552930231165322)."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.linalg import solve

# N, mm, MPa. Positive vertical displacement moves the plate towards the grout.
PLATE = 360.0
GROUT_DEPTH = 50.0
ROW_X = 140.0  # 40 mm edge distance
A_SHANK = math.pi * 20.0**2 / 4
A_THREAD = math.pi * 17.65**2 / 4
E_STEEL = 200000.0  # assumed for both steel components
LEVER = 2080.0
I_COLUMN = (225.0 * 220.0**3 - (225.0 - 10.0) * 190.0**3) / 12
K_MEASURED = 9756.0  # kN m/rad, Table 7
THREAD_YIELD = 885.0  # MPa, coupon from threaded anchor, Materials section


def compliance_matrix(
    x, y, pitch, e_concrete, e_grout, nu=0.20, grout_depth=GROUT_DEPTH
):
    # Exact rectangle integral of 1/r at each collocation point on the surface.
    def primitive(a, b):
        return a * np.arcsinh(b / np.abs(a)) + b * np.arcsinh(a / np.abs(b))

    dx = x[:, None] - x
    dy = y[:, None] - y
    h = pitch / 2
    value = (
        primitive(dx + h, dy + h)
        - primitive(dx - h, dy + h)
        - primitive(dx + h, dy - h)
        + primitive(dx - h, dy - h)
    )
    influence = (1 - nu**2) * value / (math.pi * e_concrete)
    influence.flat[:: len(x) + 1] += grout_depth / e_grout
    return influence


def specimen(
    n=32,
    e_concrete=25000.0,
    e_grout=25000.0,
    thread_length=200.0,
    nut_d=32.0,
    grout_footprint="intact",
):
    # 545 mm anchorage from the top of the foundation plus 50 mm grout to the lower plate face.
    length = 545.0 + GROUT_DEPTH
    if not 0 <= thread_length <= 300.0 or min(e_concrete, e_grout, nut_d) <= 0 or n < 8:
        raise ValueError("Invalid model inputs")
    rod_k = E_STEEL / ((length - thread_length) / A_SHANK + thread_length / A_THREAD)
    pitch = PLATE / n
    col = -PLATE / 2 + pitch * (np.arange(n) + 0.5)
    x, y = [q.ravel() for q in np.meshgrid(col, col)]
    # Suppress grout where each lower nut bears. Centre sampling converges on this footprint.
    mask = (np.abs(x) - ROW_X) ** 2 + (np.abs(y) - ROW_X) ** 2 >= (nut_d / 2) ** 2
    if grout_footprint == "inscribed_diamond":
        # Location of the four vertices is idealized. The post-test inspection
        # described an intact central rhombus but did not dimension its corners.
        mask &= np.abs(x) + np.abs(y) <= PLATE / 2
    elif grout_footprint == "no_grout":
        mask[:] = False
    elif grout_footprint != "intact":
        raise ValueError("Unknown grout footprint")
    x, y = x[mask], y[mask]
    c = compliance_matrix(x, y, pitch, e_concrete, e_grout)
    k0 = 4 * rod_k
    # For a specified small rotation, vertical equilibrium eliminates rigid translation.
    # q >= 0, relative separation >= 0, and their product vanishes.
    rotation = 0.001
    cm = c + pitch**2 / k0
    target = rotation * x
    active = x > 0
    for _ in range(60):
        q = np.zeros_like(x)
        if active.any():
            q[active] = solve(
                cm[np.ix_(active, active)], target[active], assume_a="pos"
            )
        gap = cm @ q - target
        change = (q > 1e-8) | (gap < -1e-10)
        if np.array_equal(active, change):
            break
        active = change
    else:
        raise RuntimeError("Unilateral active set did not converge")
    if np.any(q < -1e-7) or np.any(gap < -1e-8) or np.any(np.abs(q * gap) > 1e-7):
        raise RuntimeError("Unilateral contact fails complementarity")
    grout_force = q.sum() * pitch**2
    w0 = -grout_force / k0
    row = 2 * rod_k * (w0 + rotation * np.array([-ROW_X, ROW_X]))
    force = grout_force + row.sum()
    if abs(force) > 1e-6:
        raise RuntimeError("Vertical balance failure")
    moment = float(pitch**2 * np.dot(q, x) + ROW_X * (row[1] - row[0]))
    stiffness = moment / rotation / 1e6
    # Derived global drift includes column bending as in Table 5 of the paper.
    tip = LEVER * rotation + moment * LEVER**2 / (3 * E_STEEL * I_COLUMN)
    # Extrapolation of constant elastic load shares to the tensile coupon yield.
    # Each row contains two rods. Embedded-seat flexibility and bending are absent.
    tension_per_rod = -float(min(row)) / 2
    elastic_axial_yield = moment / 1e6 * THREAD_YIELD * A_THREAD / tension_per_rod
    return dict(
        grout_footprint=grout_footprint,
        retained_grout_area_mm2=int(mask.sum()) * pitch**2,
        compressive_rod_row_force_N=max(float(max(row)), 0.0),
        grout_share_of_compression=grout_force
        / (grout_force + max(float(max(row)), 0.0)),
        pure_axial_first_rod_yield_kNm=elastic_axial_yield,
        cells_per_side=n,
        concrete_E_MPa=e_concrete,
        grout_E_MPa=e_grout,
        loaded_thread_mm=thread_length,
        lower_nut_diameter_mm=nut_d,
        rod_stiffness_N_mm=rod_k,
        plate_rotation_rad=rotation,
        K_kNm_rad=stiffness,
        percent_vs_test=100 * (stiffness / K_MEASURED - 1),
        reaction_grout_N=grout_force,
        centroid_grout_mm=float(np.dot(q, x) / q.sum()) if grout_force > 0 else None,
        row_reactions_N=row.tolist(),
        vertical_residual_N=force,
        moment_kNm=moment / 1e6,
        tip_displacement_mm=tip,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = [specimen(n) for n in (16, 24, 32, 48, 64)]
    rows += [
        specimen(n=32, e_concrete=ec, e_grout=eg, thread_length=lt, nut_d=diameter)
        for ec, eg, lt, diameter in (
            (18000.0, 15000.0, 300.0, 36.0),
            (35000.0, 35000.0, 0.0, 28.0),
        )
    ]
    report = {
        "method": "rigid plate, bilateral axial rods with two seated nut faces, linear grout on an elastic half-space",
        "initial_stiffness_experiment_kNm_rad": K_MEASURED,
        "results": rows,
        "grout_footprint_cases": [
            specimen(n, grout_footprint=footprint)
            for n, footprint in (
                (32, "inscribed_diamond"),
                (48, "inscribed_diamond"),
                (64, "inscribed_diamond"),
                (16, "no_grout"),
            )
        ],
    }
    args.output.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
