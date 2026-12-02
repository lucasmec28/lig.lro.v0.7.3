"""Harmonic cubic exact 3D elasticity solution for a sign-changing strip torque."""

import argparse
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import subprocess

import numpy as np

from .forces import EDGES, read_stresses
from .plate_nodal import section
from .results import dat_nodal


E, NU, T = 200000.0, 0.30, 25.0
WINDOW = ("exterior", 0, 40.0, 30.0, 70.0)


def exact_displacement(points):
    x, y, z = (points - [40, 50, T / 2]).T
    # Harmonic deflection W: Wxx+Wyy=0. U=(-z Wx,-z Wy,W).
    rigidity = (E / (1 + NU)) * T**3 / 12
    a, b, h = -6.5 / rigidity, -3.0 / rigidity, 1477.0 / rigidity
    w = a * (x * y * y / 2 - x**3 / 6) + b * x * y + h * (x * x - y * y) / 2
    wx = a * (y * y - x * x) / 2 + b * y + h * x
    wy = a * x * y + b * x - h * y
    return np.column_stack((-z * wx, -z * wy, w))


def mesh(n, mirror):
    counts = np.array([4, 12, 5]) * n
    shape = 2 * counts + 1
    lattice = np.indices(shape).transpose((1, 2, 3, 0))
    idx = lambda v: np.ravel_multi_index(v.T, shape)
    lower = np.indices(counts).reshape(3, -1).T * 2
    patterns = []
    for perm in permutations(range(3)):
        basis = np.eye(3, dtype=int)[list(perm)]
        pts = np.vstack(([0, 0, 0], 2 * np.cumsum(basis, axis=0)))
        if mirror:
            pts[:, 1] = 2 - pts[:, 1]
        if np.linalg.det(pts[1:] - pts[:1]) < 0:
            pts[[1, 2]] = pts[[2, 1]]
        pts = np.vstack((pts, [(pts[a] + pts[b]) // 2 for a, b in EDGES]))
        patterns.append(np.stack([idx(lower + pt) for pt in pts], axis=1))
    cells = np.concatenate(patterns)
    used, new = np.unique(cells, return_inverse=True)
    xyz = lattice.reshape(-1, 3)[used] * (2.5 / n) + [30.0, 20.0, 0.0]
    return xyz, new.reshape(cells.shape)


def solve(folder, exe, n, mirror, solver):
    folder.mkdir(parents=True, exist_ok=False)
    xyz, conn = mesh(n, mirror)
    exact_u = exact_displacement(xyz)
    fixed = np.flatnonzero(
        (xyz[:, 0] == 30) | (xyz[:, 0] == 50) | (xyz[:, 1] == 20) | (xyz[:, 1] == 80)
    )
    lines = ["*HEADING", "Harmonic elastic plate field", "*NODE,NSET=ALLN"]
    lines.extend(
        f"{i + 1},{x:.14g},{y:.14g},{z:.14g}" for i, (x, y, z) in enumerate(xyz)
    )
    lines.append("*ELEMENT,TYPE=C3D10,ELSET=ALL_ELEMENTS")
    lines.extend(",".join(str(v + 1) for v in [i, *ids]) for i, ids in enumerate(conn))
    lines += [
        "*MATERIAL,NAME=STEEL",
        "*ELASTIC",
        f"{E},{NU}",
        "*SOLID SECTION,ELSET=ALL_ELEMENTS,MATERIAL=STEEL",
        "*STEP,NLGEOM=NO",
        "*STATIC,SOLVER=" + solver,
        "*BOUNDARY",
    ]
    for i in fixed:
        lines.extend(
            f"{i + 1},{j + 1},{j + 1},{v:.14g}" for j, v in enumerate(exact_u[i])
        )
    lines += [
        "*NODE PRINT,NSET=ALLN",
        "U",
        "*EL PRINT,ELSET=ALL_ELEMENTS",
        "S",
        "*END STEP",
    ]
    source = "\n".join(lines) + "\n"
    (folder / "plate.inp").write_text(source)
    with (folder / "solver.log").open("w") as log:
        subprocess.run(
            [str(exe), "-i", "plate"],
            cwd=folder,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=1800,
            check=True,
        )
    if "Job finished" not in (folder / "solver.log").read_text():
        raise RuntimeError("Incomplete manufactured solution")
    d = dat_nodal(folder / "plate.dat", "displacements (vx,vy,vz)")
    u = np.array([d[i + 1] for i in range(len(xyz))])
    data = read_stresses(folder / "plate.dat")
    stress = np.stack([data[i + 1] for i in range(len(conn))])
    s = section(
        xyz,
        u,
        {"PLATE": conn},
        (E, NU),
        WINDOW,
        T,
        prescribed=fixed,
        gauss=stress,
        symmetric=False,
    )
    weak = {k: v["weak_balanced_Mnn_Mnt"] for k, v in s["sides"].items()}
    direct = {k: v["direct_Mnn_Mnt"] for k, v in s["sides"].items()}
    return dict(
        executable_sha256=sha256(exe.read_bytes()).hexdigest(),
        divisions=n,
        mesh_size_mm=5 / n,
        linear_solver=solver,
        mirror_y=mirror,
        nodes=len(xyz),
        elements=len(conn),
        max_disp_error_mm=float(np.max(np.abs(exact_u - u))),
        area_mm2=s["area_mm2"],
        exact_Mnn_Mnt=[-1477.0, 3.0],
        weak=weak,
        direct=direct,
        recovered=s["equilibrated"]["Mnn_Mnt"],
        sha256=sha256(source.encode()).hexdigest(),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--executable", required=True, type=Path)
    p.add_argument("--divisions", required=True, type=int, choices=range(1, 9))
    p.add_argument("--mirror-y", action="store_true")
    p.add_argument(
        "--solver",
        choices=("SPOOLES", "ITERATIVE CHOLESKY", "PARDISO"),
        default="SPOOLES",
    )
    a = p.parse_args()
    data = solve(a.folder, a.executable.resolve(), a.divisions, a.mirror_y, a.solver)
    (a.folder / "results.json").write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n"
    )
