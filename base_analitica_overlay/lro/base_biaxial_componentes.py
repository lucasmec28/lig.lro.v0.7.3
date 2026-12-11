"""Componentes da base W retangular com quatro hastes externas. Unidades N, mm e MPa."""
from dataclasses import dataclass
from itertools import combinations
from math import hypot, isfinite, pi, sqrt

from .channel_upper_washer import nut_geometry
from .column_base_weld import fillet_line_resistance
from .concrete_anchorage import breakout_group
from .concrete_headed import evaluate_headed
from .concrete_shear import aci_steel, evaluate_pryout, evaluate_shear, interaction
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


def anchor_forces(base, tensions, vx, vy, pattern):
    if pattern not in ("equal_four", "near_row"):
        raise ValueError("Distribuição de corte desconhecida.")
    if len(tensions) != 4 or not all(isfinite(v) for v in (vx, vy, *tensions)) or min(tensions) < 0:
        raise ValueError("Informe quatro trações não negativas e cortantes finitos.")
    rods = []
    for i, ((u, v), tension) in enumerate(zip(base.anchors, tensions), 1):
        x, y = float(-v * base.width / 2), float(u * base.length / 2)
        if pattern == "equal_four":
            sx, sy = vx / 4, vy / 4
        else:
            sx = vx / 2 if x * vx > 0 else 0.
            sy = vy / 2 if y * vy > 0 else 0.
        rods.append(dict(id=f"H{i}", x=x, y=y, tension=float(tension), vx=sx, vy=sy, shear=hypot(sx, sy)))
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


def anchor_concrete(base, rods, db, foundation, pattern, tension_rd, shear_rd):
    bounds = foundation.bounds(base, db)
    h, fc = foundation.embedment, base.fc
    if fc > 10000 * 0.006894757293168361:
        raise ValueError("Resistência do concreto fora do domínio adotado do ACI 318-19.")
    active = [rod for rod in rods if rod["tension"] > 0]
    n_checks, v_checks, pending = [], [], []
    for size in range(1, len(active) + 1):
        for subset in combinations(active, size):
            cone = breakout_group(list(subset), bounds, h, fc)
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
    # evaluate_shear recebe corte no seu eixo x. Para Vy permutam-se coordenadas e bordas.
    # ACI R17.7.2.1: junto ao canto, avaliar cada componente e as bordas paralelas.
    for axis in ("x", "y"):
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

    pryout = evaluate_pryout(rods, bounds, h, fc)
    v_checks.extend(pryout["checks"])
    pending.extend(pryout["reasons"])
    steel_n = [dict(demand=r["tension"], resistance=tension_rd) for r in rods]
    steel_v = [dict(demand=r["shear"], resistance=shear_rd) for r in rods]
    # Envoltória conservadora das utilizações da combinação, além dos índices por haste.
    envelope = interaction(n_checks + steel_n, v_checks + steel_v)
    return dict(checks=n_checks + v_checks, envelope=envelope, pending=list(dict.fromkeys(pending)))


def column_weld(base, profile, nv, mx, my, vx, vy, leg_flange, leg_web, loss_flange, loss_web, washer_side):
    """Quatro filetes retos e simétricos, comprimentos efetivos centrados na parte reta."""
    if not all(isfinite(v) for v in (nv, mx, my, vx, vy, leg_flange, leg_web, loss_flange, loss_web, washer_side)):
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
    group = elastic_weld_group_3d(segments, (vx,vy,-nv), (0,0,0), (-mx,-my,0))
    for segment in group["segments"]:
        strength = fillet_line_resistance(segment["leg_mm"]) / segment["throat_mm"]
        segment["design_MPa"] = strength
        segment["ratio"] = segment["max_stress_MPa"] / strength
    return group
