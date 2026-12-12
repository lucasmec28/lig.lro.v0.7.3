"""Cortes horizontais da nervura retangular. Unidades internas em N, mm e MPa."""

from functools import partial
from itertools import combinations, pairwise
from math import cos, hypot, pi, sqrt

from scipy.optimize import minimize_scalar

from .double_cover_beam import cut_resultants, section_properties
from .engine import plate_ltb
from .models import STEELS


def _edge_cut(beam, edges, y, side):
    """Equilíbrio do corpo inferior. As soldas são ações transmitidas ao receptor."""
    b = beam["width"]
    foot = edges["bottom"]
    web = edges["web"]
    start, end = web["endpoint_stresses"]
    y0 = start["y_mm"]
    length = web["length_mm"]
    h = min(length, max(0.0, y - y0))
    qx, qy = start["qx_N_per_mm"], start["qy_N_per_mm"]
    slope = (end["qx_N_per_mm"] - qx) / length
    # qy constante, qx afim. O momento inclui o primeiro momento de qx(s).
    fx = qx * h + slope * h**2 / 2
    fy = qy * h
    moment = (y - y0) * fx - qx * h**2 / 2 - slope * h**3 / 3 - b * fy / 2
    n = foot["integrated_Fy_N"] + fy
    q = foot["integrated_Fx_N"] + fx
    m = (
        foot["local_couple_Nmm"]
        + (y + beam["height"] / 2) * foot["integrated_Fx_N"]
        + moment
    )
    for load in beam["loads"]:
        if load["y"] < y or (load["y"] == y and side == "above"):
            n -= load["Fy"]
            q -= load["Fx"]
            m -= load["M_centroid"] + (y - load["y"]) * load["Fx"]
    return {"N": n, "Q": q, "M": m}


def _locations(c, beam):
    """Intervalos sem descontinuidade de força, de contorno ou de fluxo de solda."""
    r = c.dh_net / 2
    half = c.root_height / 2
    cuts = {-half, half, -half + c.corner_clip, half - c.corner_clip}
    centers = [p["y"] for p in beam["loads"]]
    for y in centers:
        cuts.update((y - r, y, y + r))
    for lo, hi in pairwise(sorted(cuts)):
        mid = (lo + hi) / 2
        above = sum(y < mid for y in centers)
        hole = next((i for i, y in enumerate(centers, 1) if abs(y - mid) < r), None)
        if hole:
            zone = "hole"
            name = f"furo {hole}" + (" acima" if mid > centers[hole - 1] else " abaixo")
        elif above == 0:
            zone = "end"
            name = "horizontal inferior ao furo 1"
        elif above == len(centers):
            zone = "end"
            name = f"furo {above} à horizontal superior"
        else:
            zone = "inner"
            name = f"entre os furos {above} e {above + 1}"
        yield lo, hi, name, hole, zone


def _candidates(evaluate):
    """Pesquisa numérica em trechos suaves, com refinamento dos picos de cada índice."""
    steps = 16
    samples = [evaluate(i / steps) for i in range(steps + 1)]
    yield from samples
    for key in samples[0]["indices"]:
        values = [sample["indices"][key] for sample in samples]
        for i in range(1, steps):
            if values[i] > max(values[i - 1], values[i + 1]):
                peak = minimize_scalar(
                    lambda t, mode=key: -evaluate(t)["indices"][mode],
                    bounds=((i - 1) / steps, (i + 1) / steps),
                    method="bounded",
                )
                yield evaluate(peak.x)


def _block(c, loads, steel):
    """Todos os blocos contíguos em U que podem destacar-se para +x."""
    from .double_cover import G2, NBR

    t, e, d = c.fin_t, c.edge_x, c.dh_net
    agv, anv = 2 * e * t, (2 * e - d) * t
    blocks = []
    for i, j in combinations(range(c.n), 2):
        ant = (j - i) * (c.pitch - d) * t
        rd = (0.6 * min(steel.fy * agv, steel.fu * anv) + 0.5 * steel.fu * ant) / G2
        sd = sum(max(0.0, load["Fx"]) for load in loads[i : j + 1])
        blocks.append((sd / rd, i + 1, j + 1, ant, sd, rd))
    ratio, first, last, ant, sd, rd = max(blocks)
    return {
        "id": "dc_rib_block",
        "label": f"Nervura · bloco em U dos furos {first} a {last}",
        "demand": sd,
        "resistance": rd,
        "unit": "N",
        "reference": NBR + ", 6.5.6",
        "equation": "FRd = [0,60 min(fy Agv, fu Anv) + 0,5 fu Ant] / γa2",
        "substitution": (
            f"Agv={agv:.3f} mm², Anv={anv:.3f} mm², Ant={ant:.3f} mm², "
            f"fy={steel.fy:g} MPa, fu={steel.fu:g} MPa, γa2={G2:g}, "
            f"ΣFx positivo={sd:.3f} N, FRd={rd:.3f} N, η={ratio:.4f}."
        ),
        "detail": (
            "Blocos de dois ou mais furos consecutivos até a borda livre x+, "
            "com Cts=0,5 para tração não uniforme. Somam-se apenas as parcelas "
            "para fora. Contato e rasgamento de cada furo têm verificação própria."
        ),
    }


def assess(c, transfer, three_group):
    """Retorna envoltórias de componentes, cada qual com um único corte e modelo."""
    from .double_cover import G1, G2, NBR, compression_capacity

    if c.extension != 0 or transfer["status"] != "calculated_conditional":
        return [], [
            "Nervura com extensão requer modelo próprio para a mudança de seção."
        ]
    b, t, height = c.projection, c.fin_t, c.root_height
    if (
        c.pitch <= c.dh_net
        or min(c.edge_x, c.fin_group_x) <= c.dh_net / 2
        or height <= (c.n - 1) * c.pitch + c.dh_net
    ):
        return [], [
            "A dedução dos furos elimina um ligamento da nervura. Rever a geometria."
        ]
    steel = STEELS[c.fin_steel]
    ag, wg = b * t, t * b**2 / 6
    fy_d, fu_d = steel.fy / G1, steel.fu / G2
    compression, props = compression_capacity(b, t, steel.fy, height)
    mn, slender_ltb = plate_ltb(b, t, height, steel.fy, Cb=1.0)
    mr = mn / G1
    edges = {s["id"]: s for s in three_group["segments"]}
    models = transfer["models"]
    reference_beam = next(m["beam"] for m in models if m["id"] == "beam_eb")

    def evaluate(model, beam, lo, hi, location, hole, u):
        # O cosseno reúne pontos junto às tangências e aos saltos de força.
        y = lo if u == 0 else hi if u == 1 else lo + (hi - lo) * (1 - cos(pi * u)) / 2
        side = "above" if u == 0 else "below"
        actions = (
            _edge_cut(beam, edges, y, side)
            if model["id"] == "three_edge"
            else cut_resultants(beam, y, side)
        )
        n, q, m = actions["N"], actions["Q"], actions["M"]
        area, xc, inertia = ag, b / 2, wg * b / 2
        if hole:
            sec = section_properties(b, t, y, [beam["holes"][hole - 1]])
            area, xc, inertia = sec["A"], sec["xc"], sec["I"]
        net_m = m + (b / 2 - xc) * n
        sigma = max(
            0.0,
            n / area - net_m * xc / inertia,
            n / area + net_m * (b - xc) / inertia,
        )
        equivalent = hypot(abs(n) / ag + abs(m) / wg, sqrt(3) * 1.5 * q / ag)
        vr = min(0.6 * fy_d * ag, 0.6 * fu_d * area)
        nr = compression if n < 0 else min(fy_d, fu_d) * ag
        alpha = abs(n) / nr
        beta = abs(m) / mr
        stability = alpha + (8 / 9) * beta if alpha >= 0.2 else 0.5 * alpha + beta
        indices = {
            "gross": equivalent / fy_d,
            "rupture": sigma / fu_d,
            "shear": abs(q) / vr,
            "stability": stability,
        }
        ligaments = {}
        if hole:
            half_chord = max(0.0, b - area / t) / 2
            for key, x1, x2 in (
                ("web", 0.0, c.fin_group_x - half_chord),
                ("free", c.fin_group_x + half_chord, b),
            ):
                left = n / area + net_m * (x1 - xc) / inertia
                right = n / area + net_m * (x2 - xc) / inertia
                ligaments[key] = (x1, x2, left, right)
                indices[key] = max(abs(left), abs(right)) / fy_d
        return {
            "indices": indices,
            "ligaments": ligaments,
            "y": y,
            "n": n,
            "q": q,
            "m": m,
            "area": area,
            "xc": xc,
            "inertia": inertia,
            "net_m": net_m,
            "sigma": sigma,
            "equivalent": equivalent,
            "nr": nr,
            "vr": vr,
            "location": location,
            "model": model["label"],
        }

    critical = {}
    for model in models:
        beam = model["beam"] or reference_beam
        for lo, hi, location, hole, zone in _locations(c, beam):
            section = partial(evaluate, model, beam, lo, hi, location, hole)
            for sample in _candidates(section):
                for mode, value in sample["indices"].items():
                    key = (mode, zone if mode == "rupture" else None)
                    if key not in critical or value > critical[key]["indices"][mode]:
                        critical[key] = sample

    checks = []
    for (mode, zone), s in critical.items():
        description = f"{s['model']}, {s['location']}, y={s['y']:.3f} mm"
        substitution = (
            f"{description}. N={s['n']:.3f} N, Q={s['q']:.3f} N, M={s['m']:.3f} N·mm. "
        )
        eta = s["indices"][mode]
        row = {
            "demand": eta,
            "resistance": 1.0,
            "unit": "—",
            "reference": NBR + ", 6.5.3 a 6.5.5",
        }
        if mode == "gross":
            row.update(
                id="dc_rib_gross",
                label="Nervura · escoamento na seção bruta",
                demand=s["equivalent"],
                resistance=fy_d,
                unit="MPa",
                equation="σeq = √[(|N|/Ag + |M|/Wg)² + 3(1,5Q/Ag)²] ≤ fy/γa1",
                detail="Envoltória elástica de tensões nominais no mesmo corte, critério de von Mises.",
            )
            substitution += f"Ag={ag:.3f} mm², Wg={wg:.3f} mm³, σeq={s['equivalent']:.3f} MPa, fy/γa1={fy_d:.3f} MPa."
        elif mode == "rupture":
            label = {
                "hole": "no furo",
                "inner": "entre furos",
                "end": "nos trechos extremos",
            }[zone]
            row.update(
                id="dc_rib_net_" + zone,
                label="Nervura · tração nominal " + label,
                demand=s["sigma"],
                resistance=fu_d,
                unit="MPa",
                equation="Mn = M + N(b/2 − xn), σt = max(0, N/An + Mn(x − xn)/In) ≤ fu/γa2",
                detail=(
                    "Tensão nominal de tração devida à força axial e à flexão. Nervura de ligação com "
                    "seção mobilizada por inteiro, Ae=An. As fibras extremas estão em x=0 e x=b. "
                    "Nenhum ganho de redistribuição plástica."
                ),
            )
            substitution += (
                f"An={s['area']:.3f} mm², b={b:.3f} mm, xn={s['xc']:.3f} mm, "
                f"In={s['inertia']:.3f} mm⁴, Mn={s['net_m']:.3f} N·mm, "
                f"σt={s['sigma']:.3f} MPa, fu/γa2={fu_d:.3f} MPa."
            )
        elif mode in ("web", "free"):
            x1, x2, left, right = s["ligaments"][mode]
            location = "junto à alma" if mode == "web" else "na borda livre"
            row.update(
                id="dc_rib_ligament_" + mode,
                label="Nervura · ligamento " + location,
                demand=max(abs(left), abs(right)),
                resistance=fy_d,
                unit="MPa",
                reference="Análise elástica nominal suplementar. " + NBR + ", 6.5",
                equation="σ(x) = N/An + Mn(x − xn)/In, max |σ| ≤ fy/γa1",
                detail=(
                    "Triagem de tensão normal nos extremos de cada ligamento. O corte total "
                    "é verificado em separado. A distribuição entre ligamentos e a concentração "
                    "de tensões na borda do furo exigem análise local."
                ),
            )
            substitution += (
                f"An={s['area']:.3f} mm², xn={s['xc']:.3f} mm, In={s['inertia']:.3f} mm⁴, "
                f"Mn={s['net_m']:.3f} N·mm, x de {x1:.3f} a {x2:.3f} mm, "
                f"σ1={left:.3f} MPa, σ2={right:.3f} MPa, fy/γa1={fy_d:.3f} MPa."
            )
        elif mode == "shear":
            row.update(
                id="dc_rib_shear",
                label="Nervura · cisalhamento da seção",
                demand=abs(s["q"]),
                resistance=s["vr"],
                unit="N",
                reference=NBR + ", 6.5.5",
                equation="VRd = min(0,60 fy Ag / γa1, 0,60 fu Anv / γa2)",
                detail=(
                    "Corte total do mesmo trecho. A resistência da seção soma a área de aço "
                    "dos dois ligamentos sem presumir a divisão local de fluxo entre eles."
                ),
            )
            substitution += (
                f"Ag={ag:.3f} mm², Anv={s['area']:.3f} mm², "
                f"VRd,esc={0.6 * fy_d * ag:.3f} N, VRd,rup={0.6 * fu_d * s['area']:.3f} N."
            )
        else:
            row.update(
                id="dc_rib_stability",
                label="Nervura · estabilidade de referência da barra bruta",
                reference=NBR
                + ", 5.3, 5.5.1.2 e 6.5.4, ANSI/AISC 360, F11 (barra maciça)",
                equation="α = |N|/NRd, β = |M|/MRd, η = α/2 + β se α < 0,2 ou α + 8β/9 nos demais casos",
                detail=(
                    "Analogia para a barra bruta, com corte verificado em separado. Compressão de barra isolada entre horizontais "
                    "com K=1 e FLT com Cb=1, admitindo garfos eficazes nas extremidades. "
                    "Sem crédito de travamento intermediário. A referência maciça exige "
                    "validação da influência dos furos e da rigidez dos apoios."
                ),
            )
            substitution += (
                f"L={height:.3f} mm, L/r={props['slender']:.3f}, χ={props['chi']:.5f}, "
                f"NRd={s['nr']:.3f} N, L·b/t²={slender_ltb:.3f}, MRd={mr:.3f} N·mm, "
                f"α={abs(s['n']) / s['nr']:.4f}, β={abs(s['m']) / mr:.4f}."
            )
        row["substitution"] = substitution + f" η={eta:.4f}."
        checks.append(row)
    checks.append(_block(c, reference_beam["loads"], steel))
    return checks, [
        (
            "Cortes horizontais pesquisados numericamente em cada trecho, com cargas pontuais nos centros "
            "dos furos e esforços de ambos os lados. Furos numerados de baixo para cima. "
            "Conferir tensões locais de contato e modos combinados de rasgamento junto às bordas soldadas."
        ),
        (
            "A estabilidade da nervura perfurada requer confirmar as contenções e a influência das aberturas. "
            "A referência de barra maciça não qualifica a estabilidade acoplada do nó."
        ),
    ]
