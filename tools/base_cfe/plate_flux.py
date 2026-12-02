"""Equilibrate horizontal nodal tractions on the faces of each C3D10 plate star.

The two traces of an internal face share an unknown of opposite sign. This
identity is imposed, so it is not an independent convergence test.
"""

from collections import defaultdict

import numpy as np

from .section_patch import FACE6


def equilibrated_section(
    xyz,
    plate,
    rows,
    lookup,
    targets,
    active,
    weights,
    nodal,
    top,
    residual,
    measure,
    count,
    work,
    axis,
    width,
    symmetric,
):
    star = defaultdict(list)
    active_set = set(active)
    for j, e in enumerate(rows):
        for k, node in enumerate(plate[e]):
            if node in active_set:
                star[node].append((e, nodal[j, k, :2]))
    # Each internal-face variable has outward sign on its first owner.
    faces = defaultdict(list)
    zero = np.zeros(2)
    for key, owners in lookup.items():
        if not active_set.intersection(key):
            continue
        _, e, f = owners[0]
        ids = plate[e, FACE6[f]]
        prior, mass, _ = work(e, f)
        if len(owners) == 2:
            _, e2, f2 = owners[1]
            ids2 = plate[e2, FACE6[f2]]
            other, _, _ = work(e2, f2)
            order = np.argsort(ids2)[np.searchsorted(np.sort(ids2), ids)]
            force = (prior[:, :2] - other[order, :2]) / 2
            for k, node in enumerate(ids):
                if node in active_set:
                    sign = (
                        (1 if (e, f) == targets.get(key) else -1)
                        if key in targets
                        else 0
                    )
                    faces[node].append((e, e2, force[k], mass[k], sign, None))
        else:
            sym = symmetric and np.all(abs(xyz[ids, 1]) < 1e-7)
            prescribed = {}
            if key in top:
                ns, loads, meas = top[key]
                for j, node in enumerate(ns):
                    r = residual[node, :2]
                    prescribed[node] = [
                        loads[j, :2] + r * meas[j] / measure[node],
                        loads[j, :2] + r / count[node],
                    ]
            for k, node in enumerate(ids):
                if node in active_set:
                    values = prescribed.get(node, (zero, zero))
                    faces[node].append(
                        (e, None, prior[k, :2], mass[k], 0, (values, sym))
                    )
    outputs = {}
    closure = {}
    for scheme in ("area", "uniform"):
        total = np.zeros(2)
        worst = 0.0
        scale = 0.0
        worst_node = 0.0
        for node, contributions in star.items():
            if weights[node] == 0:
                continue
            eq = {e: i for i, (e, _) in enumerate(contributions)}
            loads = np.array([v for _, v in contributions])
            inner = []
            prior = []
            sizes = []
            signs = []
            supports = []
            for e, neighbor, initial, mass, sign, boundary in faces[node]:
                if boundary is None:
                    a = np.zeros(len(eq))
                    a[eq[e]] = 1
                    a[eq[neighbor]] = -1
                    inner.append(a)
                    prior.append(initial)
                    sizes.append(mass)
                    signs.append(sign)
                else:
                    (p, q), sym = boundary
                    loads[eq[e]] -= p if scheme == "area" else q
                    if sym:
                        supports.append((eq[e], initial[1], mass))
            if not inner:
                raise ValueError("Missing internal face in a section node star")
            A = np.array(inner).T
            prior = np.array(prior)
            mass = np.array(sizes) if scheme == "area" else np.ones(len(sizes))
            mass /= mass.max()
            for component in range(2):
                design = A
                guess = prior[:, component]
                ww = mass
                if component == 1 and supports:
                    support = np.zeros((len(eq), len(supports)))
                    for j, (i, _, _) in enumerate(supports):
                        support[i, j] = 1.0
                    design = np.column_stack((A, support))
                    guess = np.r_[guess, [v for _, v, _ in supports]]
                    w = np.r_[sizes, [v for _, _, v in supports]]
                    ww = w / w.max() if scheme == "area" else np.ones_like(w)
                rhs = loads[:, component] - design @ guess
                # For an interior node, only relative multipliers are determined.
                # Keep and report any incompatibility of the actual element forces.
                H = (design * ww) @ design.T
                if not (component == 1 and supports):
                    centered = rhs - rhs.mean()
                    multipliers = np.r_[
                        np.linalg.solve(H[:-1, :-1], centered[:-1]), 0.0
                    ]
                else:
                    multipliers = np.linalg.solve(H, rhs)
                flux = guess + ww * (design.T @ multipliers)
                error = design @ flux - loads[:, component]
                worst = max(worst, float(abs(error).max()))
                scale = max(scale, float(abs(loads[:, component]).max()))
                worst_node = max(worst_node, abs(float(error.sum())))
                total[component] += weights[node] * np.dot(signs, flux[: len(inner)])
        outputs[scheme] = (total[[axis, 1 - axis]] / width).tolist()
        closure[scheme] = dict(
            max_element_node_residual_N=worst,
            max_node_residual_N=worst_node,
            largest_internal_component_N=scale,
        )
    return dict(Mnn_Mnt=outputs, closure=closure)
