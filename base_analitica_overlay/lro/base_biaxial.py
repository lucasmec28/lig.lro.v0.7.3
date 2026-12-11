"""Base retangular sem nervuras, quatro hastes iguais. Motor em N, mm e MPa.

Eixos em planta: x paralelo às mesas, y paralelo à alma. Reações verticais
positivas para cima. Ações de equilíbrio N = ΣR, Mx = ΣyR, My = −ΣxR.
"""

from dataclasses import dataclass, fields
from math import atan2, cos, isfinite, pi, sin, sqrt

import numpy as np
from scipy.optimize import least_squares


@dataclass(frozen=True)
class Base:
    length: float
    width: float
    depth: float
    flange_width: float
    flange_t: float
    plate_t: float
    fy: float
    edge_y: float
    edge_x: float
    fc: float
    grout_fc: float
    support_area_ratio: float
    rod_rd: float  # Resistência de cálculo à tração por haste, em N.
    ka: float  # Rigidez axial de uma haste, em N/mm.
    kc: float  # Rigidez normal equivalente do apoio, em N/mm³.

    def validate(self):
        if any(
            not isfinite(getattr(self, f.name)) or getattr(self, f.name) <= 0 for f in fields(self)
        ):
            raise ValueError("Informe dimensões, resistências e rigidezes positivas e finitas.")
        if not (
            self.depth < self.length - 2 * self.edge_y
            and self.flange_width < self.width
            and 2 * self.edge_x < self.width
            and 2 * self.flange_t < self.depth
        ):
            raise ValueError(
                "O perfil deve caber na placa e as duas linhas de hastes devem ficar além das mesas."
            )
        if self.support_area_ratio < 1:
            raise ValueError("A área efetiva de apoio A2 deve ser pelo menos igual a A1.")

    @property
    def nominal_bearing(self):
        return min(self.grout_fc, 0.85 * self.fc * min(2.0, sqrt(self.support_area_ratio)))

    @property
    def quarter_area(self):
        return self.width * self.length / 4

    @property
    def anchors(self):
        # Para (u, v), y = u L/2 e x = −v B/2.
        u = 1 - 2 * self.edge_y / self.length
        v = 1 - 2 * self.edge_x / self.width
        return np.array([[-u, -v], [-u, v], [u, -v], [u, v]])


SQUARE = np.array([[-1.0, -1.0], [1.0, -1.0], [1.0, 1.0], [-1.0, 1.0]])


def clip(poly, plane):
    """Polígono convexo no semiplano plane[0] + plane[1:]·(u,v) >= 0."""
    result = []
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        ha, hb = plane[0] + a @ plane[1:], plane[0] + b @ plane[1:]
        if ha >= 0:
            result.append(a)
        if (ha > 0 and hb < 0) or (ha < 0 and hb > 0):
            result.append(a + ha / (ha - hb) * (b - a))
    return np.array(result).reshape(-1, 2)


def integrals(poly):
    """Integral dos produtos [1,u,v] por triangulação exata de grau dois."""
    matrix = np.zeros((3, 3))
    for i in range(1, len(poly) - 1):
        tri = poly[[0, i, i + 1]]
        a, b = tri[1] - tri[0], tri[2] - tri[0]
        area = abs(a[0] * b[1] - a[1] * b[0]) / 2
        basis = np.column_stack((np.ones(3), tri))
        total = basis.sum(axis=0)
        matrix += area / 12 * (basis.T @ basis + np.outer(total, total))
    return matrix


def uniform_shape(angle, fraction):
    normal = np.array([cos(angle), sin(angle)])
    extreme = sum(abs(normal))
    offset = extreme * (2 * fraction - 1)
    plane = np.r_[offset, normal]
    poly = clip(SQUARE, plane)
    return plane, poly, integrals(poly)[0]


def hassan(base, load):
    n, mu, mv = load
    area = 4 * base.quarter_area
    index = (n + 3 * (abs(mu) + abs(mv))) / (area * base.fc)
    limit = (0.3084 * index + 0.0225) * base.nominal_bearing
    if mu == mv == 0:
        return (
            SQUARE.copy(),
            np.array([n / area, 0.0, 0.0]),
            np.zeros(4),
            "Compressão centrada",
            None,
        )
    # A dupla reflexão conserva o retângulo e permite procurar a normal em um quadrante.
    signs = np.where(load[1:] < 0, -1.0, 1.0)
    target = abs(load[1:])
    rods = base.anchors * signs
    scale = max(1.0, n, np.linalg.norm(target))
    guess = atan2(target[1], target[0])

    def solve(fun, start):
        tolerances = {"ftol": 1e-13, "xtol": 1e-13, "gtol": 1e-13, "max_nfev": 160}
        if min(target) == 0:
            angle = 0.0 if target[1] == 0 else pi / 2
            sol = least_squares(
                lambda f: fun((angle, f[0])), [start[1]], bounds=([1e-9], [1.0]), **tolerances
            )
            return angle, sol.x[0]
        return least_squares(fun, start, bounds=([0.0, 1e-9], [pi / 2, 1.0]), **tolerances).x

    def low(state):
        _, _, geom = uniform_shape(*state)
        return (n * geom[1:] / max(geom[0], 1e-24) - target) / scale

    if n > 0 and max(target) < n:
        sol = solve(low, (guess, 0.6))
        _, poly, geom = uniform_shape(*sol)
        q = n / (geom[0] * base.quarter_area)
        if np.linalg.norm(low(sol)) < 1e-8 and q <= limit * (1 + 1e-9):
            return (
                poly * signs,
                np.array([q, 0.0, 0.0]),
                np.zeros(4),
                "Hassan · apenas contato",
                limit,
            )

    def high(state, details=False):
        plane, poly, geom = uniform_shape(*state)
        reaction = limit * base.quarter_area * geom
        distances = np.maximum(-(plane[0] + rods @ plane[1:]), 0.0)
        total = reaction[0] - n
        tensions = total * distances / max(distances.sum(), 1e-24)
        residual = reaction[1:] - tensions @ rods - target
        if details:
            return poly * signs, tensions, total, distances.sum()
        return residual / scale

    for fraction in (0.12, 0.33, 0.55, 0.77):
        sol = solve(high, (guess, fraction))
        poly, tensions, total, weight = high(sol, True)
        if np.linalg.norm(high(sol)) < 1e-8 and total >= 0 and weight > 0 and len(poly) >= 3:
            return poly, np.array([limit, 0.0, 0.0]), tensions, "Hassan · contato e hastes", limit
    raise ValueError(
        "Sem solução física convergida com o bloco de pressão calibrado de Hassan. Revise a placa e a combinação."
    )


def elastic_contact(base, load):
    """Plano rígido elástico; contato unilateral e quatro molas axiais sem protensão."""
    rods = np.column_stack((np.ones(4), base.anchors))
    scale = max(1.0, np.linalg.norm(load))

    def reactions(plane):
        gap = rods @ plane
        poly = clip(SQUARE, plane)
        matrix = integrals(poly) * base.quarter_area * base.kc
        active = rods[gap <= 0]
        tangent = matrix + base.ka * (active.T @ active)
        return tangent, poly, np.maximum(-gap, 0.0) * base.ka

    start = np.linalg.solve(base.ka * rods.T @ rods, load)
    sol = least_squares(
        lambda d: (reactions(d)[0] @ d - load) / scale,
        start,
        jac=lambda d: reactions(d)[0] / scale,
        xtol=1e-13,
        ftol=1e-13,
        gtol=1e-13,
        x_scale="jac",
        max_nfev=160,
    )
    tangent, poly, tensions = reactions(sol.x)
    if np.linalg.norm(tangent @ sol.x - load) > 1e-7 * scale:
        raise ValueError("Sem convergência no contato elástico.")
    return poly, sol.x * base.kc, tensions, "Placa rígida · compatibilidade elástica", None


def axis_capacity(base, axial, strong):
    """Capacidade LRFD para contato, flexão da placa e duas hastes na linha externa.

    A limitação uniforme de pressão envolve a flexão das projeções completas.
    Usa λ=1 para a projeção interna (limite conservador na compressão).
    """
    span, transverse, edge = (
        (base.length, base.width, base.edge_y) if strong else (base.width, base.length, base.edge_x)
    )
    f = span / 2 - edge
    lever = f - (base.depth - base.flange_t) / 2 if strong else f - 0.4 * base.flange_width
    if lever <= 0:
        return None
    projection = max(
        (base.length - 0.95 * base.depth) / 2,
        (base.width - 0.8 * base.flange_width) / 2,
        sqrt(base.depth * base.flange_width) / 4,
    )
    mp = 0.90 * base.fy * base.plate_t**2 / 4
    pressure = min(0.65 * base.nominal_bearing, 2 * mp / projection**2)
    q = pressure * transverse
    if axial >= q * span:
        return 0.0
    total_t = max(0.0, min(2 * base.rod_rd, mp * transverse / lever, q * (span / 2 + f) - axial))
    depth = (axial + total_t) / q
    return (axial + total_t) * (span - depth) / 2 + total_t * f


def plate_sections(base, poly, pressure, tensions):
    # Resultantes estáticas em cortes completos, referidas às linhas do DG1.
    # A comparação de seção bruta é uma condição necessária, não a solução
    # bidimensional de tensões locais nas vizinhanças de arruelas e soldas.
    rows = []
    for axis, span, width, line in (
        (0, base.length, base.width, (base.depth - base.flange_t) / 2),
        (1, base.width, base.length, 0.4 * base.flange_width),
    ):
        for side in (-1, 1):
            arm = np.zeros(3)
            arm[0] = -line
            arm[axis + 1] = side * span / 2
            outside = clip(poly, arm)
            moment = base.quarter_area * arm @ integrals(outside) @ pressure
            rod_arms = np.maximum(0.0, arm[0] + base.anchors @ arm[1:])
            moment -= rod_arms @ tensions
            capacity = 0.90 * base.fy * base.plate_t**2 * width / 4
            rows.append((axis, side, moment, capacity))
    return rows


def tension_strip(base):
    """Faixa de 45° por haste externa alinhada à face da mesa (DG1 §4.3.2)."""
    anchor_x = base.width / 2 - base.edge_x
    cantilever = base.length / 2 - base.edge_y - base.depth / 2
    if anchor_x >= base.flange_width / 2:
        return None
    # A meia mesa tributária evita dupla contagem das duas hastes da mesma fila.
    left = max(0.0, anchor_x - cantilever)
    right = min(base.flange_width / 2, anchor_x + cantilever)
    width = right - left
    strip_rd = 0.90 * base.fy * width * base.plate_t**2 / (4 * cantilever)
    return width, cantilever, strip_rd


def calculate(base, axial, mx, my, independent_shear=True):
    base.validate()
    if not all(isfinite(v) for v in (axial, mx, my)):
        raise ValueError("Ações não finitas.")
    load = np.array([axial, 2 * mx / base.length, 2 * my / base.width])
    note = None
    if np.all(load == 0):
        poly, pressure, tensions, method, limit = (
            np.empty((0, 2)),
            np.zeros(3),
            np.zeros(4),
            "Sem ações",
            None,
        )
    elif axial < 0:
        poly, pressure, tensions, method, limit = elastic_contact(base, load)
    else:
        try:
            poly, pressure, tensions, method, limit = hassan(base, load)
        except ValueError as exc:
            note = str(exc)
            poly, pressure, tensions, method, limit = elastic_contact(base, load)
    geometry = integrals(poly) * base.quarter_area
    concrete = geometry @ pressure
    rods = np.column_stack((np.ones(4), base.anchors))
    residual = concrete - rods.T @ tensions - load
    if not np.all(np.isfinite(residual)) or np.linalg.norm(residual) > 2e-7 * max(
        1.0, np.linalg.norm(load)
    ):
        raise ValueError("Equilíbrio de N, Mx e My não atendido.")
    capacities = None
    interaction = None
    if axial > 0 and independent_shear:
        capacities = [axis_capacity(base, axial, strong) for strong in (True, False)]
        if all(cap is not None and cap > 0 for cap in capacities):
            interaction = (mx / capacities[0]) ** 2 + (my / capacities[1]) ** 2
    return {
        "method": method,
        "note": note,
        "strip": tension_strip(base),
        "sections": plate_sections(base, poly, pressure, tensions),
        "poly": poly,
        "pressure": pressure,
        "limit": limit,
        "tensions": tensions,
        "qmax": max([0.0] + [pressure[0] + v @ pressure[1:] for v in poly]),
        "area": geometry[0, 0],
        "concrete": concrete,
        "capacities": capacities,
        "interaction": interaction,
        "residual": residual * np.array([1.0, base.length / 2, base.width / 2]),
    }
