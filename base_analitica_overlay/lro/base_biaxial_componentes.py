"""Componentes da base W retangular com quatro hastes externas. Unidades N, mm e MPa."""
from dataclasses import dataclass
from itertools import combinations
from math import copysign, fsum, hypot, isclose, isfinite, pi, sqrt

from .channel_upper_washer import nut_geometry
from .column_base_weld import fillet_line_resistance
from .concrete_anchorage import breakout_group
from .concrete_headed import evaluate_headed
from .concrete_shear import aci_steel, evaluate_shear, interaction, shear_breakout_row
from .receiver_weld_group import elastic_weld_group_3d


@dataclass(frozen=True)
class Foundation:
    margins: tuple  # Da borda da placa à do bloco em −x, −y, +x, +y.
    depth: float
    embedment: float  # Da face do concreto até a face de apoio da porca enterrada.
    grout: float

    def bounds(self, base, db):
        nut = nut_geometry(db, db)
        if len(self.margins) != 4 or not all(isfinite(v) for v in (*self.margins, self.depth, self.embedment, self.grout)):
            raise ValueError("Informe quatro distâncias às faces do concreto e dimensões finitas.")
        if self.grout < nut["height"] or min(self.margins) < self.grout:
            raise ValueError("Confira o espaço para a porca de nivelamento e para o graute a 45° nos quatro lados.")
        if self.embedment <= 0 or self.embedment + nut["height"] >= self.depth:
            raise ValueError("A porca enterrada deve caber inteira no bloco abaixo do embutimento informado.")
        left, bottom, right, top = self.margins
        return (-base.width / 2 - left, -base.length / 2 - bottom,
                base.width / 2 + right, base.length / 2 + top)


def anchor_forces(base, tensions, vx, vy, pattern, mz=0.0):
    """Esforços da placa sobre as hastes, com Mz = Σ(x Vy − y Vx) em N·mm.

    ABECE 007:2022, §10.2, Fig. 10.6. A distribuição elástica pressupõe
    quatro rigidezes de corte iguais, contato imediato e placa rígida no plano.
    A folga geométrica real continua considerada na verificação dos furos.
    """
    if pattern not in ("equal_four", "near_row"):
        raise ValueError("Distribuição de corte desconhecida.")
    if len(tensions) != 4 or not all(isfinite(v) for v in (vx, vy, mz, *tensions)) or min(tensions) < 0:
        raise ValueError("Informe quatro trações não negativas, cortantes e momento torsor finitos.")
    if mz and pattern != "equal_four":
        raise ValueError("Mz requer quatro hastes simultaneamente em contato.")
    coords = [(float(-v * base.width / 2), float(u * base.length / 2)) for u, v in base.anchors]
    polar = fsum(x*x + y*y for x, y in coords)
    if not isfinite(polar) or polar <= 0:
        raise ValueError("O grupo de hastes precisa de inércia polar positiva.")
    rods = []
    for i, ((x, y), tension) in enumerate(zip(coords, tensions), 1):
        tx, ty = -mz * y / polar, mz * x / polar
        if pattern == "equal_four":
            sx, sy = vx / 4 + tx, vy / 4 + ty
        else:
            sx = vx / 2 if x * vx > 0 else 0.
            sy = vy / 2 if y * vy > 0 else 0.
        rods.append(dict(id=f"H{i}", x=x, y=y, tension=float(tension), vx=sx, vy=sy, shear=hypot(sx, sy),
                         mz=mz, polar_mm2=polar, vx_torsion=tx, vy_torsion=ty))
    # Tolerância relativa à soma dos módulos em cada equação, inclusive
    # na torção pura, em que as duas forças resultantes se anulam.
    for target, terms in (
        (vx, [r["vx"] for r in rods]),
        (vy, [r["vy"] for r in rods]),
        (mz, [r["x"] * r["vy"] - r["y"] * r["vx"] for r in rods]),
    ):
        if not all(map(isfinite, terms)) or abs(fsum(terms) - target) > 1e-10 * max(1., fsum(map(abs, terms))):
            raise ValueError("Equilíbrio de Vx, Vy e Mz nas hastes não atendido.")
    return rods


def rod_material(area, fy, fu, db, declared_rd):
    if not (isfinite(db) and db > 0 and 0 < area <= pi * db**2 / 4 and isfinite(declared_rd) and declared_rd > 0):
        raise ValueError("Confira a área resistente da rosca, a bitola e a resistência declarada.")
    checks = aci_steel(tension=0, shear=0, area_tension=area, area_shear=area, fy=fy, fu=fu)["checks"]
    return min(declared_rd, checks[0]["resistance"]), checks[1]["resistance"]


def rod_checks(rods, tension_rd, shear_rd):
    rows = []
    for rod in rods:
        nt = dict(demand=rod["tension"], resistance=tension_rd)
        sv = dict(demand=rod["shear"], resistance=shear_rd)
        screen = interaction([nt], [sv])
        rows.append(dict(rod, beta_n=screen["beta_N"], beta_v=screen["beta_V"], ratio=screen["ratio"]))
    return rows


def _plate_ligament(base, rod, rods, hole):
    """Shortest clear segment parallel to the rod reaction on the plate."""
    dx, dy = -rod["vx"] / rod["shear"], -rod["vy"] / rod["shear"]
    candidates = []
    for axis, half, component in (("x", base.width / 2, dx), ("y", base.length / 2, dy)):
        if component:
            distance = half - hole / 2 - copysign(1., component) * rod[axis]
            face = ("+" if component > 0 else "−") + axis
            candidates.append((distance / abs(component), "borda " + face))
    # Translate the hole in the direction of the reaction. First contact
    # with another circle occurs when the centres are one diameter apart.
    # A hole with zero shear also interrupts the ligament.
    for other in rods:
        x, y = other["x"] - rod["x"], other["y"] - rod["y"]
        along, offset = x * dx + y * dy, abs(x * dy - y * dx)
        if along > 0 and (offset <= hole or isclose(offset, hole, rel_tol=1.e-13)):
            clear = along - sqrt(max(0., hole**2 - offset**2))
            candidates.append((clear, "furo " + other["id"]))
    return min(candidates)


def plate_bearing(base, rods, db, hole, fu, washer_side=None):
    """Local plate check after contact. A loose washer takes no lateral load."""
    dimensions = (db, hole, fu, base.width, base.length, base.plate_t)
    if (not all(isfinite(v) and v > 0 for v in dimensions) or hole < db
            or washer_side is not None and not (isfinite(washer_side) and washer_side > 0)):
        raise ValueError("Confira a placa, seu fu, a bitola, o furo e o lado da arruela.")
    if len(rods) != 4 or len({r["id"] for r in rods}) != 4:
        raise ValueError("O contato na placa requer quatro furos identificados.")
    for rod in rods:
        if (not all(isfinite(rod[k]) for k in ("x", "y", "vx", "vy", "shear"))
                or not isclose(rod["shear"], hypot(rod["vx"], rod["vy"]), rel_tol=1.e-10)):
            raise ValueError("Confira a posição e a resultante do cortante em cada haste.")
    edge = min(min(base.width / 2 - abs(r["x"]), base.length / 2 - abs(r["y"])) for r in rods)
    if edge <= hole / 2 or any(hypot(a["x"]-b["x"], a["y"]-b["y"]) <= hole
                               for a, b in combinations(rods, 2)):
        raise ValueError("Furo sem ligamento livre até a borda da placa ou até outro furo.")
    if not any(r["shear"] for r in rods):
        return dict(status="not_demanded", checks=[], pending=[])

    # Worst orientation of the shift, with the loose washer centred on
    # the rod and its sides parallel to the sides of the plate.
    shift = (hole - db) / 2
    cover = margin = None
    pending = [
        "Contato direto na parede do furo. A NBR 8800, 6.3.3.3, restringe os furos alargados "
        "ao atrito e o item 6.7.2.5 trata de arruelas soldadas. Confirmar o caminho do corte.",
        "Sem crédito de corte na arruela solta. Confirmar o deslocamento admissível e a distribuição real de contato.",
    ]
    if washer_side is not None:
        cover = (washer_side - hole) / 2 - shift
        margin = edge - washer_side / 2 - shift
        if cover < 0:
            pending.append("A arruela solta pode deixar parte do furo da placa descoberta no contato.")
        if margin < 0:
            pending.append("A arruela solta pode ultrapassar a borda da placa no contato.")
    else:
        pending.append("Falta o lado da arruela solta para conferir sua cobertura.")

    checks = []
    factor = base.plate_t * fu / 1.35
    bearing = 2.4 * db * factor
    for rod in rods:
        demand = rod["shear"]
        if not demand:
            continue
        lf, limit = _plate_ligament(base, rod, rods, hole)
        tearout = 1.2 * lf * factor
        resistance = min(bearing, tearout)
        if not (isfinite(tearout) and isfinite(bearing) and resistance > 0
                and isfinite(demand / resistance)):
            raise ValueError("Escala numérica inválida para a pressão de contato na placa.")
        checks.append(dict(
            id="bearing_" + rod["id"], ids=[rod["id"]], label="Contato · " + rod["id"],
            method="NBR 8800:2024 · 6.3.3.3(a) por analogia local", lf=lf, limit=limit,
            bearing_rd=bearing, tearout_rd=tearout, demand=demand, resistance=resistance,
            ratio=demand / resistance, governing="Esmagamento" if bearing <= tearout else "Rasgamento",
            shift=shift, washer_cover=cover, washer_edge=margin,
        ))
    return dict(status="partial", checks=checks, pending=pending)


def _verify_pattern(base, rods, pattern):
    """An edge calculation cannot silently use a different shear distribution."""
    if len(rods) != 4 or len({r["id"] for r in rods}) != 4:
        raise ValueError("A ancoragem requer quatro hastes identificadas.")
    vx, vy = (fsum(r[k] for r in rods) for k in ("vx", "vy"))
    mz = rods[0].get("mz", 0.)
    if any(r.get("mz", 0.) != mz for r in rods):
        raise ValueError("Momento torsor inconsistente entre as hastes da mesma hipótese.")
    expected = anchor_forces(base, [r["tension"] for r in rods], vx, vy, pattern, mz)
    tol = 1.e-12 * max(1., max(r["shear"] for r in expected))
    by_position = {(r["x"], r["y"]): r for r in rods}
    for target in expected:
        actual = by_position.get((target["x"], target["y"]))
        if actual is None or any(not isclose(actual[k], target[k], rel_tol=1.e-10, abs_tol=tol)
                                 for k in ("vx", "vy", "shear")):
            raise ValueError("A posição ou o corte das hastes diverge da hipótese de contato da base 2×2.")
    return pattern == "near_row" and vx != 0 and vy != 0


def _cone_2x2(subset, bounds, h, fc):
    """Handle roundoff where adjacent projections meet exactly at s = 3h'."""
    g = breakout_group(subset, bounds, h, fc)
    # In a physical group with h' = smax/3, two squares can appear a
    # fraction of a nanometre apart. Reconstruct only this limiting case.
    if (not g["connected"] and g["narrow"] and g["smax"] < 3*h
            and isclose(g["smax"], 3*g["hcalc"], rel_tol=1.e-13)):
        nominal = g["area"] / g["area0"] * g["psi_ec"] * g["psi_ed"] * g["nb"]
        rd = g["phi"] * nominal
        g.update(connected=True, components=[list(range(len(subset)))],
                 nominal=nominal, resistance=rd, ratio=g["demand"]/rd)
    return g


def _base_pryout(rods, bounds, h, fc, oblique):
    """Active anchors on the 2x2 grid, without torsional shear.

    The corner takes both components. Intersect their lines of action to
    recover the point of application even if the group splits at 3 hef.
    The force vectors are not parallel, so the sum of their magnitudes
    is not the resultant and cannot be used to locate that point.
    """
    active = [r for r in rods if r["shear"] > 0]
    if not active:
        return dict(status="not_demanded", oblique=False, checks=[], reasons=[])
    if oblique and len(active) != 3:
        raise ValueError("Pryout oblíquo requer as três hastes das fileiras dianteiras.")
    checks = []
    kcp = 1.0 if h < 2.5 * 25.4 else 2.0
    phi = .70  # ACI 318-19, Table 17.5.3(c), pryout.
    labels = {"group": "grupo ativo", "row_x": "fileira Vx", "row_y": "fileira Vy",
              "single": "haste isolada"}

    def check(subset, basis):
        # Equal temporary weights request only CCD geometry and basic strength.
        # Actual rod tension is independent of the breakout surface in shear.
        g = _cone_2x2([dict(r, tension=1.) for r in subset], bounds, h, fc)
        if not g["connected"]:
            raise ValueError("Pryout com projeções desconectadas no mesmo grupo.")
        vx, vy = (sum(r[key] for r in subset) for key in ("vx", "vy"))
        demand = hypot(vx, vy)
        cx, cy = g["centroid"]
        rx = sum(r["x"] * (r["vy"] / vy) for r in subset) if vy else cx
        ry = sum(r["y"] * (r["vx"] / vx) for r in subset) if vx else cy
        ex, ey = abs(rx - cx), abs(ry - cy)
        reach = 1.5 * g["hcalc"]
        px, py = 1 / (1 + ex / reach), 1 / (1 + ey / reach)
        ncp = g["area"] / g["area0"] * px * py * g["psi_ed"] * g["nb"]
        nominal = kcp * ncp
        resistance = phi * nominal
        if not (isfinite(demand) and isfinite(resistance) and demand > 0 and resistance > 0
                and isfinite(demand / resistance)):
            raise ValueError("Escala numérica inválida para o pryout.")
        # Record the actual vector in the cone, not the unit geometry weights.
        geometry = dict(g, resultant=(rx, ry), ex=ex, ey=ey, demand=demand,
                        psi_ec_x=px, psi_ec_y=py, psi_ec=px*py, nominal=ncp,
                        resistance=g["phi"]*ncp, ratio=demand/(g["phi"]*ncp))
        method = "ACI 318-19 · 17.7.3 e 17.6.2"
        if basis != "group":
            method += " · verificação complementar"
        prefix = "pryout_" + (basis + "_" if oblique else "")
        label = "Pryout · " + labels[basis] if oblique else "Pryout do concreto"
        checks.append(dict(
            id=prefix + "_".join(g["ids"]), ids=g["ids"], basis=basis,
            label=label, method=method, vx=vx, vy=vy, demand=demand,
            resistance=resistance, ratio=demand/resistance, nominal=nominal, phi=phi,
            kcp=kcp, hef_physical=h, hcalc=g["hcalc"], area=g["area"], area0=g["area0"],
            nb=g["nb"], ncp=ncp, ex=ex, ey=ey, psi_ec=px*py, psi_ed=g["psi_ed"],
            cone_geometry=geometry,
        ))

    # Use physical embedment for connectivity. A narrow block may reduce
    # hcalc exactly to s/3, where adjacent projections just meet.
    sx = max(r["x"] for r in active) - min(r["x"] for r in active)
    sy = max(r["y"] for r in active) - min(r["y"] for r in active)
    split_x = sx >= 3*h or isclose(sx, 3*h, rel_tol=1.e-13)
    split_y = sy >= 3*h or isclose(sy, 3*h, rel_tol=1.e-13)
    groups = {}
    for rod in active:
        key = (rod["x"] if split_x else None, rod["y"] if split_y else None)
        groups.setdefault(key, []).append(rod)
    for group in groups.values():
        check(group, "group")

    if not oblique:
        return dict(status="calculated", oblique=False, checks=checks, reasons=[])

    # Additional comparisons preserve the single-axis limit if a small
    # second component starts engaging another rod. Never add capacities.
    for axis, other, split in (("x", "y", split_y), ("y", "x", split_x)):
        if not split:
            row = [dict(r, **{"v" + other: 0.}) for r in active if r["v" + axis]]
            check(row, "row_" + axis)
    for group in groups.values():
        if len(group) > 1:
            for rod in group:
                check([rod], "single")
    return dict(status="calculated", oblique=True, checks=checks, reasons=[])


def _torsion_pryout(rods, bounds, h, fc):
    """Triagem individual de alavanca do concreto para V e Mz simultâneos.

    ABECE 007:2022, Fig. 11.2b: as áreas individuais param na meia distância
    entre hastes. Mantêm-se os parâmetros de resistência do ACI do aplicativo.
    Esta analogia não constitui uma verificação integral por nenhuma das normas.
    """
    g = _cone_2x2([dict(r, tension=1.) for r in rods], bounds, h, fc)
    checks = []
    kcp = 1.0 if h < 2.5 * 25.4 else 2.0
    phi = .70
    for r, (xmin, ymin, xmax, ymax) in zip(rods, g["projected_rectangles"]):
        if not r["shear"]:
            continue
        # Os planos x=0 e y=0 bissetam os passos do grupo centrado.
        dx = xmax - max(0., xmin) if r["x"] > 0 else min(0., xmax) - xmin
        dy = ymax - max(0., ymin) if r["y"] > 0 else min(0., ymax) - ymin
        area = dx * dy
        ncp = area / g["area0"] * g["psi_ed"] * g["nb"]
        rd = phi * kcp * ncp
        if min(dx, dy, rd) <= 0 or not isfinite(rd):
            raise ValueError("Área tributária de pryout inválida para o grupo sob torção.")
        checks.append(dict(
            id="pryout_mz_" + r["id"], ids=[r["id"]], basis="tributary", label="Pryout · Mz",
            method="Triagem ACI 17.7.3 · área por haste análoga à Fig. 11.2b da ABECE 007",
            vx=r["vx"], vy=r["vy"], demand=r["shear"], resistance=rd, ratio=r["shear"]/rd,
            nominal=kcp*ncp, phi=phi, kcp=kcp, hef_physical=h, hcalc=g["hcalc"],
            area=area, area0=g["area0"], nb=g["nb"], ncp=ncp, psi_ed=g["psi_ed"],
        ))
    return dict(status="partial", oblique=False, checks=checks, reasons=[
        "Torção nas hastes. Conferir a ruptura de borda e o pryout do grupo. "
        "Triagem com resistências do ACI 318-19 e distribuição por analogia às Figuras "
        "11.2b, 11.5 e 11.6 da ABECE 007. Sem aprovação do concreto sob torção."
    ])


def _torsion_edges(rods, bounds, h, fc, depth, db):
    """Verificar as quatro faces sem cancelar os cortes em sentidos opostos.

    A distribuição com Mz não é a distribuição uniforme de evaluate_shear.
    Aplicam-se os mesmos casos de projeção do ACI por fileira, agora com
    excentricidade real das forças. Na direção paralela usa-se o módulo
    por haste na construção virtual perpendicular, sem compensação de sinais.
    """
    checks = []
    for axis, tangent, j in (("x", "y", 0), ("y", "x", 1)):
        for sign, edge in ((-1, bounds[j]), (1, bounds[j + 2])):
            face = ("+" if sign > 0 else "−") + axis
            near, far = sorted({r[axis] for r in rods}, reverse=sign > 0)
            # Casos 1 e 2 com fileiras afastadas, caso 3 com fileiras próximas.
            states = [(near, False), (far, True)] if abs(far-near) >= abs(edge-near) else [(near, True)]
            for pos, accumulate in states:
                row = [r for r in rods if r[axis] == pos]
                for parallel in (False, True):
                    direction = tangent if parallel else axis
                    forces = []
                    for r in row:
                        contributors = [a for a in rods if a[tangent] == r[tangent]] if accumulate else [r]
                        values = [a["v" + direction] for a in contributors]
                        forces.append(sum(abs(v) if parallel else max(0., sign*v) for v in values))
                    if not any(forces):
                        continue
                    result = shear_breakout_row(
                        ca1=abs(edge-pos), positions=[r[tangent] for r in row],
                        edge_min=bounds[1-j], edge_max=bounds[3-j], member_depth=depth,
                        hef=h, diameter=db, fc=fc, forces=forces,
                        ids=[r["id"] for r in row], parallel=parallel,
                    )
                    for q in result["checks"]:
                        checks.append(dict(
                            q, id=f"mz_{face}_{direction}_" + q["id"],
                            label=f"Borda {face} · V{direction} com Mz",
                            method="Triagem " + q["method"] + " · forças por face sob torção",
                            accumulated=accumulate, edge=face, virtual_perpendicular=parallel,
                        ))
    return checks


def anchor_concrete(base, rods, db, foundation, pattern, tension_rd, shear_rd):
    oblique = _verify_pattern(base, rods, pattern)
    bounds = foundation.bounds(base, db)
    h, fc = foundation.embedment, base.fc
    if fc > 10000 * 0.006894757293168361:
        raise ValueError("Resistência do concreto fora do domínio adotado do ACI 318-19.")
    active = [rod for rod in rods if rod["tension"] > 0]
    n_checks, v_checks, pending = [], [], []
    for size in range(1, len(active) + 1):
        for subset in combinations(active, size):
            cone = _cone_2x2(list(subset), bounds, h, fc)
            if cone["connected"]:
                n_checks.append(dict(cone, label="Cone de tração", method="ACI 17.6.2"))

    nut = nut_geometry(db, db)
    radius = nut["corners_max"] / 2
    for rod in rods:
        if min(rod["x"]-bounds[0], bounds[2]-rod["x"], rod["y"]-bounds[1], bounds[3]-rod["y"]) <= radius:
            raise ValueError("A porca enterrada intercepta uma face livre do concreto.")
    if min(base.width - 2*base.edge_x, base.length - 2*base.edge_y) <= 2*radius:
        raise ValueError("As porcas enterradas se sobrepõem.")
    detail = dict(family="buried_nut", detail_confirmed=True, effective_area_qualified=True,
                  detail_ref="Hipótese de barra moldada no bloco com porca heavy hex em concreto íntegro.",
                  bearing_area_ref=nut["source"], actual_available_bearing_area=nut["area"])
    headed = evaluate_headed(rods, bounds, h, fc, nut["area"], detail)
    for mode in ("pullout", "sideface"):
        n_checks.extend(headed[mode]["checks"])
        pending.extend(headed[mode]["reasons"])
    torsion = rods[0].get("mz", 0.) != 0
    if torsion:
        pryout = _torsion_pryout(rods, bounds, h, fc)
        v_checks.extend(_torsion_edges(rods, bounds, h, fc, foundation.depth, db))
    else:
        pryout = _base_pryout(rods, bounds, h, fc, oblique)
    # evaluate_shear recebe corte no seu eixo x. Para Vy permutam-se coordenadas e bordas.
    # ACI R17.7.2.1: junto ao canto, avaliar cada componente e as bordas paralelas.
    for axis in (() if torsion else ("x", "y")):
        component = sum(r["v" + axis] for r in rods)
        if not component:
            continue
        rotated = rods if axis == "x" else [dict(r, x=r["y"], y=r["x"]) for r in rods]
        limits = bounds if axis == "x" else (bounds[1], bounds[0], bounds[3], bounds[2])
        dist = dict(mode=pattern, qualified=True, reference="Hipótese de contato indicada na tela",
                    parallel_model="virtual_perpendicular")
        edge = evaluate_shear(rotated, limits, h, fc, foundation.depth, db, component, dist)["breakout"]
        faces = {"left":"−x","right":"+x","bottom":"−y","top":"+y"} if axis == "x" else {
            "left":"−y","right":"+y","bottom":"−x","top":"+x"}
        for check in edge["checks"]:
            v_checks.append(dict(check, label=f"Ruptura de borda · V{axis} · face {faces[check['edge']]}"))
        pending.extend(edge["reasons"])

    v_checks.extend(pryout["checks"])
    pending.extend(pryout["reasons"])
    steel_n = [dict(demand=r["tension"], resistance=tension_rd) for r in rods]
    steel_v = [dict(demand=r["shear"], resistance=shear_rd) for r in rods]
    # Envoltória conservadora das utilizações da combinação, além dos índices por haste.
    pending = list(dict.fromkeys(pending))
    envelope = interaction(n_checks + steel_n, v_checks + steel_v, pending_reasons=pending)
    return dict(checks=n_checks + v_checks, envelope=envelope, pending=pending, pryout=pryout)


def column_weld(base, profile, nv, mx, my, vx, vy, leg_flange, leg_web, loss_flange, loss_web, washer_side, mz=0.0):
    """Quatro filetes retos e simétricos, comprimentos efetivos centrados na parte reta."""
    if not all(isfinite(v) for v in (nv, mx, my, vx, vy, mz, leg_flange, leg_web, loss_flange, loss_web, washer_side)):
        raise ValueError("Informe esforços e dimensões finitos para os filetes.")
    if min(leg_flange, leg_web, washer_side) <= 0 or min(loss_flange, loss_web) < 0:
        raise ValueError("As pernas devem ser positivas e os descontos nas extremidades não negativos.")
    half_flange = (profile.bf - 2*loss_flange) / 2
    half_web = (min(profile.clear, profile.d - 2*profile.tf) - 2*loss_web) / 2
    for half, leg in ((half_flange, leg_flange), (half_web, leg_web)):
        if 2*half < 4*leg or 2*half > 100*leg:
            raise ValueError("O trecho efetivo deve estar entre 4 e 100 pernas para esta verificação sem redução de comprimento.")
    if profile.d / 2 + leg_flange > base.length / 2 or profile.tw / 2 + leg_web > base.width / 2:
        raise ValueError("O filete ultrapassa a borda da placa.")
    if (base.width / 2 - base.edge_x - washer_side / 2 < half_flange and
            base.length / 2 - base.edge_y - washer_side / 2 < profile.d / 2 + leg_flange):
        raise ValueError("Há interferência entre a arruela superior e o filete externo de mesa.")
    segments = []
    for sign, suffix in ((-1, "−"), (1, "+")):
        y, x = sign * profile.d / 2, sign * profile.tw / 2
        segments.extend([
            dict(id="Mesa " + suffix + "y", start_mm=(-half_flange,y,0), end_mm=(half_flange,y,0),
                 leg_mm=leg_flange, fillet_count=1),
            dict(id="Alma " + suffix + "x", start_mm=(x,-half_web,0), end_mm=(x,half_web,0),
                 leg_mm=leg_web, fillet_count=1)])
    # Mx e My são reações. Vx, Vy e Mz já são ações transmitidas à placa.
    # O grupo plano simétrico tem Jw = Ix + Iy na componente zz do tensor.
    group = elastic_weld_group_3d(segments, (vx,vy,-nv), (0,0,0), (-mx,-my,mz))
    for segment in group["segments"]:
        strength = fillet_line_resistance(segment["leg_mm"]) / segment["throat_mm"]
        segment["design_MPa"] = strength
        segment["ratio"] = segment["max_stress_MPa"] / strength
    return group
