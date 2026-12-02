"""Independent rod-force comparison with the monotonic Gomez M1 and thick M6 benchmark.

The privately supplied ZIP is read locally. Only model results and summary
differences are needed in the diagnostic receipt.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.linalg import solve

from ..base_benchmark import KIP_N, KSI_MPA, read_archive
from .stiffened_test1 import compliance_matrix


class RigidBase:
    def __init__(self, n, thickness):
        if n < 8 or thickness <= 0:
            raise ValueError("Invalid grid or plate thickness")
        inch = 25.4
        side, grout_depth = 14 * inch, 2 * inch
        self.row_x = side / 2 - 38.0
        pitch = side / n
        self.area = pitch**2
        axis = (np.arange(n) + 0.5) * pitch - side / 2
        x, y = [v.ravel() for v in np.meshgrid(axis, axis)]
        # Lower square washer replaces grout bearing over its actual footprint.
        mask = (
            np.maximum(abs(abs(x) - self.row_x), abs(abs(y) - self.row_x))
            >= 2.75 * inch / 2
        )
        self.H = np.column_stack((np.ones(mask.sum()), x[mask]))
        self.C = compliance_matrix(
            x[mask],
            y[mask],
            pitch,
            3500 * KSI_MPA,
            3000 * KSI_MPA,
            grout_depth=grout_depth,
        )
        self.rows = np.array([[1.0, -self.row_x], [1.0, self.row_x]])
        a = math.pi * (0.75 * inch) ** 2 / 4
        at = math.pi * (0.65 * inch) ** 2 / 4
        # 22-inch embedment. The upper two inches of embedded rod are threaded.
        # Bracket active length by bearing planes under / above plate for the two signs.
        smooth = 20 * inch
        thread_c = 2 * inch + grout_depth
        self.k_compression = 29000 * KSI_MPA / (smooth / a + thread_c / at)
        self.k_tension = 29000 * KSI_MPA / (smooth / a + (thread_c + thickness) / at)

    def forces(self, axial, moment):
        load = np.array([axial, moment])
        tension = np.array([True, False])
        for _ in range(6):
            k = 2 * np.where(tension, self.k_tension, self.k_compression)
            kr = self.rows.T @ (k[:, None] * self.rows)
            scale = np.linalg.solve(kr, self.H.T)
            c = self.C + self.area * self.H @ scale
            target = scale.T @ load
            active = target > 0
            for _ in range(90):
                pressure = np.zeros(len(target))
                if active.any():
                    pressure[active] = solve(
                        c[np.ix_(active, active)], target[active], assume_a="pos"
                    )
                opening = c @ pressure - target
                changed = (pressure > 1e-8) | (opening < -1e-10)
                if np.array_equal(active, changed):
                    break
                active = changed
            else:
                raise ArithmeticError("Unilateral contact did not converge")
            if (
                np.any(pressure < -1e-7)
                or np.any(opening < -1e-8)
                or np.any(abs(opening * pressure) > 1e-6)
            ):
                raise ArithmeticError("Grout complementarity failed")
            translation = np.linalg.solve(kr, load - self.area * self.H.T @ pressure)
            extensions = self.rows @ translation
            changed = extensions < 0.0
            if np.array_equal(changed, tension):
                break
            tension = changed
        else:
            raise ArithmeticError("Nut bearing active set did not converge")
        reactions = k * extensions
        balance = self.rows.T @ reactions + self.area * self.H.T @ pressure - load
        if max(abs(balance)) > 1e-5:
            raise ArithmeticError("External force or moment residual")
        return max(0.0, -min(reactions) / 2), translation[1]


def compare(source):
    archive = read_archive(source)
    if not archive["matches_received_archive"]:
        raise ValueError("Unrecognized benchmark source")
    out = {}
    for test, thickness, axial, rows in [
        (1, 25.4, 0.0, [7, 8, 9, 10]),
        (6, 50.8, 92.45 * KIP_N, [7, 8, 9, 10, 11, 12, 13]),
    ]:
        curve = next(
            c
            for c in archive["curves"]
            if c.test == test and c.response == "tension_per_rod"
        )
        vals = curve.values(
            basis="original_imperial",
            rows=rows,
            branch_reference="M1 initial monotonic branch or M6 initial ascending envelope; preserve source rows",
        )
        x = np.array([point["moment_Nmm"] for point in vals["points"]])
        measured = np.array([point["response"] for point in vals["points"]])
        case = {}
        for n in (16, 24, 32, 48):
            kernel = RigidBase(n, thickness)
            pred = np.array([kernel.forces(axial, m)[0] for m in x])
            err = (pred - measured) / 1000
            case[str(n)] = dict(
                predicted_kN_per_rod=(pred / 1000).tolist(),
                bias_kN_per_rod=float(err.mean()),
                rms_kN_per_rod=float(np.sqrt(np.mean(err**2))),
                max_abs_error_kN_per_rod=float(np.max(abs(err))),
                final_relative_error_percent=100 * float(err[-1] * 1000 / measured[-1]),
            )
        out[str(test)] = dict(
            sheet="Data",
            source_rows=rows,
            axial_kN=axial / 1000,
            first_last_moment_kNm=(x[[0, -1]] / 1e6).tolist(),
            rod_force_evaluation=case,
        )
    return dict(
        qualified_for_design=False, source_sha256=archive["archive_sha256"], cases=out
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    a.output.write_text(
        json.dumps(compare(a.archive), indent=2, allow_nan=False) + "\n"
    )
