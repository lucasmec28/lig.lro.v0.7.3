"""Base retangular sem nervuras, quatro hastes iguais. Motor em N, mm e MPa.

Eixos em planta: x paralelo às mesas, y paralelo à alma. Reações verticais
positivas para cima. Ações de equilíbrio N = ΣR, Mx = ΣyR, My = −ΣxR.
"""

from dataclasses import dataclass, fields
from math import atan2, cos, isfinite, pi, sin, sqrt

import numpy as np
from scipy.optimize import brentq, least_squares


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
            not isfinite(getattr(self, f.name)) or getattr(self, f.name) <= 0
            for f in fields(self)
        ):
            raise ValueError(
                "Informe dimensões, resistências e rigidezes positivas e finitas."
            )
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
            raise ValueError(
                "A área efetiva de apoio A2 deve ser pelo menos igual a A1."
            )

    @property
    def nominal_bearing(self):
        return min(
            self.grout_fc, 0.85 * self.fc * min(2.0, sqrt(self.support_area_ratio))
        )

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


def centroid_block(mu, mv):
    """Área cuja pressão uniforme tem centro (mu,mv), para 0 ≤ mu,mv < 1.

    A origem provisória fica no canto comprimido do quadrado unitário.
    Ordenar as excentricidades deixa apenas três topologias de contato.
    """
    u, v = max(mu, mv), min(mu, mv)
    if not (0 <= v <= u < 1):
        raise ValueError("Centro de pressão fora do interior da placa.")
    if u == 0:
        return SQUARE.copy()
    if v >= 1 / 3:
        # Triângulo de catetos iguais a três vezes as coordenadas do centroide.
        corners = [(0, 0), (1.5 * (1 - u), 0), (0, 1.5 * (1 - v))]
    else:
        mean = (1 - u) / (1 + 3 * v**2)
        near, far = mean * (1 + 3 * v), mean * (1 - 3 * v)
        if near <= 1:
            corners = [(0, 0), (near, 0), (far, 1), (0, 1)]
        else:
            # Pentágono = quadrado menos o triângulo (a,b) no canto oposto.
            # F = ab/2, u(1−F) = F(1−2a/3), v(1−F) = F(1−2b/3).
            def other(a):
                return 1.5 * (1 - v / u) + v / u * a

            def residual(a):
                return 0.5 * a * other(a) * (1 - 2 * a / 3 + u) - u

            bound = min(1.0, (3 - u / v) / 2)
            a = (
                bound
                if residual(bound) <= 0
                else brentq(residual, 0, bound, xtol=1e-15)
            )
            corners = [(0, 0), (1, 0), (1, 1 - other(a)), (1 - a, 1), (0, 1)]
    block = 1 - 2 * np.asarray(corners)
    return block if mu >= mv else block[:, ::-1]


def _depth_at_limit(demand, q, radius):
    """Raiz física menor de Y(radius−Y/2) = demand/q, sem cancelamento."""
    z = 2 * demand / q
    disc = radius**2 - z
    if disc < -1e-12 * radius**2:
        raise ValueError(
            "DG1 · O bloco de contato não equilibra o momento com a pressão admitida."
        )
    return z / (radius + sqrt(max(0.0, disc)))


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
        return least_squares(
            fun, start, bounds=([0.0, 1e-9], [pi / 2, 1.0]), **tolerances
        ).x

    if n > 0 and max(target) < n:
        poly = centroid_block(*(target / n))
        geom = integrals(poly)[0]
        if geom[0] > 0:
            q = n / (geom[0] * base.quarter_area)
            if q <= limit * (1 + 1e-9):
                return (
                    poly * signs,
                    np.array([q, 0.0, 0.0]),
                    np.zeros(4),
                    "Hassan · apenas contato",
                    limit,
                )

    if min(target) == 0:
        # Equilíbrio uniaxial para β=1. A profundidade não pode alcançar
        # uma linha de hastes tracionadas (distância à linha neutra nula).
        axis = int(target[1] != 0)
        span, width, edge = (
            (base.length, base.width, base.edge_y)
            if axis == 0
            else (base.width, base.length, base.edge_x)
        )
        f = span / 2 - edge
        line_q = limit * width
        try:
            depth = _depth_at_limit(
                target[axis] * span / 2 + n * f, line_q, span / 2 + f
            )
        except ValueError:
            depth = span
        if depth < edge and line_q * depth >= n:
            # Bloco aquém da primeira linha. As quatro hastes estão no
            # lado tracionado do eixo instantâneo. A eq. 3.9 também vale
            # para a fila próxima, com braço resultante f²/(span/2−Y).
            def four_rods(y):
                return (
                    line_q * y * (span - y) / 2
                    + (line_q * y - n) * f**2 / (span / 2 - y)
                    - target[axis] * span / 2
                )

            if four_rods(depth) < 0:
                depth = (
                    edge
                    if four_rods(edge) <= 0
                    else brentq(four_rods, depth, edge, xtol=1e-14)
                )
        total = line_q * depth - n
        if depth < span / 2 + f and total >= 0:
            plane = np.zeros(3)
            plane[0], plane[axis + 1] = 2 * depth / span - 1, 1
            poly = clip(SQUARE, plane) * signs
            distances = np.maximum(span / 2 - depth - rods[:, axis] * span / 2, 0.0)
            if distances.sum() <= 0:
                raise ValueError("Bloco de Hassan sobre a linha de hastes tracionadas.")
            tensions = total * distances / distances.sum()
            return (
                poly,
                np.array([limit, 0.0, 0.0]),
                tensions,
                "Hassan · contato e hastes",
                limit,
            )
        raise ValueError(
            "Sem solução física uniaxial com o bloco de Hassan. Rever dimensões e ações."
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
        if (
            np.linalg.norm(high(sol)) < 1e-8
            and total >= 0
            and weight > 0
            and len(poly) >= 3
        ):
            return (
                poly,
                np.array([limit, 0.0, 0.0]),
                tensions,
                "Hassan · contato e hastes",
                limit,
            )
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
    return (
        poly,
        sol.x * base.kc,
        tensions,
        "Placa rígida · compatibilidade elástica",
        None,
    )


def _projection(base):
    return max(
        (base.length - 0.95 * base.depth) / 2,
        (base.width - 0.80 * base.flange_width) / 2,
    )


def _bearing_moment(pressure, depth, projection):
    loaded = min(depth, projection)
    return pressure * loaded * (projection - loaded / 2)


def axis_capacity(base, axial, strong):
    """Limite parcial LRFD para N positivo constante segundo DG1 §4.3.7.

    Segue o diagrama de equilíbrio até o primeiro limite das peças modeladas.
    Na fase sem tração aumenta a pressão e reduz-se Y. Depois de atingir a
    pressão de cálculo, Y aumenta com a força T, limitada pela chapa e hastes.
    """
    span, transverse, edge = (
        (base.length, base.width, base.edge_y)
        if strong
        else (base.width, base.length, base.edge_x)
    )
    f = span / 2 - edge
    lever = f - (
        (base.depth - base.flange_t) / 2 if strong else 0.4 * base.flange_width
    )
    if axial <= 0 or lever <= 0:
        return None
    projection = _projection(base)
    mp = 0.90 * base.fy * base.plate_t**2 / 4
    pressure = 0.65 * base.nominal_bearing
    q = pressure * transverse
    if axial >= q * span:
        return 0.0
    # Compressão uniforme. O limite superior λ=1 verifica o painel central
    # separadamente na condição inicial, antes de aumentar o momento.
    initial = axial / (transverse * span)
    inner = sqrt(base.depth * base.flange_width) / 4
    if max(initial * inner**2 / 2, _bearing_moment(initial, span, projection)) >= mp:
        return 0.0

    transition = axial / q
    if _bearing_moment(pressure, transition, projection) >= mp:
        # Inversão das equações 4-47/48 com fp=P/(B·Y), T=0.
        if mp <= axial * projection / (2 * transverse):
            depth = axial * projection**2 / (2 * transverse * mp)
        else:
            depth = 2 * (projection - mp * transverse / axial)
        return max(0.0, axial * (span - depth) / 2)

    # A partir de fp(max), C=P+T=qY. Y não ultrapassa a raiz dupla
    # da equação 4-58 nem o limite de flexão da faixa comprimida.
    max_depth = span / 2 + f
    if mp < pressure * projection**2 / 2:
        max_depth = min(max_depth, _depth_at_limit(mp, pressure, projection))
    rod_cap = base.rod_rd
    strip = tension_strip(base)
    if strip is not None:
        rod_cap = min(rod_cap, strip[2])
    total_t = max(0.0, min(2 * rod_cap, mp * transverse / lever, q * max_depth - axial))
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


def compression_strips(base, poly, pressure):
    """Momento na faixa de 1 mm mais carregada em cada balanço, N·mm/mm.

    Os dois modelos produzem q positivo de um lado de uma reta. Em toda
    linha paralela ao balanço q é uniforme ou linear no trecho comprimido.
    O máximo transversal está numa das bordas da placa, pois q é monótona
    na coordenada transversal para ambos os modelos.
    """
    mp = 0.90 * base.fy * base.plate_t**2 / 4
    rows = []
    for axis, span, line in (
        (0, base.length, 0.475 * base.depth),
        (1, base.width, 0.4 * base.flange_width),
    ):
        for side in (-1, 1):
            peak = 0.0
            for cross in (-1, 1):
                chord = poly[poly[:, 1 - axis] == cross, axis]
                if len(chord) < 2:
                    continue
                arm = side * chord * span / 2 - line
                low, high = max(0.0, min(arm)), max(arm)
                if high <= low:
                    continue
                end_q = [
                    max(
                        0.0,
                        pressure[0]
                        + cross * pressure[2 - axis]
                        + side * 2 * (line + a) / span * pressure[axis + 1],
                    )
                    for a in (low, high)
                ]
                moment = (
                    (high - low)
                    * ((2 * low + high) * end_q[0] + (low + 2 * high) * end_q[1])
                    / 6
                )
                peak = max(peak, moment)
            rows.append(
                dict(
                    axis=axis,
                    side=side,
                    projection=span / 2 - line,
                    peak_moment=peak,
                    capacity=mp,
                    required_t=sqrt(4 * peak / (0.9 * base.fy)),
                    ratio=peak / mp,
                )
            )
    return rows


def dg1_uniaxial(base, axial, mx, my):
    """Referência LRFD independente. §§4.3.1, 4.3.2 e 4.3.6–4.3.8.

    N é positivo na compressão. T e C são forças positivas. Modelo de
    duas fileiras simétricas. Não combina soluções de dois eixos.
    """
    if (mx and my) or not (axial or mx or my):
        return None
    strong = not my
    moment = abs(mx or my)
    span, width, edge = (
        (base.length, base.width, base.edge_y)
        if strong
        else (base.width, base.length, base.edge_x)
    )
    f = span / 2 - edge
    pressure_rd = 0.65 * base.nominal_bearing
    q = pressure_rd * width
    if axial > q * span:
        raise ValueError(
            "DG1 · A compressão supera a resistência total de apoio da placa."
        )
    if not moment:
        ref = "§4.3.1" if axial > 0 else "§4.3.2"
    elif axial == 0:
        ref = "§4.3.6"
    else:
        ref = "§4.3.7" if axial > 0 else "§4.3.8"
    if axial < 0 and moment <= -axial * f:
        # Eq. 4-67, hastes de mesma área, duas em cada linha.
        case = "Tração nas hastes sem contato"
        force = (-axial + moment / f) / 4
        depth = pressure = contact = 0.0
    elif axial > 0 and moment <= axial * (span - axial / q) / 2:
        case = "Apoio sem tração"
        force = 0.0
        depth = max(span - 2 * moment / axial, axial / q)
        contact = axial
        pressure = min(pressure_rd, contact / (depth * width))
    else:
        case = "Apoio e tração"
        # Eqs. 4-32, 4-58 e 4-65. A mesma soma algébrica incorpora o
        # sinal de N no equilíbrio referido à linha de hastes tracionadas.
        depth = _depth_at_limit(moment + axial * f, q, span / 2 + f)
        pressure = pressure_rd
        contact = q * depth
        if contact < axial * (1 - 1e-12):
            raise ValueError(
                "DG1 · A raiz do bloco exigiria compressão nas hastes. "
                "Revise a geometria e o carregamento."
            )
        force = max(0.0, (contact - axial) / 2)
    projection = _projection(base)
    mb = _bearing_moment(pressure, depth, projection)
    if axial > 0:
        # Painel central na condição de compressão centrada, com λ = 1.
        inner = sqrt(base.depth * base.flange_width) / 4
        mb = max(mb, axial / (span * width) * inner**2 / 2)
    lever = f - (
        (base.depth - base.flange_t) / 2 if strong else 0.4 * base.flange_width
    )
    if force > 0 and lever <= 0:
        raise ValueError(
            "DG1 · Hastes internas à linha de flexão do eixo fraco. "
            "O braço do exemplo 4.7-14 não se aplica."
        )
    mt = 2 * force * lever / width
    strip = tension_strip(base)
    if strip is not None:
        mt = max(mt, force * strip[1] / strip[0])
    plate_m = max(mb, mt)
    return dict(
        ref="DG1 " + ref,
        case=case,
        depth=depth,
        pressure=pressure,
        contact=contact,
        rod_max=force,
        required_t=sqrt(4 * plate_m / (0.90 * base.fy)),
        eta_plate=plate_m / (0.90 * base.fy * base.plate_t**2 / 4),
        eta_anchor=force / base.rod_rd,
        eta_bearing=pressure / pressure_rd,
    )


def calculate(
    base, axial, mx, my, independent_shear=True, *, column_mpx=None, column_mpy=None
):
    base.validate()
    if not all(isfinite(v) for v in (axial, mx, my)):
        raise ValueError("Ações não finitas.")
    load = np.array([axial, 2 * mx / base.length, 2 * my / base.width])
    if (column_mpx is None) != (column_mpy is None) or (
        column_mpx is not None
        and any(not isfinite(x) or x <= 0 for x in (column_mpx, column_mpy))
    ):
        raise ValueError(
            "Informe os dois momentos plásticos positivos e finitos da coluna."
        )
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
    scope_notes = []
    try:
        reference = dg1_uniaxial(base, axial, mx, my)
    except ValueError as exc:
        reference = None
        scope_notes.append(str(exc))
    if method.startswith("Hassan"):
        if not (1 <= base.length / base.width <= 2):
            scope_notes.append("Hassan · L/B fora do intervalo estudado de 1 a 2.")
        if axial > 0.30 * 0.65 * base.nominal_bearing * 4 * base.quarter_area:
            scope_notes.append(
                "Hassan · N supera 30% da resistência de apoio LRFD para a área total."
            )
        if column_mpx is None:
            scope_notes.append(
                "Hassan · Conferir 0,2 ≤ |Mx|/Mpx + |My|/Mpy ≤ 0,7 "
                "com os momentos plásticos da coluna."
            )
        else:
            ratio = abs(mx) / column_mpx + abs(my) / column_mpy
            if not 0.2 - 1e-12 <= ratio <= 0.7 + 1e-12:
                scope_notes.append(
                    f"Hassan · |Mx|/Mpx + |My|/Mpy = {ratio:.4f}".replace(".", ",")
                    + " fora do intervalo estudado de 0,2 a 0,7."
                )
    return {
        "scope_notes": scope_notes,
        "compression_strips": compression_strips(base, poly, pressure),
        "dg1_uniaxial": reference,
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
