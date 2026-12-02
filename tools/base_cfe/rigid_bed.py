"""Independent compression-only rocking benchmark for the CCX contact law (N, mm)."""

import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess

from .contact_actions import read_pairs
from .results import dat_nodal

LENGTH, WIDTH, LOAD = 180.0, 140.0, 40000.0


def reference(moment):
    """Rigid rectangle on a uniform linear bed. Positive moment compresses +x."""
    eccentricity = moment / LOAD
    e = abs(eccentricity)
    if e >= LENGTH / 2:
        raise ValueError("No finite compressive-only equilibrium")
    if e <= LENGTH / 6:
        length = LENGTH
        pressure = LOAD / (WIDTH * LENGTH) * (1 + 6 * e / LENGTH)
    else:
        length = 3 * (LENGTH / 2 - e)
        pressure = 2 * LOAD / (WIDTH * length)
    return length, pressure, eccentricity


def deck(strips, moment, stiffness):
    if strips < 2 or not math.isfinite(stiffness) or stiffness <= 0:
        raise ValueError("Invalid bed or mesh")
    reference(moment)
    lines = ["*HEADING", "Rigid rectangle and unilateral bed", "*NODE,NSET=ALLN"]

    def node(body, level, side, ix):
        return 1 + ((2 * body + level) * 2 + side) * (strips + 1) + ix

    for body in range(2):
        for level in range(2):
            for side in range(2):
                for ix in range(strips + 1):
                    x = LENGTH * (ix / strips - 0.5)
                    lines.append(
                        f"{node(body, level, side, ix)},{x:.12f},{WIDTH * (side - 0.5)},{body + level - 1}"
                    )
    for body, name in enumerate(("BASE", "PLATE")):
        lines.append("*ELEMENT,TYPE=C3D8,ELSET=" + name)
        for ix in range(strips):
            conn = [
                node(body, z, y, ix + x)
                for z in range(2)
                for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))
            ]
            lines.append(",".join(map(str, [1 + body * strips + ix] + conn)))
    lines += ["*MATERIAL,NAME=STEEL", "*ELASTIC", "200000.,0.3"]
    for name in ("BASE", "PLATE"):
        lines += ["*SOLID SECTION,ELSET=" + name + ",MATERIAL=STEEL"]
    left, right = node(1, 0, 0, 0), node(1, 0, 0, strips)
    lines += [
        "*NSET,NSET=ENDS",
        f"{left},{right}",
        "*NSET,NSET=FIXED,GENERATE",
        f"1,{node(0, 1, 1, strips)},1",
        "*BOUNDARY",
        "FIXED,1,3",
    ]
    for level in range(2):
        for side in range(2):
            for ix in range(strips + 1):
                n = node(1, level, side, ix)
                lines.append(f"{n},2,2")
                if level == 0:
                    lines.append(f"{n},1,1")

    def equation(terms):
        terms = [(i, d, v) for i, d, v in terms if v]
        lines.extend(
            [
                "*EQUATION",
                str(len(terms)),
                ",".join(f"{i},{d},{v:.15g}" for i, d, v in terms),
            ]
        )

    # Exact small rigid rotation about y. Two vertical edge DOFs define the motion.
    for level in range(2):
        for side in range(2):
            for ix in range(strips + 1):
                n = node(1, level, side, ix)
                if n not in (left, right):
                    equation(
                        [
                            (n, 3, 1.0),
                            (left, 3, -(1 - ix / strips)),
                            (right, 3, -ix / strips),
                        ]
                    )
                if level:
                    equation(
                        [(n, 1, 1.0), (right, 3, 1 / LENGTH), (left, 3, -1 / LENGTH)]
                    )
    lines += [
        "*SURFACE,NAME=SLAVE",
        "PLATE,S1",
        "*SURFACE,NAME=MASTER",
        "BASE,S2",
        "*CONTACT PAIR,INTERACTION=BED,TYPE=SURFACE TO SURFACE",
        "SLAVE,MASTER",
        "*SURFACE INTERACTION,NAME=BED",
        "*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR",
        str(stiffness),
        "*STEP,NLGEOM=NO,INC=100",
        "*STATIC",
        ".25,1.,1e-8,.25",
        "*CLOAD",
        f"{left},3,{-LOAD / 2 + moment / LENGTH:.12g}",
        f"{right},3,{-LOAD / 2 - moment / LENGTH:.12g}",
        "*NODE PRINT,NSET=ENDS,FREQUENCY=999",
        "U",
        "*CONTACT PRINT,SLAVE=SLAVE,MASTER=MASTER,FREQUENCY=999",
        "CF,CSTR",
        "*CONTACT FILE,FREQUENCY=999",
        "CDIS,CSTR",
        "*END STEP",
    ]
    return "\n".join(lines) + "\n", (left, right)


def run(directory, executable, strips, moment, stiffness):
    directory.mkdir(parents=True, exist_ok=False)
    source, (left, right) = deck(strips, moment, stiffness)
    (directory / "bed.inp").write_text(source)
    with (directory / "solver.log").open("w") as log:
        subprocess.run(
            [str(executable), "-i", "bed"],
            cwd=directory,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
            timeout=120,
        )
    if "Job finished" not in (directory / "solver.log").read_text():
        raise ValueError("Incomplete contact solve")
    path = directory / "bed.dat"
    disp = dat_nodal(path, "displacements (vx,vy,vz)")
    cf = read_pairs(path, [("SLAVE", "MASTER")])[("SLAVE", "MASTER")]
    pressures = [-stiffness * disp[n][2] for n in (left, right)]
    p = max(pressures)
    active = LENGTH if min(pressures) >= 0 else LENGTH * p / (p - min(pressures))
    exact = reference(moment)
    cx = -cf[4] / cf[2]
    dat = path.read_text().splitlines()
    stress_start = next(
        i for i, line in enumerate(dat) if line.strip().startswith("contact stress (")
    )
    samples = []
    for line in dat[stress_start + 1 :]:
        terms = line.split()
        if len(terms) == 5 and terms[0].isdigit():
            samples.append(float(terms[2]))
        elif samples:
            break
    if not samples or not all(math.isfinite(v) and v >= -1e-9 for v in samples):
        raise ValueError("Missing or invalid compressive contact integration points")
    area_index = next(i for i, line in enumerate(dat) if "area,  normal force" in line)
    area = float(
        next(line for line in dat[area_index + 1 :] if line.strip()).split()[0]
    )
    error = max(
        abs(active - exact[0]) / exact[0],
        abs(p - exact[1]) / exact[1],
        abs(cx - exact[2]) / (LENGTH / 2),
        abs(cf[2] - LOAD) / LOAD,
    )
    return dict(
        strips=strips,
        moment_Nmm=moment,
        stiffness_N_mm3=stiffness,
        cf_N_Nmm=cf.tolist(),
        centroid_x_mm=cx,
        contact_length_mm=active,
        edge_pressures_from_gap_MPa=[max(0.0, v) for v in pressures],
        peak_integration_pressure_MPa=max(samples),
        active_area_solver_mm2=area,
        active_width_solver_mm=area / WIDTH,
        signed_approach_edges_mm=[p / stiffness for p in pressures],
        exact_c_q_x=list(exact),
        max_scaled_error=error,
        input_sha256=sha256(source.encode()).hexdigest(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--executable", type=Path, required=True)
    args = parser.parse_args()
    exe = args.executable.resolve()
    cases = [(n, 3e6, 1000.0) for n in (9, 17, 33, 65)]
    cases.extend(
        [(33, -3e6, 1000.0), (33, 0.0, 1000.0), (33, 0.6e6, 1000.0), (33, 3e6, 1e6)]
    )
    results = [
        run(args.directory / f"case{i}", exe, *case) for i, case in enumerate(cases)
    ]
    for row in results:
        if (
            row["max_scaled_error"] > 0.001
            or abs(row["active_width_solver_mm"] - row["exact_c_q_x"][0])
            / row["exact_c_q_x"][0]
            > 0.02
        ):
            raise ArithmeticError(
                "Rigid-bed numerical regression exceeded its expected error"
            )
    report = {
        "executable_sha256": sha256(exe.read_bytes()).hexdigest(),
        "runs": results,
    }
    (args.directory / "results.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
