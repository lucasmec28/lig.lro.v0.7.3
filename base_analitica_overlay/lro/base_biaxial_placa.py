"""Flexão fora do plano da base W por elementos de placa MITC4.

Unidades N, mm, MPa. Deslocamento w positivo no sentido da compressão.
A seção do W impõe w = d0 + 2 y dx/L - 2 x dy/B na sua projeção.
Graute unilateral, hastes axiais sem pré-tensão, arruelas centradas.
O cálculo é uma comparação elástica de componentes, sem certificação de ELU.
"""

import itertools
import warnings
from math import ceil, isfinite, sqrt

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, diags, vstack
from scipy.sparse.linalg import MatrixRankWarning, spsolve

E, NU = 200000.0, 0.30
# Ordem anti-horária do quadrilátero no plano (x,y).
_X = np.array([-1.0, 1.0, 1.0, -1.0])
_Y = np.array([-1.0, -1.0, 1.0, 1.0])
_GAUSS = tuple(zip(_X / sqrt(3.0), _Y / sqrt(3.0)))


def _shape(r, s):
    return (
        (1 + r * _X) * (1 + s * _Y) / 4,
        _X * (1 + s * _Y) / 4,
        _Y * (1 + r * _X) / 4,
    )


def _b_matrices(corners, r, s):
    """MITC4. As duas distorções covariantes são amarradas nos meios dos lados."""
    n, nr, ns = _shape(r, s)
    # J = [[dx/dr, dy/dr],[dx/ds,dy/ds]].
    xr, yr = (nr @ corners).T
    xs, ys = (ns @ corners).T
    det = xr * ys - xs * yr
    if np.any(det <= 0):
        raise ValueError(
            "Elemento com área nula ou invertida na vizinhança de um furo."
        )
    u, v, w, z = (a[:, None] / det[:, None] for a in (ys, -yr, -xs, xr))
    nx = u * nr + v * ns
    ny = w * nr + z * ns
    bending = np.zeros((len(corners), 3, 12))
    bending[:, 0, 1::3] = bending[:, 2, 2::3] = nx
    bending[:, 1, 2::3] = bending[:, 2, 1::3] = ny
    cr = np.zeros((len(corners), 12))
    cs = np.zeros_like(cr)
    for side in (-1.0, 1.0):
        i, ir, _ = _shape(0.0, side)
        ax, ay = (ir @ corners).T
        cr[:, 0::3] += (1 + side * s) / 2 * ir
        cr[:, 1::3] -= (1 + side * s) / 2 * ax[:, None] * i
        cr[:, 2::3] -= (1 + side * s) / 2 * ay[:, None] * i
        i, _, is_ = _shape(side, 0.0)
        ax, ay = (is_ @ corners).T
        cs[:, 0::3] += (1 + side * r) / 2 * is_
        cs[:, 1::3] -= (1 + side * r) / 2 * ax[:, None] * i
        cs[:, 2::3] -= (1 + side * r) / 2 * ay[:, None] * i
    shear = np.stack([u * cr + v * cs, w * cr + z * cs], axis=1)
    return n, det, bending, shear


def _elements(corners, t):
    """Rigidez e momentos por elemento. Integração de Gauss 2 × 2."""
    # O jacobiano bilinear é afim nas coordenadas naturais. Verificar
    # os quatro vértices também previne inversões fora dos pontos de Gauss.
    edges = np.roll(corners, -1, axis=1) - corners
    x, y = edges.transpose(2, 0, 1)
    if np.any(x * np.roll(y, -1, axis=1) - y * np.roll(x, -1, axis=1) <= 0):
        raise ValueError("Malha degenerada na transição entre furo e arruela.")
    d = (
        E
        * t**3
        / (12 * (1 - NU**2))
        * np.array([[1.0, NU, 0.0], [NU, 1.0, 0.0], [0.0, 0.0, (1 - NU) / 2]])
    )
    transverse = (5 / 6) * E / (2 * (1 + NU)) * t
    ke = np.zeros((len(corners), 12, 12))
    area = np.zeros((len(corners), 4))
    points = []
    for r, s in _GAUSS:
        n, j, bb, bs = _b_matrices(corners, r, s)
        moment = d @ bb
        ke += j[:, None, None] * (
            bb.transpose(0, 2, 1) @ moment + transverse * bs.transpose(0, 2, 1) @ bs
        )
        area += j[:, None] * n
        points.append((n @ corners, moment))
    return ke, area, points


def _axis(span, profile, anchor, radius, half, step, sub):
    """O retorno das mesas, a alma, a arruela e o furo coincidem com linhas da malha."""
    edges = sorted(
        {
            0.0,
            span / 2,
            *profile,
            anchor - half,
            anchor - radius,
            anchor,
            anchor + radius,
            anchor + half,
        }
    )
    # Cortes adicionais para discretizar o círculo do furo.
    for j in range(1, sub):
        for sign in (-1, 1):
            x = anchor + sign * j * radius / sub
            if min(abs(x - y) for y in edges) > 0.35 * radius / sub:
                edges.append(x)
    edges = sorted(edges)
    out = [0.0]
    for a, b in itertools.pairwise(edges):
        if b - a < 1.0e-8:
            continue
        spacing = (
            min(step, radius / sub)
            if a >= anchor - radius and b <= anchor + radius
            else step
        )
        count = max(1, ceil((b - a) / spacing - 1.0e-9))
        if count > 120:
            raise ValueError("Geometria fora dos limites de discretização da placa.")
        out.extend(np.linspace(a, b, count + 1)[1:])
    return np.r_[-np.asarray(out[:0:-1]), out]


def _mesh(base, web_t, hole, washer, sub):
    """Furos poligonais inscritos. As células na área da arruela vão até o furo."""
    L, B, d, bf, tf = (
        base.length,
        base.width,
        base.depth,
        base.flange_width,
        base.flange_t,
    )
    a, b = B / 2 - base.edge_x, L / 2 - base.edge_y
    radius, half = hole / 2, washer / 2
    if not (
        0 < web_t < bf and 0 < radius < half <= min(a, b, base.edge_x, base.edge_y)
    ):
        raise ValueError(
            "Confira as dimensões da alma, os furos e o contorno das arruelas na placa."
        )
    if a - half < bf / 2 and b - half < d / 2:
        raise ValueError("A arruela invade a projeção da mesa do pilar.")
    step = min(max(L, B) / 16, min(L, B) / 10) * 2 / sub
    xs = _axis(B, (web_t / 2, bf / 2), a, radius, half, step, sub)
    ys = _axis(L, (d / 2 - tf, d / 2), b, radius, half, step, sub)
    nx, ny = len(xs) - 1, len(ys) - 1
    if nx * ny > 7200:
        raise ValueError("Malha muito extensa para esta comparação de placa.")
    coords = np.stack(np.meshgrid(xs, ys), axis=-1).reshape(-1, 2)
    ids = np.arange(len(coords)).reshape(ny + 1, nx + 1)
    cells = np.column_stack(
        [v.ravel() for v in (ids[:-1, :-1], ids[:-1, 1:], ids[1:, 1:], ids[1:, :-1])]
    )
    centres = coords[cells].mean(axis=1)
    dist = np.max(abs(abs(centres) - np.array([a, b])), axis=1)
    retained = dist >= radius
    cells, centres, dist = cells[retained], centres[retained], dist[retained]
    nodes, inv = np.unique(cells.ravel(), return_inverse=True)
    cells = inv.reshape(-1, 4)
    coords = coords[nodes]
    # Transição contínua entre o perímetro circular e a borda quadrada da arruela.
    offsets = coords - np.where(coords < 0, -1.0, 1.0) * [a, b]
    rho = np.max(abs(offsets), axis=1)
    ring = (rho >= radius - 1.0e-8) & (rho < half)
    if np.any(ring):
        factor = (
            (half - rho[ring])
            / (half - radius)
            * (1 - rho[ring] / np.linalg.norm(offsets[ring], axis=1))
        )
        coords[ring] -= factor[:, None] * offsets[ring]
    x, y = abs(coords).T
    fixed = (
        (x <= bf / 2 + 1.0e-8) & (y <= d / 2 + 1.0e-8) & (y >= d / 2 - tf - 1.0e-8)
    ) | ((x <= web_t / 2 + 1.0e-8) & (y <= d / 2 + 1.0e-8))
    # Ordem e sinais rigorosamente iguais aos de Base.anchors.
    anchors = base.anchors[:, ::-1] * [-B / 2, L / 2]
    regions = []
    for xy in anchors:
        region = (dist < half) & np.all(centres * xy > 0, axis=1)
        regions.append(region)
    return coords, cells, fixed, anchors, regions, (nx, ny)


def _distribution(coords, cells, areas, anchors, regions, washer):
    """Média cinemática na arruela com força resultante no eixo da haste.

    A pequena correção afim compensa a assimetria da discretização do furo.
    Não há transmissão de momento por uma haste ideal axial.
    """
    out = []
    for xy, region in zip(anchors, regions):
        weight = np.bincount(
            cells[region].ravel(), weights=areas[region].ravel(), minlength=len(coords)
        )
        basis = np.column_stack([np.ones(len(coords)), (coords - xy) / washer])
        gram = basis.T @ (weight[:, None] * basis)
        p = weight * (basis @ np.linalg.solve(gram, [1.0, 0.0, 0.0]))
        if (
            np.min(p) < -1.0e-10
            or np.linalg.norm(basis.T @ p - [1.0, 0.0, 0.0]) > 1.0e-8
        ):
            raise ValueError("Falha na integração da área de apoio da arruela.")
        out.append(p)
    return csr_matrix(np.array(out))


def _coupling(coords, fixed, B, L):
    """Graus livres, seguidos pela translação e pelos dois giros escalonados do W."""
    free = np.flatnonzero(~fixed)
    k = np.flatnonzero(fixed)
    nfree = 3 * len(free)
    i_free = (3 * free[:, None] + np.arange(3)).ravel()
    row = np.r_[i_free, 3 * k, 3 * k, 3 * k, 3 * k + 1, 3 * k + 2]
    col = np.r_[np.arange(nfree), nfree + np.repeat([0, 1, 2, 2, 1], len(k))]
    data = np.r_[
        np.ones(nfree),
        np.ones(len(k)),
        2 * coords[k, 1] / L,
        -2 * coords[k, 0] / B,
        np.full(len(k), -2 / B),
        np.full(len(k), 2 / L),
    ]
    return coo_matrix((data, (row, col)), shape=(3 * len(coords), nfree + 3)).tocsr()


def _solve(stiffness, springs, load, setup):
    """Potencial convexo. O sinal da linha de cada mola identifica seu sentido ativo."""
    scale = max(1.0, np.linalg.norm(load))
    u = setup.copy()
    for it in range(45):
        gap = springs @ u
        # No início, todas as molas garantem uma matriz tangente não singular.
        active = springs[gap >= 0]
        tangent = stiffness + active.T @ active
        with warnings.catch_warnings():
            warnings.simplefilter("error", MatrixRankWarning)
            nxt = spsolve(tangent.tocsc(), load, permc_spec="MMD_ATA")
        if not np.all(np.isfinite(nxt)):
            raise ValueError("Rigidez singular no contato unilateral da placa.")
        new_gap = springs @ nxt
        residual = stiffness @ nxt + springs.T @ np.maximum(0.0, new_gap) - load
        if np.linalg.norm(residual) <= 2.0e-7 * scale:
            return nxt, it + 1
        # Derivada direcional do potencial. Se o passo completo ultrapassa
        # o mínimo, faz-se busca exata no segmento por bisseção.
        du = nxt - u
        dg = new_gap - gap
        left = du @ (stiffness @ u - load)
        slope = du @ (stiffness @ du)
        if left + slope + dg @ np.maximum(0.0, new_gap) > 0:
            lo, hi = 0.0, 1.0
            for _ in range(22):
                t = (lo + hi) / 2
                if left + t * slope + dg @ np.maximum(0.0, gap + t * dg) > 0:
                    hi = t
                else:
                    lo = t
            u += (lo + hi) / 2 * du
        else:
            u = nxt
    raise ValueError(
        "Sem convergência do contato unilateral da placa. Rever as rigidezes."
    )


def _analysis(base, axial, mx, my, web_t, hole, washer, sub):
    B, L, t = base.width, base.length, base.plate_t
    coords, cells, fixed, anchors, regions, mesh = _mesh(base, web_t, hole, washer, sub)
    corners = coords[cells]
    ke, areas, points = _elements(corners, t)
    dofs = (3 * cells[:, :, None] + np.arange(3)).reshape(-1, 12)
    trans = _coupling(coords, fixed, B, L)
    size = 3 * len(coords)
    i = np.repeat(dofs, 12, axis=1).ravel()
    j = np.tile(dofs, (1, 12)).ravel()
    full = coo_matrix((ke.ravel(), (i, j)), shape=(size, size)).tocsr()
    K = trans.T @ full @ trans
    weights = np.bincount(cells.ravel(), weights=areas.ravel(), minlength=len(coords))
    if min(weights) <= 0:
        raise ValueError("Área tributária negativa na malha da placa.")
    rod = _distribution(coords, cells, areas, anchors, regions, washer)
    basis = np.column_stack(
        [np.ones(len(coords)), 2 * coords[:, 1] / L, -2 * coords[:, 0] / B]
    )
    target = np.array([axial, 2 * mx / L, 2 * my / B])
    s = vstack([diags(np.sqrt(weights * base.kc)), -sqrt(base.ka) * rod], format="csr")
    # A referência usa os mesmos furos, apoio e quadratura que a placa flexível.
    rigid, _ = _solve(csr_matrix((3, 3)), csr_matrix(s @ basis), target, np.zeros(3))
    rigid_t = np.maximum(0.0, -rod @ (basis @ rigid)) * base.ka
    load = np.zeros(K.shape[0])
    load[-3:] = target
    u, it = _solve(K, s @ trans[::3], load, np.zeros(len(load)))
    state = trans @ u
    disp = state[::3]
    tension = np.maximum(0.0, -rod @ disp) * base.ka
    pressure = np.maximum(0.0, disp) * base.kc
    contact = weights * pressure
    imbalance = basis.T @ (contact - rod.T @ tension) - target
    if np.linalg.norm(imbalance) > 2.0e-6 * max(1.0, np.linalg.norm(target)):
        raise ValueError("Equilíbrio global da placa flexível não atendido.")
    critical = None
    vm = -1.0
    el = state[dofs]
    for xy, mb in points:
        moments = (mb @ el[..., None])[..., 0]
        xx, yy, xy2 = moments.T
        sigma = 6 / t**2 * np.sqrt(xx**2 + yy**2 - xx * yy + 3 * xy2**2)
        index = int(np.argmax(sigma))
        if sigma[index] > vm:
            vm = float(sigma[index])
            critical = (*map(float, xy[index]), *map(float, moments[index]))
    # Forças nodais com as mesmas funções usadas na montagem das molas.
    # A resultante é calculada no apoio real, sem ajustar um bloco equivalente.
    net = contact - rod.T @ tension
    sections = []
    # Planos tangentes ao perímetro do perfil. Fora desses cortes não existem
    # vínculos no W. A força da arruela pode atravessar o plano de corte.
    for axis, distance, line, width in (
        (0, coords[:, 1], base.depth / 2, B),
        (1, -coords[:, 0], base.flange_width / 2, L),
    ):
        for side in (-1, 1):
            m = float(np.maximum(0, side * distance - line) @ net)
            # Comparação elástica da seção líquida descontando cordas dos furos.
            span = L if axis == 0 else B
            overlap = [
                hole**2 / 4 - (side * a * span / 2 - line) ** 2
                for a in base.anchors[:, axis]
            ]
            w_net = width - sum(2 * sqrt(v) for v in overlap if v > 0)
            if w_net <= 0:
                raise ValueError("Seção líquida da placa inválida.")
            sections.append((axis, side, m, base.fy / 1.10 * t**2 * w_net / 6))
    return {
        "field": dict(
            coords=coords,
            cells=cells,
            pressure=pressure,
            disp=disp,
            anchors=anchors,
            weights=weights,
        ),
        "sections": sections,
        "contact_resultant": (
            float(sum(contact)),
            float(coords[:, 1] @ contact),
            float(-coords[:, 0] @ contact),
        ),
        "tensions": list(map(float, tension)),
        "rigid_tensions": list(map(float, rigid_t)),
        "extra_tensions": list(map(float, np.maximum(0.0, tension - rigid_t))),
        "qmax": float(max(pressure)),
        "contact": float(sum(contact)),
        "area": float(sum(weights[pressure > 0])),
        "sigma_vm": vm,
        "stress_rd": base.fy / 1.10,
        "critical": critical,
        "residual": tuple(map(float, imbalance * [1.0, L / 2, B / 2])),
        "mesh": mesh,
        "iterations": it,
        "cells": len(cells),
        "plate_area": float(sum(weights)),
        "deflection": float(np.max(abs(disp - basis @ u[-3:]))),
        "slope": float(np.max(abs(state.reshape(-1, 3)[:, 1:]))),
    }


def _compare(base, old, new, *, primary=False):
    ts = np.array([old["tensions"], new["tensions"]])
    cs = np.array([old["contact"], new["contact"]])
    tr = np.max(abs(ts[1] - ts[0])) / max(1.0, np.max(ts))
    cr = abs(cs[1] - cs[0]) / max(1.0, np.max(cs))
    if primary:
        # Evita dividir pelo ruído de uma reação quase nula. Escala mínima de
        # 1% da maior resultante, com controle separado da soma das trações.
        floor = max(1.0, 0.01 * max(np.max(cs), np.max(ts.sum(axis=1))))
        tr = np.max(abs(ts[1] - ts[0])) / max(floor, np.max(ts))
        cr = abs(cs[1] - cs[0]) / max(floor, np.max(cs))
        totals = ts.sum(axis=1)
        tr = max(tr, abs(totals[1] - totals[0]) / max(floor, max(totals)))
    new["mesh_delta"] = max(float(tr), float(cr))
    for key, field in [("stress_delta", "sigma_vm"), ("pressure_delta", "qmax")]:
        new[key] = abs(new[field] - old[field]) / max(1.0e-8, new[field], old[field])
    new["previous_mesh"] = old["mesh"]
    new["converged"] = new["mesh_delta"] <= 0.03
    new["local_converged"] = (
        new["converged"]
        and new["pressure_delta"] <= 0.05
        and new["stress_delta"] <= 0.10
    )
    notes = []
    if not new["converged"]:
        notes.append(
            "Placa flexível · variação de forças acima de 3% entre malhas. Rever as ações nas hastes e no apoio."
        )
    if new["pressure_delta"] > 0.05:
        notes.append(
            "Placa flexível · variação da pressão de pico acima de 5% entre malhas. Refinar o contato."
        )
    if new["stress_delta"] > 0.10:
        notes.append(
            "Placa flexível · variação da tensão de pico acima de 10% entre malhas. As quinas do contorno rígido do pilar podem gerar singularidades."
        )
    if new["sigma_vm"] > new["stress_rd"]:
        notes.append(
            "Placa flexível · referência elástica à flexão excedida. Investigar o pico local e a redistribuição após o escoamento."
        )
    if new["deflection"] > base.plate_t * 0.20 or new["slope"] > 0.10:
        notes.append(
            "Placa flexível · deslocamento relativo acima de t/5 ou giro acima de 0,10 rad. Rever com análise geometricamente não linear."
        )
    if new["qmax"] > 0.65 * base.nominal_bearing:
        notes.append(
            "Placa flexível · pico de pressão acima da referência de apoio. Conferir distribuição, rigidez e plastificação do contato."
        )
    new["notes"] = notes
    return new


def flexible_plate(base, axial, mx, my, *, web_t, hole, washer, primary=False):
    """Solução elástica da placa perfurada, com controle de malha."""
    base.validate()
    if not all(isfinite(x) for x in (axial, mx, my, web_t, hole, washer)):
        raise ValueError("Dados não finitos na análise de placa.")
    if not any((axial, mx, my)):
        raise ValueError("Informe N, Mx ou My para avaliar a flexão da placa.")
    try:
        with np.errstate(over="raise", divide="raise", invalid="raise"):
            old = _analysis(base, axial, mx, my, web_t, hole, washer, 2)
            new = _analysis(base, axial, mx, my, web_t, hole, washer, 4)
            result = _compare(base, old, new, primary=primary)
            if primary and not result["converged"]:
                finer = _analysis(base, axial, mx, my, web_t, hole, washer, 6)
                result = _compare(base, new, finer, primary=True)
            return result
    except (
        ArithmeticError,
        MatrixRankWarning,
        np.linalg.LinAlgError,
        RuntimeError,
    ) as err:
        raise ValueError(
            "Inconsistência numérica na flexão da placa. Rever malha, folgas e rigidezes."
        ) from err
