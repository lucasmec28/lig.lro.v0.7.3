"""Triagens locais da base W 2×2. Esforços de uma hipótese equilibrada, em N e mm.

As hipóteses para contato no furo e para a arruela solta estão documentadas
em docs/BASE_BIAXIAL_ANCORAGEM.md. Nenhuma substitui o dispositivo de corte.
"""

from itertools import combinations
from math import hypot, isclose, isfinite, pi, sqrt

from .base_analitica import ANCHORS as UNC
from .base_analitica import fmt as f
from .channel_upper_washer import nut_geometry
from .models import STEELS

NBR = "ABNT NBR 8800:2024, corrigida em 2025"
ACI = "ACI 318-19"
GRADE = "ASTM A572 Gr.50"
NUT = "Porca pesada ASTM A563 Gr. A, UNC · ASME B18.2.2"
PROOF = 75000 * 0.006894757293168361  # 75 ksi, heavy hex A, galvanizada.
GA1, GA2 = 1.10, 1.35


def unc_area(label):
    """Área resistente nominal em mm², passo UNC da Tabela 4-1 do DG1."""
    a = UNC[label.replace('"', "″")]
    return pi / 4 * (a.db - 0.9743 * 25.4 / a.threads_inch) ** 2


def _shear_strength(steel):
    return min(0.60 * steel.fy / GA1, 0.60 * steel.fu / GA2)


def _interaction(a, b):
    """Envoltória de C-J3-4a e do exemplo 4.7-6 do DG1, para um só braço."""
    return max(hypot(a, b), (a + b) / 1.3)


def _rod_bending(b, d, db, rods, add, out):
    """DG1 utiliza Ab e Z nominais. Não reaplicar os redutores da rosca sobre At."""
    active = [r for r in rods if r["shear"] > 0]
    if not active:
        return
    area = pi * db**2 / 4
    z = db**3 / 6
    ft_rd, fv_rd = 0.75 * 0.75 * d["fu_rod"], 0.75 * 0.45 * d["fu_rod"]
    arm = b.plate_t
    immediate = d.get("model") == "mitc4"
    contact = (
        "Contato imediato idealizado na parede do furo."
        if immediate
        else "Corte na parede do furo após deslizamento."
    )
    out["notes"].append(
        f"{contact} Haste em balanço do topo do graute "
        f"à face superior da placa, e = tp = {f(arm)} mm, sem crédito de dupla curvatura ou da arruela solta. "
        f"Ab = πdb²/4 = {f(area)} mm², Z = db³/6 = {f(z)} mm³. "
        f"φFnt = 0,75 × 0,75fu = {f(ft_rd)} MPa e φFnv = 0,75 × 0,45fu = {f(fv_rd)} MPa."
    )
    out["warnings"].append(
        "Confirmar o apoio lateral da haste no topo do graute, sem afastamento vertical da placa. "
        "Se a placa levantar ou o graute não contiver a haste, o braço de flexão aumenta. "
        "As folgas também podem concentrar corte em uma só haste."
    )
    # A porca de nivelamento sob a placa não está apoiada diretamente no concreto.
    # No cenário livre, o corte atua no plano médio da chapa, com αM = 1.
    compare = immediate and d["h_grout"] > 0
    if compare:
        free_arm = d["h_grout"] + arm / 2 + db / 2
        free_rows = []
    for rod in active:
        shear, tension = rod["shear"], rod["tension"]
        moment = shear * arm
        ft = tension / area + moment / z
        fv = shear / area
        n, v = ft / ft_rd, fv / fv_rd
        eta = _interaction(n, v)
        add(
            "rod_bending_" + rod["id"],
            "Haste · tração, flexão e corte · " + rod["id"],
            eta,
            1.0,
            "—",
            "a = (T/Ab + Ve/Z)/(φFnt), b = V/(Ab φFnv), η = máx[√(a²+b²), (a+b)/1,3]",
            f"T = {f(tension / 1000, 3)} kN, V = √(Vx²+Vy²) = {f(shear / 1000, 3)} kN, "
            f"Ve = {f(moment / 1000, 3)} kN·mm, ft = {f(ft)} MPa, fv = {f(fv)} MPa, "
            f"a = {f(n, 4)}, b = {f(v, 4)}.",
            "AISC DG1, 3ª ed., §4.3.3, eqs. 4-27 e 4-28, C-J3-4a e Ex. 4.7-6 · braço adaptado",
        )
        if compare:
            # Mesma haste sob T e V simultâneos. Substituir Ve, nunca acumulá-lo.
            free_moment = shear * free_arm
            free_n = (tension / area + free_moment / z) / ft_rd
            free_rows.append(
                dict(
                    id=rod["id"],
                    moment_Nmm=free_moment,
                    ratio=_interaction(free_n, v),
                )
            )
    if compare:
        critical = max(free_rows, key=lambda row: row["ratio"])
        out["free_arm"] = {
            "arm_mm": free_arm,
            "rows": free_rows,
            "critical": critical,
        }
        summary = ", ".join(
            f"{r['id']} ({f(r['moment_Nmm'] / 1e6, 4)} / {f(r['ratio'], 4)})"
            for r in free_rows
        )
        peak = f"{critical['id']} com η = {f(critical['ratio'], 4)}"
        out["notes"].append(
            "Sensibilidade sem apoio lateral do graute. ABECE 007:2022, §10.2.2, "
            f"eqs. 10.1 e 10.2. ℓ = hgraute + tp/2 + db/2 = {f(free_arm, 3)} mm. "
            "Com αM = 1 e corte no meio da chapa, M = Vℓ substitui Ve na interação do DG1. "
            f"Por haste (M em kN·m / η) — {summary}. Maior índice em {peak}. "
            "Comparação separada. O contato imediato no modelo não comprova a transferência "
            "de corte em furo alargado com arruela solta (§10.2, Tabela 10.1)."
        )
        if critical["ratio"] > 1:
            out["warnings"].append(
                f"Sem apoio lateral do graute, a triagem excede o limite em {peak}. "
                "Demonstrar a contenção lateral ou rever o detalhe de corte."
            )


def _assembly(b, p, d, db, rods, nut, side, ta, hole, add, out):
    """Deslocamentos possíveis no plano das arruelas com lados paralelos à placa."""
    dp = (hole - db) / 2
    da = nut["rod_offset"]
    travel = dp + da
    pitch = min(
        hypot(i["x"] - j["x"], i["y"] - j["y"]) for i, j in combinations(rods, 2)
    )
    edge = min(b.edge_x, b.edge_y)
    x, y = b.width / 2 - b.edge_x, b.length / 2 - b.edge_y

    # Distance from the washer square to a rectangular obstacle. A diagonal
    # collision needs a radial shift, not the same full shift along both axes.
    def clearance(hx, hy):
        return hypot(max(0.0, x - hx - side / 2), max(0.0, y - hy - side / 2))

    gap = clearance(p.bf / 2, p.d / 2)
    if d["weld"] and d["leg_f"] > 0:
        gap = min(gap, clearance(p.bf / 2, p.d / 2 + d["leg_f"]))
    free = min(edge, pitch / 2)
    out["notes"].append(
        f"Arruelas quadradas soltas, superior e inferior, {GRADE}, {f(side)} × {f(side)} × {f(ta)} mm, "
        f"furo Ø{f(db + 1.5, 3)} mm. Placa com furo Ø{f(hole)} mm. "
        f"Folgas radiais da haste na placa e na arruela de {f(dp, 3)} e {f(da, 3)} mm. "
        f"Do centro até o contato da placa são {f(dp, 3)} mm, de uma face à oposta são {f(2 * dp, 3)} mm."
    )
    ref = NBR + " · Tabela 18 corrigida, notas a, c e d · geometria de montagem"
    add(
        "washer_fit",
        "Arruela · cobertura do furo",
        hole + 2 * travel,
        side,
        "mm",
        "df + 2(δp + δa) ≤ lado",
        f"δp + δa = {f(travel, 3)} mm. Sobra mínima por lado = {f((side - hole) / 2 - travel, 3)} mm.",
        ref,
    )
    add(
        "washer_space",
        "Arruela · borda e vizinha",
        side / 2 + travel,
        free,
        "mm",
        "lado/2 + δp + δa ≤ mín(borda, passo/2)",
        f"Borda = {f(edge)} mm, passo = {f(pitch)} mm. Sobra = {f(free - side / 2 - travel, 3)} mm.",
        ref,
    )
    if gap > 0:
        add(
            "washer_column",
            "Arruela · espaço junto à mesa",
            travel,
            gap,
            "mm",
            "δp + δa ≤ distância inicial à mesa e ao filete externo",
            f"Folga residual mínima = {f(gap - travel, 3)} mm. Filete considerado em toda a largura se ativo.",
            ref,
        )
    if gap <= travel:
        out["issues"].append(
            "A arruela pode tocar a mesa ou a solda. Rever a posição da haste e as tolerâncias."
        )
    add(
        "nut_fit",
        "Porca · apoio na arruela",
        nut["corners_max"] + 2 * da,
        side,
        "mm",
        "2Fmáx/√3 + 2δa ≤ lado",
        f"Entre faces até {f(nut['Fmax'])} mm, entre vértices até {f(nut['corners_max'])} mm.",
        NUT,
    )
    add(
        "nut_proof",
        "Porcas · compatibilidade com a haste",
        d["fu_rod"],
        PROOF,
        "MPa",
        "fu da haste ≤ tensão de prova mínima adotada",
        "75 ksi para porca pesada galvanizada com rosca compatível e engate integral. "
        "A tensão de prova serve para seleção do conjunto.",
        NUT,
    )
    if d["h_grout"] > 0:
        add(
            "level_nut",
            "Graute · arruela e porca inferiores",
            ta + nut["height"],
            d["h_grout"],
            "mm",
            "ta + hporca ≤ en",
            f"ta = {f(ta)} mm e hporca = {f(nut['height'])} mm. Reservar espaço para execução do graute.",
            ref,
        )
    else:
        out["issues"].append(
            "Sem altura de graute para a arruela inferior e a porca de nivelamento."
        )
    add(
        "rod_spacing",
        "Ancoragem · passo sem torque",
        4 * db,
        pitch,
        "mm",
        "4db ≤ mín(sx, sy)",
        f"db = {f(db, 3)} mm. Hastes moldadas no local sem torque de protensão.",
        ACI + " · Tabela 17.9.2(a)",
    )
    lateral = min(
        b.edge_x + d["m_xm"],
        b.edge_x + d["m_xp"],
        b.edge_y + d["m_ym"],
        b.edge_y + d["m_yp"],
    )
    side_cover = lateral - nut["corners_max"] / 2
    bottom_cover = d["h_bloco"] - d["hef"] - nut["height"] - db
    cover = min(side_cover, bottom_cover)
    if cover > 0 and d["hef"] > 0:
        add(
            "rod_cover",
            "Ancoragem · cobrimento adotado",
            76.2,
            cover,
            "mm",
            "76,2 ≤ mín(ca − Dv/2, hbloco − hef − hporca − db)",
            f"Lateral = {f(side_cover)} mm e fundo = {f(bottom_cover)} mm, incluindo ponta de uma bitola. "
            "Margem de 3 pol. adotada para o detalhe. Conferir exposição e armadura reais.",
            ACI + " · §§17.9.2 e 20.5.1.3 · critério adicional de montagem",
        )
    else:
        out["issues"].append(
            "Conferir embutimento, porca enterrada, ponta de uma bitola e cobrimento do bloco."
        )
    return hole / 2 + dp, min(side / 2 - da, free - dp)


def _washer(tension, nut, ta, plate, inner, outer, add, out):
    """Anel centrado na haste e contido no aço para todas as posições consideradas."""
    if not tension:
        return
    steel = STEELS[GRADE]
    if nut["area"] <= 0 or outer <= inner or nut["useful_diameter"] / 2 > inner:
        out["issues"].append(
            "Não há anéis independentes de carga e apoio garantidos para a arruela. "
            "Rever o lado, a borda e as tolerâncias antes de calcular sua resistência."
        )
        return
    r0 = nut["excluded_diameter"] / 2
    add(
        "nut_contact",
        "Porca superior · contato na arruela",
        tension / nut["area"],
        steel.fy / GA1,
        "MPa",
        "T / [π(Dútil² − Dexcl²)/4] ≤ fy,a/1,10",
        f"Dútil = {f(nut['useful_diameter'], 3)} mm, Dexcl = {f(2 * r0, 3)} mm, "
        f"A = {f(nut['area'])} mm², T = {f(tension / 1000, 3)} kN.",
        NUT + " · pressão média adotada",
    )
    annulus = pi * (outer**2 - inner**2)
    add(
        "washer_contact",
        "Arruela · contato na placa",
        tension / annulus,
        min(steel.fy, plate.fy) / GA1,
        "MPa",
        "T / [π(Re² − Ri²)] ≤ mín(fy,a, fy,p)/1,10",
        f"Ri = {f(inner, 3)} mm, Re = {f(outer, 3)} mm e A = {f(annulus)} mm². "
        "Considera somente a coroa de apoio garantida com as duas folgas máximas.",
        "Pressão média em coroa concêntrica · critério complementar",
    )
    # Kuwamura (2023), Eqs. 8, 17-21. The simple admissible field Mr=0,
    # Mθ=T/(2π), |Qr|=T/(2πr) is critical at the smallest loaded radius.
    m0 = steel.fy * ta**2 / (4 * GA1)
    rd = 2 * pi * m0 / sqrt(1 + 0.75 * (ta / (2 * r0)) ** 2)
    add(
        "washer_bending",
        "Arruela solta · flexão e corte",
        tension / 1000,
        rd / 1000,
        "kN",
        "TRd = 2πM0 / √[1 + 0,75(ta/2r0)²], M0 = fy,a ta²/(4 × 1,10)",
        f"r0 = {f(r0, 3)} mm, ta = {f(ta)} mm, M0 = {f(m0)} N·mm/mm. "
        f"Para Mr = 0, Mθ = T/(2π) = {f(tension / (2 * pi))} N·mm/mm.",
        "Kuwamura (2023), DOI 10.3130/aijs.88.447, eqs. 8 e 17–21 · campo simplificado",
    )
    add(
        "washer_punch",
        "Arruela · punção",
        tension / 1000,
        2 * pi * r0 * ta * _shear_strength(steel) / 1000,
        "kN",
        "T ≤ 2πr0 ta mín(0,6fy,a/1,10, 0,6fu,a/1,35)",
        f"Perímetro interno = {f(2 * pi * r0)} mm, ta = {f(ta)} mm, τRd = {f(_shear_strength(steel))} MPa.",
        NBR + " · §6.5.5 por analogia local",
    )
    out["notes"].append(
        "Arruela superior sob a maior tração. Triagem adicional com anel de aço inscrito, "
        "sem engaste e sem corte horizontal. Um índice acima de 1 exige revisar a arruela "
        "ou demonstrar outro campo de contato e resistência. A arruela inferior serve ao nivelamento."
    )


def _base_metals(b, p, plate, weld, add, out):
    """Transferência por milímetro na raiz dos filetes retos da base W."""
    if weld is None:
        return
    column = STEELS[GRADE]
    groups = {"Mesa": [], "Alma": []}
    for seg in weld["segments"]:
        key = seg["id"].split()[0]
        ep = seg["endpoint_stresses"]
        if key not in groups or len(ep) != 2:
            raise ValueError("Trecho incompatível com a solda da base W.")
        groups[key].append(seg)
    if any(len(lines) != 2 for lines in groups.values()):
        raise ValueError(
            "O metal-base requer dois filetes de alma e dois externos de mesa."
        )
    for key, lines in groups.items():
        # As três componentes, inclusive as parcelas de Mz, são afins.
        # A norma da força por comprimento é máxima em uma extremidade.
        peaks = [
            max(hypot(*e["line_force_N_per_mm"]) for e in s["endpoint_stresses"])
            for s in lines
        ]
        paired = key == "Alma"
        force = sum(peaks) if paired else max(peaks)
        operation = "soma dos picos dos dois lados" if paired else "maior dos picos"
        for target, material, thickness in (
            ("perfil", column, p.tw if paired else p.tf),
            ("placa", plate, b.plate_t),
        ):
            tau = _shear_strength(material)
            add(
                "metal_" + target + "_" + key.lower(),
                "Metal-base · " + target + " junto à " + key.lower(),
                force,
                tau * thickness,
                "N/mm",
                "q ≤ t mín(0,6fy/1,10, 0,6fu/1,35)",
                f"{key}, {operation} de {f(peaks[0])} e {f(peaks[1])} N/mm. "
                f"{material.name}, t = {f(thickness)} mm, τRd = {f(tau)} MPa.",
                NBR + " · Tabela 9 e §6.5.5 · envoltória local",
            )
    out["notes"].append(
        f"Perfil {GRADE}. Metal-base em faixa de 1 mm íntegra junto à raiz. "
        "Adota-se a resultante √(qx²+qy²+qz²) como corte e uma só espessura para os dois filetes da alma. "
        "Confirmar a transferência local, o detalhamento das extremidades e eventuais percursos de rasgamento."
    )


def hardware_checks(b, p, d, detail, db, rods, weld=None):
    """Retorna verificações, ressalvas e memória de uma combinação, sem aprovar a base."""
    out = {"checks": [], "warnings": [], "issues": [], "notes": []}
    side, ta, hole = detail["washer_side"], detail["washer_t"], detail["df"]
    dimensions = (db, side, ta, hole, d["fu_rod"], b.plate_t, p.tw, p.tf)
    if (
        not all(isfinite(v) and v > 0 for v in dimensions)
        or hole < db
        or ta > STEELS[GRADE].plate_max
    ):
        raise ValueError(
            "Confira as dimensões da base, a arruela e o material da haste."
        )
    if len(rods) != 4 or len({r["id"] for r in rods}) != 4:
        raise ValueError("A montagem da base precisa das quatro hastes identificadas.")
    for r in rods:
        if (
            not all(isfinite(r[k]) for k in ("tension", "shear", "vx", "vy", "x", "y"))
            or r["tension"] < 0
            or not isclose(r["shear"], hypot(r["vx"], r["vy"]), rel_tol=1e-10)
        ):
            raise ValueError("Confira as trações e as componentes de corte por haste.")
    plate = STEELS[d["steel"]]
    nut = nut_geometry(db, db + 1.5, side)
    nominal = unc_area(d["db"])
    if not isclose(d["at"], nominal, rel_tol=0.01):
        out["warnings"].append(
            f"Área informada de {f(d['at'])} mm² difere em mais de 1% da área UNC aproximada "
            f"de {f(nominal)} mm² para {d['db']} (DG1, Tabela 4-1). Conferir rosca e rigidez. "
            "O cálculo mantém a área informada."
        )
        if d["at"] > nominal:
            out["issues"].append(
                "Área resistente superior à referência UNC. Verifique o certificado da haste."
            )

    def add(key, label, sd, rd, unit, equation, substitution, reference):
        if not (
            isfinite(sd) and sd >= 0 and isfinite(rd) and rd > 0 and isfinite(sd / rd)
        ):
            raise ValueError("Geometria ou resultado inválido em " + label + ".")
        out["checks"].append(
            {
                "id": key,
                "label": label,
                "sd": float(sd),
                "rd": float(rd),
                "unit": unit,
                "ratio": float(sd / rd),
                "equation": equation,
                "substitution": substitution,
                "reference": reference,
            }
        )

    inner, outer = _assembly(b, p, d, db, rods, nut, side, ta, hole, add, out)
    tension = max(r["tension"] for r in rods)
    if tension:
        add(
            "rod_tension_nbr",
            "Haste · tração na seção roscada",
            tension / 1000,
            0.75 * pi * db**2 / 4 * d["fu_rod"] / GA2 / 1000,
            "kN",
            "T ≤ 0,75 π db² fu/(4 × 1,35)",
            f"db = {f(db, 3)} mm, fu = {f(d['fu_rod'])} MPa. Tração calculada no equilíbrio biaxial.",
            NBR + " · §6.7.2.2 · resistência isolada por analogia",
        )
    _washer(tension, nut, ta, plate, inner, outer, add, out)
    _rod_bending(b, d, db, rods, add, out)
    _base_metals(b, p, plate, weld, add, out)
    return out
