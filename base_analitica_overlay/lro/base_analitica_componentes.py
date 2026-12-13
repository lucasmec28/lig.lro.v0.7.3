"""Verificações parciais da base W com duas chapas contínuas.

O equilíbrio rígido é preservado. Os modelos de faixa, T equivalente
e linha de solda são hipóteses separadas. Não há combinação de créditos de
resistência entre os caminhos. Unidades internas N, mm e MPa.
"""

from itertools import combinations, pairwise
from math import hypot, isfinite, pi, sqrt
from types import SimpleNamespace

from .base_biaxial_componentes import _plate_ligament
from .channel_upper_washer import nut_geometry
from .concrete_anchorage import breakout_group
from .concrete_headed import evaluate_headed
from .concrete_shear import aci_steel, interaction, shear_breakout_row
from .models import STEELS
from .receiver_weld_group import elastic_weld_group_3d


def _row(label, demand, capacity, unit="MPa"):
    if capacity <= 0 or demand < 0 or not isfinite(demand / capacity):
        raise ValueError("Verifique o domínio geométrico ou numérico em " + label + ".")
    return label, demand, capacity, unit, demand / capacity


def _plate(s, out, rods):
    p, c, r = s["p"], s["c"], s["r"]
    grade = STEELS[c["plate_grade"]]
    d, b, h = p["d"], p["B"] / 2, p["L"] / 2
    xline = (p["bf"] + p["ts"]) / 2
    tf = s["profile"]["tf"]
    hole, db, tp = p["hole"], p["db"], c["tp"]
    fyd = grade.fy / 1.1
    mrd = fyd * tp**2 / 6
    d0, d1, d2 = r["d"]

    def q(x, y):
        return p["kc"] * max(0, d0 + d1 * y / h + d2 * x / b)

    # Independent pressure envelopes, without discount for the holes or
    # a favourable tensile reaction. Do not add orthogonal alternative paths.
    panels = []
    for name, span, xf, yf, k in (
        ("Entre mesas", d - 2 * tf, xline, d / 2 - tf, 8),
        ("Entre laterais", 2 * xline, xline, h, 8),
        ("Balanço transversal", b - xline, b, h, 2),
    ):
        qref = max(q(i * xf, j * yf) for i in (-1, 1) for j in (-1, 1))
        moment = qref * span**2 / k
        panels.append(
            {"name": name, "span": span, "q": qref, "k": k, "m": moment, "tp": sqrt(6 * moment / fyd)}
        )
        out["rows"].append(_row("Placa · " + name.lower(), moment, mrd, "N·mm/mm"))
    out.update(panels=panels, mrd=mrd)
    issues, details = out["issues"], []
    for a in rods:
        ax, ay = abs(a["x"]), abs(a["y"])
        # Flange support is available in front of it only. A hole crossing
        # a rib cannot be assigned to an arbitrary alternative strip.
        if ax > p["bf"] / 2 + p["ts"] + hole / 2:
            axis, tangent = "x", "y"
            m, n, limit = ax - xline, b - ax, h
        elif ay > d / 2 + hole / 2 and ax + hole / 2 < p["bf"] / 2:
            axis, tangent = "y", "x"
            m, n, limit = ay - d / 2, h - ay, b
        else:
            if a["tension"] > 0:
                issues.append(
                    a["id"] + " sem faixa livre em balanço. Verificar flexão local e alavanca no painel."
                )
            continue
        # Figure 15. Split the pitch on each side. Shorten a flank at
        # an adjacent hole and at the ends of the supporting weld line.
        width = 0.0
        for sign in (-1, 1):
            edge = limit - sign * a[tangent]
            other = [
                (o[tangent] - a[tangent]) * sign / 2
                for o in rods
                if o[axis] == a[axis] and (o[tangent] - a[tangent]) * sign > 0
            ]
            line_edge = (h if axis == "x" else p["bf"] / 2) - sign * a[tangent]
            width += min([edge, line_edge, 1.75 * m] + other)
        if width <= hole:
            issues.append(a["id"] + " sem largura líquida para a faixa de alavanca.")
            continue
        net = width - hole
        inertia = net * tp**3 / 12
        u = c["leq"] * inertia / s["at"]
        kappa = 1.5 * (2 * u - m * m * n) / (n**3 + 3 * m * n * n + 3 * u)
        t = a["tension"]
        extra = max(0.0, -kappa) * t
        a["tension"] += extra
        # Keep the non-prying demand at the root as an alternative.
        root = max(t * m, abs(t * m - extra * n)) / width
        bore = extra * n / net
        rigid = sqrt(4 * (m - db / 2) * t * 1.1 / (width * grade.fu))
        a["band"] = width
        details.append(
            {
                "id": a["id"],
                "axis": axis,
                "m": m,
                "n": n,
                "b": width,
                "net": net,
                "kappa": kappa,
                "tension": t,
                "Q": extra,
                "B": t + extra,
                "root": root,
                "bore": bore,
                "rigid": rigid,
            }
        )
    out["lever"] = details
    if details and any(i["tension"] for i in details):
        rigid = max(details, key=lambda a: a["rigid"])
        flex = max(details, key=lambda a: max(a["root"], a["bore"]))
        out["rows"].extend(
            [
                _row("Espessura sem alavanca · " + rigid["id"], rigid["rigid"], tp, "mm"),
                _row(
                    "Placa sob tração · " + flex["id"],
                    max(flex["root"], flex["bore"]),
                    mrd,
                    "N·mm/mm",
                ),
            ]
        )
        if any(a["Q"] > 1e-6 for a in details):
            issues.append(
                "Alavanca ativa. Compatibilizar a reação de borda com o graute e recalcular o equilíbrio deformável."
            )


def _stiffeners(s, out):
    """Modelo longitudinal contínuo sem descontar cargas em favor do W."""
    p, r = s["p"], s["r"]
    fy, ts = p["fy"], p["ts"]
    all_sections = []
    for strip in r["strips"]:
        for cut in strip["cuts"]:
            depth = cut["height"]
            z = ts * depth**2 / 6
            sigma = abs(cut["M"]) / z
            tau = 1.5 * cut["V"] / (depth * ts)
            span = p["d"] - p["tf"]
            lb = span if abs(cut["y"]) <= span / 2 else (p["L"] - span) / 2
            if abs(cut["y"]) == span / 2:
                lb = max(span, (p["L"] - span) / 2)
            # AISC F11-1 through F11-5, Cb=1. The largest depth is used
            # for slenderness, actual depth for section modulus in the taper.
            lam = lb * p["h"] / (ts * ts) * fy / 200000
            factor = 1.5 if lam <= 0.08 else 1.52 - 0.274 * lam if lam <= 1.9 else 1.9 / lam
            flt = 0.9 * min(1.5, factor) * fy
            all_sections.append(
                dict(
                    cut,
                    line=strip["line"],
                    sigma=sigma,
                    tau=tau,
                    lb=lb,
                    lam=lam,
                    flt=flt,
                    ratio=sigma / flt,
                )
            )
    worst = [max(all_sections, key=lambda a: a[k]) for k in ("sigma", "tau", "ratio")]
    # Elastic instability of a long outstand under uniform compression.
    # A reference value only. The actual gradient and residual stresses
    # require separate assessment. Hmax bounds the tapered projections.
    elastic = 0.43 * pi**2 * 200000 / (12 * (1 - 0.3**2)) * (ts / p["h"]) ** 2
    out["local_cr"] = elastic
    out["cuts"] = worst
    out["rows"].extend(
        [
            _row("Laterais · flexão em seção variável", worst[0]["sigma"], fy / 1.1),
            _row(
                "Laterais · cisalhamento elástico",
                worst[1]["tau"],
                fy / (sqrt(3) * 1.1),
            ),
            _row("Laterais · FLT por analogia", worst[2]["sigma"], worst[2]["flt"]),
            _row("Laterais · flambagem local elástica", worst[0]["sigma"], elastic),
        ]
    )
    if not s["c"]["flat"]:
        out["issues"].append(
            "A ponta de altura nula exige detalhe de terminação da solda e verificação local."
        )


def _leg(t):
    return 3 if t <= 6.3 else 5 if t <= 12.5 else 6 if t <= 19 else 8


def _welds(s, out, rods):
    c, p, r, w = s["c"], s["p"], s["r"], s["profile"]
    tw, tf, d, b = w["tw"], w["tf"], p["d"], p["bf"]
    h, ts, tp = p["h"], p["ts"], c["tp"]
    prof, plate, side = (STEELS[c[k]] for k in ("profile_grade", "plate_grade", "steel"))
    legs = []
    for label, key, tedge, tother, length in (
        ("Mesa / placa", "leg_flange", tf, tp, b - 2 * c["leg_side"]),
        ("Alma / placa", "leg_web", tw, tp, w["clear"]),
        ("Lateral / placa", "leg_base", ts, tp, p["L"]),
        ("Mesa / lateral", "leg_side", tf, ts, h - max(c["leg_flange"], c["leg_base"])),
    ):
        a = c[key]
        lo = _leg(min(tedge, tother))
        hi = tedge if tedge < 6.3 else tedge - 1.5
        if length <= 0:
            raise ValueError("Filetes sobrepostos. Sem comprimento disponível em " + label + ".")
        available = min(a, length / 4, hi)
        legs.append({"name": label, "nom": a, "lo": lo, "hi": hi, "length": length, "used": available})
        if not lo <= a <= hi or length < 4 * a:
            out["issues"].append(
                label
                + " fora do intervalo de filete ou sem quatro pernas de comprimento. Corrigir o detalhe."
            )
        if length < 40:
            out["issues"].append(label + " com menos de 40 mm. Conferir a execução e o comprimento efetivo.")
        if length > 100 * a:
            out["issues"].append(
                label + " com L > 100 pernas. Conferir a redução aplicável a solda de extremidade."
            )
    af, aw, ab, al = [j["used"] for j in legs]
    active_b = legs[0]["length"]
    active_h = legs[3]["length"]
    # One outer fillet per flange, two web fillets. Distinct locations,
    # no credit for the inner flange fillets or compression by contact.
    seg = []
    for sign in (-1, 1):
        y = sign * d / 2
        x = sign * tw / 2
        seg.extend(
            [
                {
                    "id": "M" + str(sign),
                    "start_mm": (-active_b / 2, y, 0),
                    "end_mm": (active_b / 2, y, 0),
                    "leg_mm": af,
                    "fillet_count": 1,
                },
                {
                    "id": "A" + str(sign),
                    "start_mm": (x, -w["clear"] / 2, 0),
                    "end_mm": (x, w["clear"] / 2, 0),
                    "leg_mm": aw,
                    "fillet_count": 1,
                },
            ]
        )
    group = elastic_weld_group_3d(
        seg,
        (p["Vx"] * 1e3, p["Vy"] * 1e3, -p["N"] * 1e3),
        (0.0, 0.0, -tp),
        (-p["Mx"] * 1e6, p["My"] * 1e6, p["Mz"] * 1e6),
    )
    mx, my, mz = map(abs, group["moment_about_centroid_Nmm"])
    # Separate verification for the full vertical load transferred via
    # the two lateral plates. V at each end includes the central panel.
    ends = []
    for strip in r["strips"]:
        for sign in (-1, 1):
            # No fictitious moment at a point support. The full local
            # eccentricity between the rib axis and flange tip is ts/2.
            v = strip["Rplus" if sign > 0 else "Rminus"]
            m = v * ts / 2
            qz = v / active_h
            qx = 6 * m / active_h**2
            endforce = hypot(qz, qx)
            ends.append(
                {
                    "line": strip["line"],
                    "sign": sign,
                    "V": v,
                    "M": m,
                    "qz": qz,
                    "qx": qx,
                    "stress": endforce / (sqrt(2) * al),
                    "base": endforce / min(ts, tf),
                    "flange": hypot(qx, sqrt(3) * qz) / tf,
                }
            )
    # Pressure is integrated as an upper bound of the absolute transverse
    # share. Add concentrated reactions smeared over their tributary strips.
    xline = (b + ts) / 2
    width = p["B"] / 2
    beff = width + (width - xline) ** 2 / (2 * xline)
    qb = beff * r["qmax"]
    # Group anchor intensities sharing a station, not loads at separate y.
    qt = max(
        sum(
            a["tension"] * abs(1 + sign * a["x"] / xline) / (2 * a.get("band", p["hole"]))
            for a in rods
            if a["y"] == y
        )
        for y in {a["y"] for a in rods}
        for sign in (-1, 1)
    )
    fw = 0.6 * 485 / 1.35
    base = qb + qt
    outstress = max(j["stress"] for j in ends)
    out["rows"].extend(
        [
            _row("Soldas do W à placa", group["max_stress_MPa"], fw),
            _row("Soldas da lateral à mesa", outstress, fw),
            _row("Solda externa da lateral à placa", base * sqrt(2) / ab, fw),
        ]
    )

    # Base metal per unit length. The web thickness is shared by two lines.
    def limit(*materials):
        return min(min(0.6 * g.fy / 1.1, 0.6 * g.fu / 1.35) for g in materials)

    max_base = max(
        j["max_stress_MPa"] * j["throat_mm"] / min(tp, tf if j["id"][0] == "M" else tw / 2)
        for j in group["segments"]
    )
    out["rows"].extend(
        [
            _row("Metal-base · W e placa", max_base, limit(prof, plate)),
            _row(
                "Metal-base · lateral e mesa",
                max(j["base"] for j in ends),
                limit(prof, side),
            ),
            _row("Metal-base · lateral e placa", base / min(tp, ts), limit(side, plate)),
        ]
    )
    # W section without fillets. Yielding only. No member buckling.
    hweb = d - 2 * tf
    area = 2 * b * tf + hweb * tw
    ix = (b * d**3 - (b - tw) * hweb**3) / 12
    iy = (2 * tf * b**3 + hweb * tw**3) / 12
    normal = abs(p["N"]) * 1e3 / area + mx * d / (2 * ix) + my * b / (2 * iy)
    shear = 1.5 * hypot((abs(p["Vx"]) * 1e3 / 2 + mz / (d - tf)) / (b * tf), p["Vy"] * 1e3 / (tw * hweb))
    out["rows"].extend(
        [
            _row(
                "W · seção no pé do pilar",
                hypot(normal, sqrt(3) * shear),
                prof.fy / 1.1,
            ),
            _row(
                "W · borda da mesa junto à lateral",
                max(j["flange"] for j in ends),
                prof.fy / 1.1,
            ),
        ]
    )
    out.update(
        legs=legs,
        ends=ends,
        group=group,
        qb=qb,
        qt=qt,
        beff=beff,
        column={"area": area, "ix": ix, "iy": iy, "normal": normal, "shear": shear},
    )


def _detail(s, out, rods):
    """Clearance with a loose square washer translated through the hole gap."""
    p, c, r = s["p"], s["c"], s["r"]
    w = s["profile"]
    block = s["concrete"]
    corners = (-block["left"], -block["back"], block["right"], block["front"])
    db = p["db"]
    nut = nut_geometry(db, db)
    # The special washer has a db + 1.5 mm hole (Table 18, note c).
    gap = r["contact"]["gap"] + 0.75
    washer = s["anchor"]["washer"]
    reach = washer / 2 + gap
    radius = nut["corners_max"] / 2
    x0 = p["bf"] / 2
    free_edge = min(c["edge_x"], c["edge_y"]) - reach
    distance = min(max(abs(a[k] - b[k]) for k in ("x", "y")) for a, b in combinations(rods, 2))
    tip = x0 + p["ts"]

    def clearance(a):
        x, y = abs(a["x"]), abs(a["y"])
        return (
            min(
                max(x0 - x, x - tip) - c["leg_base"],
                max(x - x0, abs(y - w["d"] / 2 + w["tf"] / 2) - w["tf"] / 2) - c["leg_flange"],
                max(x - w["tw"] / 2, y - w["d"] / 2) - c["leg_web"],
            )
            - reach
        )

    joint = min(clearance(a) for a in rods)
    cover = (washer - p["hole"]) / 2 - gap
    margin = min(
        block[k] - dim / 2
        for k, dim in (
            ("left", p["B"]),
            ("right", p["B"]),
            ("front", p["L"]),
            ("back", p["L"]),
        )
    )
    if (
        c["hef"] + nut["height"] >= c["depth"]
        or s["grout"] < nut["height"] + s["anchor"]["washer_t"]
        or margin < s["grout"]
    ):
        out["issues"].append("Verificar espaço das porcas e projeção do graute a 45° no bloco.")
    if (
        min(
            distance / 2,
            min(
                min(
                    a["x"] - corners[0],
                    a["y"] - corners[1],
                    corners[2] - a["x"],
                    corners[3] - a["y"],
                )
                for a in rods
            ),
        )
        <= radius
    ):
        out["issues"].append("Porca inferior com interferência no bloco ou em outra porca. Rever o arranjo.")
    if min(free_edge, cover, joint, distance / 2 - reach) < 0:
        out["issues"].append(
            "A arruela deslocada pode interferir no conjunto, sair da placa ou descobrir o furo. Rever as folgas."
        )
    if p["h"] < c["leg_base"]:
        out["issues"].append("Altura insuficiente para o filete da lateral.")
    if c["flat"] < c["leg_base"]:
        out["issues"].append("Rever altura na ponta do chanfro para executar o filete lateral.")
    a = s["anchor"]
    # Table 18 uses Nb in the direction of the column depth, not both axes.
    setback = {19.05: 80, 22.225: 95, 25.4: 110, 31.75: 125, 38.1: 150, 44.45: 180, 50.8: 200}[db]
    if (
        c["fc"] < a["fc_min"]
        or c["block_y"] < a["block_min"]
        or margin < setback
        or c["depth"] < max(c["block_y"], a["h1"] + 100)
    ):
        out["issues"].append(
            "Dimensões, margens ou resistência do bloco abaixo da referência da Tabela 18. Justificar o detalhe alternativo."
        )
    out.update(
        nut=nut,
        bounds=corners,
        fit={
            "cover": cover,
            "edge": free_edge,
            "joint": joint,
            "pitch": distance - 2 * reach,
            "margin": margin,
            "block_min_x": p["B"] + 2 * max(setback, s["grout"]),
            "block_min_y": max(a["block_min"], p["L"] + 2 * max(setback, s["grout"])),
            "depth_min": max(c["block_y"], a["h1"] + 100),
            "edge_min": reach,
            "edge_max": p["B"] / 2 - tip - c["leg_base"] - reach,
        },
    )


def _edges(s, out, rods):
    """Individual edge and row screen. Alternative accumulated loads.

    Each face is checked for normal and parallel components. The accumulated
    load is projected onto the physical rows, one at a time. For a regular 3/4-rod
    row an equivalent endpoint pair retains extremes, centroid and resultant.
    It is not substituted for a disconnected or narrow projection.
    """
    p, c = s["p"], s["c"]
    bounds = out["bounds"]
    checks = []
    for normal, tangent, sign, edge, lo, hi in (
        ("x", "y", -1, bounds[0], bounds[1], bounds[3]),
        ("x", "y", 1, bounds[2], bounds[1], bounds[3]),
        ("y", "x", -1, bounds[1], bounds[0], bounds[2]),
        ("y", "x", 1, bounds[3], bounds[0], bounds[2]),
    ):
        face = ("+" if sign > 0 else "−") + normal
        for parallel in (False, True):
            component = "v" + (tangent if parallel else normal)

            def load(a, component=component, parallel=parallel, sign=sign):
                return abs(a[component]) if parallel else max(0.0, sign * a[component])

            if not any(load(a) for a in rods):
                continue
            for row in sorted({a[normal] for a in rods}):
                line = sorted([a for a in rods if a[normal] == row], key=lambda a, t=tangent: a[t])
                ca = abs(row - edge)

                def evaluate(
                    group,
                    forces,
                    method,
                    tangent=tangent,
                    face=face,
                    ca=ca,
                    lo=lo,
                    hi=hi,
                    parallel=parallel,
                    component=component,
                ):
                    pos = [a[tangent] for a in group]
                    ids = [a["id"] for a in group]
                    if not sum(forces):
                        return
                    if len(group) > 2:
                        step = (pos[-1] - pos[0]) / (len(pos) - 1)
                        if (
                            min(forces) <= 0
                            or any(abs(y - x - step) > 1e-7 for x, y in pairwise(pos))
                            or step >= 3 * ca
                            or max(pos[0] - lo, hi - pos[-1], c["depth"]) < 1.5 * ca
                        ):
                            out["issues"].append(
                                "Ruptura por corte com linha irregular, desconectada ou estreita. Completar o grupo na face "
                                + face
                                + "."
                            )
                            return
                        # For a 3/4 rod row with spacing < 3c, the full
                        # projection is connected even when endpoints alone
                        # would be disconnected. If needed, leave it pending.
                        if pos[-1] - pos[0] >= 3 * ca:
                            out["issues"].append(
                                "Verificar a projeção da linha completa da face " + face + "."
                            )
                            return
                        total = sum(forces)
                        right = sum((t - pos[0]) * q for t, q in zip(pos, forces)) / (pos[-1] - pos[0])
                        pos = [pos[0], pos[-1]]
                        forces = [total - right, right]
                        ids = [ids[0], ids[-1]]
                        method += " · extremos equivalentes"
                    result = shear_breakout_row(
                        ca1=ca,
                        positions=pos,
                        edge_min=lo,
                        edge_max=hi,
                        member_depth=c["depth"],
                        hef=c["hef"],
                        diameter=p["db"],
                        fc=c["fc"],
                        forces=forces,
                        ids=ids,
                        parallel=parallel,
                    )
                    for item in result["checks"]:
                        checks.append(dict(item, face=face, component=component, case=method))

                for a in line:
                    evaluate([a], [load(a)], "individual")
                evaluate(line, [load(a) for a in line], "linha")
                evaluate(
                    line,
                    [sum(load(z) for z in rods if z[tangent] == a[tangent]) for a in line],
                    "acumulada",
                )
    return checks


def _anchors(s, out, rods):
    p, c, r = s["p"], s["c"], s["r"]
    base = SimpleNamespace(width=p["B"], length=p["L"])
    nut = out["nut"]
    bounds = out["bounds"]
    h, fc = c["hef"], c["fc"]
    details = {
        "family": "buried_nut",
        "detail_confirmed": True,
        "effective_area_qualified": True,
        "detail_ref": "Hipótese de porca heavy hex em concreto íntegro.",
        "bearing_area_ref": nut["source"],
        "actual_available_bearing_area": nut["area"],
    }
    nsteel, vsteel, bearing, pull, side = [], [], [], [], []
    for a in rods:
        ck = aci_steel(
            tension=a["tension"],
            shear=a["shear"],
            area_tension=s["at"],
            area_shear=s["at"],
            fy=250,
            fu=400,
            id=a["id"],
        )["checks"]
        nsteel.append(ck[0])
        vsteel.append(ck[1])
        if a["shear"]:
            lf, stop = _plate_ligament(base, a, rods, p["hole"])
            rd = min(1.2 * lf, 2.4 * p["db"]) * c["tp"] * STEELS[c["plate_grade"]].fu / 1.35
            if rd <= 0:
                raise ValueError("Ligamento insuficiente junto ao furo " + a["id"] + ".")
            bearing.append(
                {
                    "ids": [a["id"]],
                    "lf": lf,
                    "stop": stop,
                    "demand": a["shear"],
                    "resistance": rd,
                    "ratio": a["shear"] / rd,
                }
            )
    for group in [rods] if len(rods) == 4 else [[a] for a in rods]:
        headed = evaluate_headed(group, bounds, h, fc, nut["area"], details)
        for key, dest in (("pullout", pull), ("sideface", side)):
            dest.extend(headed[key]["checks"])
            out["issues"].extend(headed[key]["reasons"])
    if side and len(rods) > 4:
        out["issues"].append("Ruptura lateral verificada por haste. Completar a influência do grupo.")
    if c["Mz"] or any(any(d) for d in s["offsets"]):
        out["issues"].append(
            "Conferir o grupo de ancoragem sob torção ou deslocamentos iniciais. Não se credita cancelamento entre cortes."
        )

    # All connected subsets, including isolated rods. Use the basic cone
    # expression throughout. A projection at the effective depth is necessary.
    def cones(key):
        active = [dict(a, tension=a[key]) for a in rods if a[key] > 0]
        for size in range(1, len(active) + 1):
            for group in combinations(active, size):
                ck = breakout_group(group, bounds, h, fc)
                if ck["connected"]:
                    yield ck

    cone = list(cones("tension"))
    kcp = 1.0 if h < 63.5 else 2.0
    pry = [dict(a, resistance=a["resistance"] * kcp, ratio=a["ratio"] / kcp) for a in cones("shear")]
    edge = _edges(s, out, rods)
    critical = {}
    for key, label, items in (
        ("bearing", "Furo · contato por analogia", bearing),
        ("nsteel", "Haste · tração ACI", nsteel),
        ("vsteel", "Haste · corte ACI", vsteel),
        ("cone", "Cone · subgrupos com alavanca", cone),
        ("pull", "Arrancamento sob a porca", pull),
        ("side", "Ruptura lateral", side),
        ("edge", "Ruptura de borda por corte", edge),
        ("pry", "Pryout · subgrupos", pry),
    ):
        if not items or not any(item["demand"] for item in items):
            continue
        a = max(items, key=lambda i: i["ratio"])
        critical[key] = a
        out["rows"].append(_row(label, a["demand"] / 1e3, a["resistance"] / 1e3, "kN"))
    env = interaction(nsteel + cone + pull + side, vsteel + pry + edge)
    out.update(critical=critical, env=env, bearing=bearing)
    if env["beta_N"] and env["beta_V"]:
        out["rows"].append(_row("Envoltória N–V · ACI parcial", env["ratio"], 1.0, "índice"))
    if any(o["Q"] > 0 for o in out["lever"]):
        ix = max((a["tension"] / 1e3 / r["TRd"]) ** 2 + (a["shear"] / 1e3 / r["VRd"]) ** 2 for a in rods)
        out["rows"].append(_row("Haste com alavanca · NBR", ix, 1.0, "índice"))
        if p["local"]:
            ar = pi * p["core"] ** 2 / 4
            wr = pi * p["core"] ** 3 / 32
            stress = max(
                hypot(
                    a["tension"] / ar + a["shear"] * p["arm"] / wr,
                    4 * a["shear"] / (sqrt(3) * ar),
                )
                for a in rods
            )
            out["rows"].append(_row("Raiz da haste com alavanca", stress, p["fyb"] / 1.1))


def supplement(s):
    c, p, r = s["c"], s["p"], s["r"]
    rods = [
        {
            "id": f"H{i}",
            "x": a["x"],
            "y": a["y"],
            "tension": a["T"] * 1000,
            "vx": a["vx"] * 1000,
            "vy": a["vy"] * 1000,
            "shear": a["V"] * 1000,
        }
        for i, a in enumerate(r["rods"], 1)
    ]
    out = {
        "rows": [_row("Compressão no graute", r["qmax"], 0.85 * c["grout_fc"] / 1.4)],
        "issues": [],
    }
    if c["grout_fc"] < 2 * c["fc"]:
        out["issues"].append("Graute abaixo da referência 2 fck do §6.7.1.5(d). Rever a especificação.")
    _detail(s, out, rods)
    _plate(s, out, rods)
    if s["c"]["grout_override"] is not None or s["c"]["hole_override"] is not None:
        out["issues"].append("Confirmar o detalhamento do furo e do graute adotados fora da Tabela 18.")
    _stiffeners(s, out)
    _welds(s, out, rods)
    _anchors(s, out, rods)
    if any(a["shear"] for a in rods):
        out["issues"].append(
            "Justificar o caminho do corte no furo alargado com arruela solta e a folga após o deslizamento."
        )
        if not p["local"]:
            out["issues"].append("Falta a flexão da haste. Informar diâmetro de raiz e braço na montagem.")
    if any(a["tension"] for a in rods):
        out["issues"].append(
            "Verificar a arruela à flexão e a resistência das porcas e roscas, além de conferir a área de apoio."
        )
    out["issues"].extend(
        [
            "Compatibilizar flexão bidirecional, contato e forças das faixas com a transferência real nas soldas e na mesa do W.",
            "Conferir instabilidade local e do conjunto de chapas chanfradas, acessos de soldagem e enrijecimento da mesa.",
            "Concluir ancoragem, fendilhamento, cobrimentos, armaduras e dimensionamento do bloco para o detalhe executado.",
        ]
    )
    out["issues"] = list(dict.fromkeys(out["issues"]))
    return out
