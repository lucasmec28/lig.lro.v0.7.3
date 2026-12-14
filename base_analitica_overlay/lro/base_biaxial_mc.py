"""Base sem enrijecedores. Um cálculo para formulário, croqui, Word e PDF."""

from math import isfinite, pi

from .base_analitica import fmt as f
from .base_analitica_mc import pdf, word
from .base_biaxial import Base, calculate
from .base_biaxial_componentes import (
    Foundation,
    anchor_concrete,
    anchor_forces,
    column_weld,
    plate_bearing,
    rod_checks,
    rod_material,
)
from .base_biaxial_desenho import image
from .base_biaxial_hastes import hardware_checks
from .base_biaxial_placa import flexible_plate
from .base_biaxial_mapa import contact_map
from .base_plate import ANCHORS, DETAIL
from .models import STEELS, profiles

PATHS = (
    "Sem cortante",
    "Atrito ou chave verificados separadamente",
    "Cortante transmitido pelos chumbadores",
)
TITLE = "Base W sem enrijecedores"
SCOPE = (
    "Verificação parcial por componentes. Confirmar a rigidez do apoio, o contato nas hastes, "
    "o detalhe de montagem e a resistência do bloco e da fundação. A análise elástica da placa "
    "é complementar e não comprova sua resistência plástica global."
)
HARDWARE = (
    "Pilar e arruelas ASTM A572 Gr.50, porcas pesadas ASTM A563 A com rosca UNC, sem protensão. "
    "Arruelas soltas, porca de nivelamento e graute curado. Confirmar as especificações no detalhe."
)
OBLIQUE = (
    "Pryout com três hastes ativas. A resultante reúne as duas componentes de cada grupo de projeções "
    "conectadas. A área projetada exclui a parte exclusiva da haste inativa. As fileiras e as hastes "
    "isoladas são conferências complementares."
)
STANDARDS = (
    "AISC Design Guide 1, 3ª ed., §§4.3.2, 4.3.3, 4.3.6 a 4.3.8 e 4.3.11. Hassan et al. (2021), "
    "Engineering Structures 237, 112165, DOI 10.1016/j.engstruct.2021.112165. "
    "ACI 318-19, cap. 17. ABNT NBR 8800:2024, corrigida em 2025, 6.2, 6.3, 6.5 e Tabela 18 como referência de detalhe."
)
MODELS = {"mitc4": "Placa flexível · MITC4", "legacy": "Método anterior · R03"}
MITC_SCOPE = (
    "Verificação parcial em regime elástico. A chapa pode levantar e voltar a apoiar no graute. "
    "As trações já incluem a redistribuição e a alavanca representadas pelo contato. "
    "A resistência plástica global, o empenamento restringido do pilar e a fundação completa ficam fora do modelo."
)
MITC_REFS = (
    "Cloete (2017), tese, University of Pretoria, §1.3. ABECE 007:2022, §10.2 e figs. 10.6 e 11.2. "
    "AISC Design Guide 1, 3ª ed., §§4.3.2 e 4.3.3. ACI 318-19, cap. 17. "
    "ABNT NBR 8800:2024, versão corrigida em 2025, seções 6.2, 6.3 e 6.5. "
    "A geometria da Tabela 18 é referencial. A análise biaxial é alternativa ao procedimento do item 6.7."
)
DATA = {
    "model": "legacy",
    "mz": 0.0,
    "project": "Base W · combinação 1",
    "n": 100.0,
    "mx": 22.0,
    "my": 15.0,
    "vx": 0.0,
    "vy": 0.0,
    "w": "W 250 x 44,8",
    "steel": "ASTM A36",
    "l": 450.0,
    "b": 320.0,
    "tp": 25.0,
    "ey": 40.0,
    "ex": 40.0,
    "db": '3/4"',
    "fc": 30.0,
    "grout": 60.0,
    "ratio": 1.0,
    "at": 215.0,
    "le": 400.0,
    "kc": 20.0,
    "rd": 60.0,
    "path": PATHS[0],
    "fy_rod": 250.0,
    "fu_rod": 400.0,
    "m_xm": 150.0,
    "m_ym": 150.0,
    "m_xp": 150.0,
    "m_yp": 150.0,
    "h_bloco": 700.0,
    "hef": 400.0,
    "h_grout": 40.0,
    "weld": True,
    "leg_f": 6.0,
    "leg_w": 5.0,
    "loss_f": 0.0,
    "loss_w": 0.0,
    "flexible": False,
    "check_plastic": False,
    "mpx": 0.0,
    "mpy": 0.0,
}
PROFILES = {k: v for k, v in profiles().items() if v.family == "W"}
PLATES = {k: v for k, v in STEELS.items() if v.plate_allowed}


def normalize(values):
    if not isinstance(values, dict) or set(values) - set(DATA):
        raise ValueError("Entradas desconhecidas no projeto da base.")
    d = DATA | values
    for k, initial in DATA.items():
        v = d[k]
        if isinstance(initial, float):
            if type(v) not in (int, float) or not isfinite(v) or abs(v) > 1e12:
                raise ValueError(
                    "Valor numérico inválido ou fora do domínio de entrada em "
                    + k
                    + "."
                )
            d[k] = float(v)
        elif type(v) is not type(initial):
            raise ValueError("Entrada incompatível em " + k + ".")
    if (
        d["model"] not in MODELS
        or d["w"] not in PROFILES
        or d["steel"] not in PLATES
        or d["db"] not in ANCHORS
        or d["path"] not in PATHS
    ):
        raise ValueError(
            "Escolha perfil, aço, bitola e caminho do cortante disponíveis no catálogo."
        )
    if len(d["project"]) > 150 or not all(
        32 <= ord(ch) <= 0xD7FF
        or 0xE000 <= ord(ch) <= 0xFFFD
        or 0x10000 <= ord(ch) <= 0x10FFFF
        for ch in d["project"]
    ):
        raise ValueError("Identificação do projeto inválida.")
    if d["mz"] and (d["model"] != "mitc4" or d["path"] != PATHS[2]):
        raise ValueError(
            "Para Mz diferente de zero, selecione a placa flexível MITC4 e o corte pelos chumbadores."
        )
    if d["model"] == "mitc4" and d["path"] == PATHS[0] and (d["vx"] or d["vy"]):
        raise ValueError(
            "Vx ou Vy diferente de zero. Defina o caminho do cortante ou zere os esforços."
        )
    return d


def direction(axis, side):
    return ("+y" if side > 0 else "−y") if axis == 0 else ("−x" if side > 0 else "+x")


def ratio(v):
    if v > 1 and round(float(v), 3) <= 1:
        return "> 1,000"
    if v < 1 and round(float(v), 3) >= 1:
        return "< 1,000"
    return f(v, 3)


def fillets(p, d):
    rows = []
    for name, z, t, length in (
        ("Mesa", d["leg_f"], p.tf, p.bf - 2 * d["loss_f"]),
        ("Alma", d["leg_w"], p.tw, min(p.clear, p.d - 2 * p.tf) - 2 * d["loss_w"]),
    ):
        smaller = min(t, d["tp"])
        minimum = (
            3 if smaller <= 6.3 else 5 if smaller <= 12.5 else 6 if smaller <= 19 else 8
        )
        maximum = t if t < 6.3 else t - 1.5
        rows.append(
            {
                "part": name,
                "length": length,
                "leg": z,
                "minimum": minimum,
                "maximum": maximum,
                "effective": min(z, length / 4),
                "valid": minimum <= z <= maximum,
            }
        )
    return rows


def _plate_response(b, p, detail, n, mx, my):
    """Um único campo equilibrado para placa, apoio e cada grupo de hastes."""
    b.validate()
    flex = None
    if any((n, mx, my)):
        flex = flexible_plate(
            b,
            n,
            mx,
            my,
            web_t=p.tw,
            hole=detail["df"],
            washer=detail["washer_side"],
            primary=True,
        )
        if not flex["converged"]:
            raise ValueError(
                "Trações ou contato variaram mais de 3% mesmo após refino. "
                "Sem resultado MITC4 confiável. Confira as rigidezes e a geometria."
            )
    return {
        "method": "Placa flexível MITC4" if flex else "Sem flexão fora do plano",
        "tensions": flex["tensions"] if flex else [0.0] * 4,
        "concrete": flex["contact_resultant"] if flex else (0.0, 0.0, 0.0),
        "sections": flex["sections"] if flex else [],
        "residual": flex["residual"] if flex else (0.0, 0.0, 0.0),
        "area": flex["area"] if flex else 0.0,
        "qmax": flex["qmax"] if flex else 0.0,
        "scope_notes": [],
        "poly": [],
        "compression_strips": [],
        "strip": None,
        "limit": None,
        "interaction": None,
        "capacities": None,
        "dg1_uniaxial": None,
        "note": None,
    }, flex


def evaluate(values):
    d = normalize(values)
    p, steel, detail, db = (
        PROFILES[d["w"]],
        PLATES[d["steel"]],
        DETAIL[d["db"]],
        ANCHORS[d["db"]],
    )
    if not steel.plate_min <= d["tp"] <= steel.plate_max:
        raise ValueError("Espessura fora do intervalo do aço selecionado.")
    if d["at"] <= 0 or d["at"] > pi * db**2 / 4 or d["le"] <= 0:
        raise ValueError(
            "Confira a área resistente da rosca e o comprimento deformável."
        )
    foundation = Foundation(
        tuple(d["m_" + key] for key in ("xm", "ym", "xp", "yp")),
        d["h_bloco"],
        d["hef"],
        d["h_grout"],
    )
    n, mx, my = d["n"] * 1000, d["mx"] * 1e6, d["my"] * 1e6
    vx, vy = (d["vx"] * 1000, d["vy"] * 1000) if d["path"] != PATHS[0] else (0.0, 0.0)
    via_rods = d["path"] == PATHS[2]
    primary = d["model"] == "mitc4"
    mz = d["mz"] * 1e6
    in_plane = bool(vx or vy or mz)
    if primary and min(d["h_grout"], d["hef"], d["h_bloco"]) <= 0:
        raise ValueError("Informe graute, embutimento e altura do bloco positivos.")
    tr, vr = rod_material(d["at"], d["fy_rod"], d["fu_rod"], db, d["rd"] * 1000)
    if min(d["l"], d["b"]) <= 0 or min(foundation.margins) < 0:
        raise ValueError(
            "Use dimensões positivas de placa e margens não negativas do bloco."
        )
    scale = min(
        1 + 2 * min(foundation.margins[0::2]) / d["b"],
        1 + 2 * min(foundation.margins[1::2]) / d["l"],
    )
    effective_ratio = min(d["ratio"], 4.0, scale**2)
    b = Base(
        d["l"],
        d["b"],
        p.d,
        p.bf,
        p.tf,
        d["tp"],
        steel.fy,
        d["ey"],
        d["ex"],
        d["fc"],
        d["grout"],
        effective_ratio,
        tr,
        200000 * d["at"] / d["le"],
        d["kc"],
    )
    x, y = b.width / 2 - b.edge_x, b.length / 2 - b.edge_y
    if min(x, y - p.d / 2, b.edge_x, b.edge_y) <= detail["df"] / 2:
        raise ValueError(
            "O furo deve caber na placa, ficar além da mesa e separado dos demais furos."
        )
    args = {}
    if d["check_plastic"] and not primary:
        if min(d["mpx"], d["mpy"]) <= 0:
            raise ValueError(
                "Informe momentos plásticos positivos nos dois eixos ou desative a comparação."
            )
        args = {"column_mpx": d["mpx"] * 1e6, "column_mpy": d["mpy"] * 1e6}
    flex = None
    if primary:
        r, flex = _plate_response(b, p, detail, n, mx, my)
    else:
        r = calculate(b, n, mx, my, not via_rods, **args)
        if not any((n, mx, my)) and in_plane:
            r["method"] = "Cortante isolado · sem N, Mx ou My"
    warnings, issues, checks, patterns = [], [], [], []

    def add(name, sd, rd=1.0, unit="—"):
        if not (isfinite(sd) and isfinite(rd) and rd > 0 and sd >= 0):
            raise ValueError("Resultado inválido em " + name + ".")
        checks.append((name, sd, rd, unit, sd / rd))

    if not any((n, mx, my, vx, vy, mz)):
        warnings.append("Sem solicitações de cálculo. Informe uma combinação não nula.")
    if r["note"]:
        warnings.append(r["note"] + " Foi utilizado o modelo elástico complementar.")
    warnings.extend(r.get("scope_notes", []))
    if r["method"].endswith("elástica"):
        warnings.append(
            "Compatibilidade elástica complementar. Confirmar rigidez da placa, do apoio e das hastes."
        )
    washer = detail["washer_side"]
    if min(x, y, b.edge_x, b.edge_y) < washer / 2:
        issues.append(
            "Arruela superior sobreposta à adjacente ou excedendo a borda da placa."
        )
    if x - washer / 2 < p.bf / 2 and y - washer / 2 < p.d / 2:
        issues.append("A arruela superior interfere na mesa do pilar.")
    if min(b.edge_x, b.edge_y) < detail["a1"]:
        warnings.append(
            f"Borda da placa inferior à referência a₁ de {f(detail['a1'], 1)} mm da Tabela 18. Conferir o detalhe específico."
        )
    if min(2 * x, 2 * y) < detail["a2"]:
        warnings.append(
            f"Passo inferior à referência a₂ de {f(detail['a2'], 1)} mm da Tabela 18. Conferir o detalhe específico."
        )
    if d["ratio"] > effective_ratio:
        warnings.append(
            f"A₂/A₁ informada de {f(d['ratio'], 3)} limitada a {f(effective_ratio, 3)} "
            "pela área semelhante e centrada que cabe no bloco e pelo teto de 4 do DG1."
        )
    if d["path"] == PATHS[0] and (d["vx"] or d["vy"]):
        warnings.append(
            f"Opção sem cortante. Vx = {f(d['vx'])} e Vy = {f(d['vy'])} kN estão salvos, "
            "mas o cálculo usa Vx = Vy = 0. Mude o caminho do corte para aplicá-los."
        )
    add("Apoio da placa", r["qmax"], 0.65 * b.nominal_bearing, "MPa")
    tmax = max(r["tensions"])
    add("Maior tração por haste", tmax / 1000, tr / 1000, "kN")
    if primary:
        if via_rods and in_plane:
            issues.append(
                "Contato imediato nas quatro hastes, sem crédito de atrito. "
                "Justificar no detalhe a transmissão do corte com furo alargado e arruela solta. "
                "A hipótese de cálculo não garante o contato simultâneo em obra."
            )
        if mz:
            issues.append(
                "Torção pura no plano. Conferir eventual tração adicional por empenamento do perfil W "
                "e as verificações de grupo no concreto sob torção."
            )
        if flex:
            warnings.extend(flex["notes"])
            if flex["stress_delta"] <= 0.10:
                add(
                    "Flexão local elástica · von Mises",
                    flex["sigma_vm"],
                    flex["stress_rd"],
                    "MPa",
                )
            else:
                issues.append(
                    "Pico de tensão instável entre malhas. O índice dos cortes não libera a flexão local."
                )
            if flex["pressure_delta"] > 0.05:
                issues.append(
                    "Pressão de pico sem estabilidade entre malhas. Rever o apoio local."
                )
            if flex["sigma_vm"] > flex["stress_rd"]:
                issues.append(
                    "A tensão de pico supera fy/1,10. Rever a chapa antes de usar a distribuição elástica."
                )
    if tmax > 0 and not primary:
        if r["strip"] is None:
            warnings.append(
                "Haste fora da largura tributária da mesa. A faixa local de tração exige outro modelo."
            )
        else:
            add("Placa · faixa em tração", tmax / 1000, r["strip"][2] / 1000, "kN")
    for axis, side, m, cap in r["sections"]:
        add(
            ("Flexão média na seção " if primary else "Corte bruto ")
            + direction(axis, side),
            abs(m) / 1e6,
            cap / 1e6,
            "kN·m",
        )
    for v in r.get("compression_strips", []):
        add(
            "Faixa comprimida " + direction(v["axis"], v["side"]),
            v["peak_moment"] / 1000,
            v["capacity"] / 1000,
            "kN·m/m",
        )
    if r["interaction"] is not None:
        add("Interação parcial DG1 4-69", r["interaction"])
    elif r["capacities"] is not None:
        warnings.append(
            "Capacidade uniaxial nula ou geometria fora da aplicação da equação 4-69. Interação indisponível."
        )
    uni = r.get("dg1_uniaxial")
    if uni:
        for key, title in (
            ("eta_plate", "placa"),
            ("eta_anchor", "haste"),
            ("eta_bearing", "apoio"),
        ):
            if uni.get(key) is not None:
                add("DG1 uniaxial · " + title, uni[key])
    cases = [
        ("equal_four", "Quatro hastes em contato" if via_rods else "Tração nas hastes")
    ]
    if not primary and via_rods and (vx or vy):
        cases.append(("near_row", "Fileira dianteira em cada direção"))
    if d["path"] == PATHS[1] and (vx or vy):
        warnings.append(
            "Atrito ou chave recebe o cortante informado. Sua resistência requer verificação própria."
        )
    models = [("Principal", r["tensions"])]
    if d["flexible"] and not primary:
        if any((n, mx, my)):
            try:
                flex = flexible_plate(
                    b, n, mx, my, web_t=p.tw, hole=detail["df"], washer=washer
                )
            except ValueError as exc:
                issues.append("Análise de placa flexível pendente. " + str(exc))
            else:
                warnings.extend(flex["notes"])
                if flex["converged"]:
                    models.append(("Flexível", flex["tensions"]))
                else:
                    issues.append(
                        "Forças da placa flexível excluídas das verificações por falta de convergência."
                    )
                if not flex["local_converged"]:
                    issues.append(
                        "Picos locais sem convergência. Não concluir a verificação da placa."
                    )
                elif (
                    flex["qmax"] > 0.65 * b.nominal_bearing
                    or flex["sigma_vm"] > flex["stress_rd"]
                ):
                    issues.append(
                        "Pico acima da referência elástica. Rever a placa e o apoio."
                    )
        else:
            warnings.append(
                "Placa flexível sem ações normais. Análise de flexão não aplicável."
            )
    # Each complete group must stay in equilibrium. No mixing of individual maxima.
    combinations = [
        (model, tensions, mode, label)
        for model, tensions in models
        for mode, label in cases
    ]
    for i, (model, tensions, mode, label) in enumerate(combinations, 1):
        title = model + " · " + label if len(models) > 1 else label
        rods = anchor_forces(
            b, tensions, vx if via_rods else 0.0, vy if via_rods else 0.0, mode, mz=mz
        )
        checks_rod = rod_checks(rods, tr, vr)
        if primary:
            # Seção nominal com rosca no plano de corte. Esta comparação do
            # aço não autoriza a transferência por contato em furo alargado.
            ab = pi * db**2 / 4
            ft = 0.75 * ab * d["fu_rod"] / 1.35
            fv = 0.45 * ab * d["fu_rod"] / 1.35
            for rod in checks_rod:
                rod["nbr_interaction"] = (rod["tension"] / ft) ** 2 + (
                    rod["shear"] / fv
                ) ** 2
                rod["nbr_ft"], rod["nbr_fv"] = ft, fv
            high = max(checks_rod, key=lambda rod: rod["nbr_interaction"])
            add("Aço · interação NBR 6.3.3.4 · " + high["id"], high["nbr_interaction"])
        current = {
            "title": title,
            "key": "H" + str(i),
            "rods": checks_rod,
            "model": model,
            "mode": mode,
            "concrete": None,
        }
        current["bearing"] = []
        if via_rods and in_plane:
            contact = plate_bearing(
                b, rods, db, detail["df"], steel.fu, washer_side=washer
            )
            warnings.extend(contact["pending"])
            current["bearing"] = contact["checks"]
            if current["bearing"]:
                q = max(current["bearing"], key=lambda a: a["ratio"])
                add(
                    f"Furo · caso {i} · " + q["ids"][0] + " · " + q["governing"],
                    q["demand"] / 1000,
                    q["resistance"] / 1000,
                    "kN",
                )
        patterns.append(current)
        crit = max(checks_rod, key=lambda x: x["ratio"])
        add(f"Aço · caso {i} · {crit['id']}", crit["ratio"])
        try:
            c = anchor_concrete(b, rods, db, foundation, mode, tr, vr)
        except ValueError as exc:
            (issues if primary else warnings).append(
                "Ancoragem no concreto pendente. " + str(exc)
            )
        else:
            current["concrete"] = c
            warnings.extend(c["pending"])
            if c["checks"]:
                gov = max(c["checks"], key=lambda k: k["ratio"])
                add(
                    f"Concreto · caso {i} · " + gov["label"],
                    gov["demand"] / 1000,
                    gov["resistance"] / 1000,
                    "kN",
                )
            add(f"Interação aço/concreto · caso {i}", c["envelope"]["ratio"])
    weld = None
    limits = fillets(p, d)
    if d["weld"]:
        for a in limits:
            if not a["valid"]:
                issues.append(
                    f"{a['part']} com perna de {f(a['leg'])} mm fora da faixa adotada de {f(a['minimum'])} a {f(a['maximum'])} mm."
                )
        try:
            if (
                min(t["length"] for t in limits) <= 0
                or min(d["loss_f"], d["loss_w"]) < 0
            ):
                raise ValueError("Confira os comprimentos e descontos nos filetes.")
            if (
                p.d / 2 + d["leg_f"] > b.length / 2
                or p.tw / 2 + d["leg_w"] > b.width / 2
            ):
                raise ValueError("O filete ultrapassa a borda da placa.")
            if (
                x - washer / 2 < limits[0]["length"] / 2
                and y - washer / 2 < p.d / 2 + d["leg_f"]
            ):
                raise ValueError(
                    "Há interferência entre a arruela superior e o filete externo de mesa."
                )
            weld = column_weld(
                b,
                p,
                n,
                mx,
                my,
                vx,
                vy,
                limits[0]["effective"],
                limits[1]["effective"],
                d["loss_f"],
                d["loss_w"],
                washer,
                mz=mz,
            )
        except ValueError as exc:
            (issues if primary else warnings).append("Solda pendente. " + str(exc))
        else:
            s = max(weld["segments"], key=lambda x: x["ratio"])
            add("Solda · " + s["id"], s["max_stress_MPa"], s["design_MPa"], "MPa")
    else:
        warnings.append("Solda pilar–placa fora da verificação selecionada.")
    hardware, notes = {}, []
    for i, pat in enumerate(patterns, 1):
        hw = hardware_checks(b, p, d, detail, db, pat["rods"], weld if i == 1 else None)
        pat["hardware"] = hw["checks"]
        pat["free_arm"] = hw.get("free_arm")
        notes.extend(hw["notes"])
        issues.extend(hw["issues"])
        warnings.extend(hw["warnings"])
        for q in hw["checks"]:
            key = (q["id"], q["sd"], q["rd"], q["substitution"])
            if key not in hardware:
                hardware[key] = dict(q, cases=[])
            hardware[key]["cases"].append(str(i))
    main_count = len(checks)
    governing = {}
    for q in hardware.values():
        if q["id"] not in governing or governing[q["id"]]["ratio"] < q["ratio"]:
            governing[q["id"]] = q
    for q in governing.values():
        tag = (
            ""
            if len(q["cases"]) == len(patterns)
            else " · caso " + "/".join(q["cases"])
        )
        add(q["label"] + tag, q["sd"], q["rd"], q["unit"])
    critical = max(checks, key=lambda row: row[-1])
    status = (
        "LIMITE EXCEDIDO"
        if critical[-1] > 1
        else "REVISAR DETALHE" if issues else "VERIFICAÇÃO PARCIAL"
    )
    return {
        "inputs": d,
        "profile": p,
        "base": b,
        "detail": detail,
        "db": db,
        "result": r,
        "foundation": foundation,
        "vx": vx / 1000,
        "vy": vy / 1000,
        "mz": mz / 1e6,
        "primary": primary,
        "scope": MITC_SCOPE if primary else SCOPE,
        "references": MITC_REFS if primary else STANDARDS,
        "tr": tr,
        "vr": vr,
        "patterns": patterns,
        "flex": flex,
        "hardware": list(hardware.values()),
        "main_count": main_count,
        "hardware_notes": list(dict.fromkeys(notes)),
        "weld": weld,
        "limits": limits,
        "checks": checks,
        "critical": critical,
        "status": status,
        "warnings": list(dict.fromkeys(warnings)),
        "issues": list(dict.fromkeys(issues)),
    }


def _table(headers, rows, widths):
    return ("table", headers.split("|"), list(rows), widths)


def _pairs(rows):
    return _table("Parâmetro|Valor adotado", rows, [0.34, 0.66])


def _values(values, digits=2):
    return " / ".join(f(v, digits) for v in values)


def shear_balance(c):
    rods = c["patterns"][0]["rods"]
    return (
        rods[0]["polar_mm2"],
        sum(r["vx"] for r in rods) - 1000 * c["vx"],
        sum(r["vy"] for r in rods) - 1000 * c["vy"],
        sum(r["x"] * r["vy"] - r["y"] * r["vx"] for r in rods) - 1e6 * c["mz"],
    )


def _interaction(c):
    if c["primary"]:
        return "As quatro trações pertencem à mesma combinação. A referência rígida serve apenas para comparação."
    r = c["result"]
    if r["interaction"] is not None:
        x, y = r["capacities"]
        return f"DG1 4-69 · ({f(c['inputs']['mx'])}/{f(x / 1e6, 3)})² + ({f(c['inputs']['my'])}/{f(y / 1e6, 3)})² = {ratio(r['interaction'])}"
    return "DG1 4-69 sem aplicação ou sem resistência positiva nos dois eixos para a combinação."


def _summary(c, short):
    d, r, b, p, F = c["inputs"], c["result"], c["base"], c["profile"], c["foundation"]
    gov = c["critical"]
    projects = [
        (
            "ELU na face da placa",
            f"N = {f(d['n'])} kN   ·   Mx / My = {_values([d['mx'], d['my']])} kN·m",
        ),
        ("Cortante", f"Vx / Vy = {_values([c['vx'], c['vy']])} kN   ·   " + d["path"]),
        (
            "Perfil W",
            f"{p.name}   ·   d / bf / tw / tf = {_values([p.d, p.bf, p.tw, p.tf])} mm",
        ),
        (
            "Placa B × L × t",
            f"{f(b.width)} × {f(b.length)} × {f(b.plate_t)} mm   ·   {d['steel']}   ·   fy = {f(b.fy, 0)} MPa",
        ),
        (
            "Hastes e aço",
            f"4 × {d['db']}   ·   At = {f(d['at'])} mm²   ·   fy / fu = {_values([d['fy_rod'], d['fu_rod']], 0)} MPa",
        ),
        (
            "Concreto e graute",
            f"f′c = {f(b.fc)} MPa   ·   graute = {f(b.grout_fc)} MPa   ·   A₂/A₁ = {f(b.support_area_ratio)}",
        ),
        (
            "Bloco B × L × H",
            f"{f(b.width + sum(F.margins[0::2]), 1)} × {f(b.length + sum(F.margins[1::2]), 1)} × {f(F.depth, 1)} mm   ·   hef = {f(F.embedment, 1)} mm",
        ),
    ]
    if c["primary"]:
        projects.insert(
            2,
            (
                "Torção no plano",
                f"Mz = {f(d['mz'], 3)} kN·m   ·   positivo anti-horário",
            ),
        )
    if d["weld"]:
        projects.append(
            (
                "Filetes nas mesas e alma",
                f"z = {_values([d['leg_f'], d['leg_w']])} mm   ·   desconto por ponta = {_values([d['loss_f'], d['loss_w']])} mm",
            )
        )
    critical = f"{c['status']}   ·   {gov[0]}   ·   η = {ratio(gov[-1])}"
    front = [
        (
            "title",
            TITLE
            + (" · R04   /   " if c["primary"] else " · R03   /   ")
            + ("Resumida" if short else "Detalhada"),
        ),
        ("p", d["project"]),
        ("h", critical),
        (
            "p",
            r["method"]
            + f"   ·   C = {f(r['concrete'][0] / 1000)} kN   ·   A = {f(r['area'] / 100)} cm²   ·   qmáx = {f(r['qmax'], 3)} MPa",
        ),
        (
            "p",
            "N positivo comprime. Mx atua no eixo forte e My no eixo fraco. As ações informadas já são de cálculo.",
        ),
        _pairs(projects),
        ("image",),
        (
            "p",
            "Modelo principal com contato em azul e hastes tracionadas em laranja. Porcas de nivelamento e de ancoragem no corte.",
        ),
        ("p", c["scope"]),
    ]
    rows = [
        (name, f(sd, 3), f(rd, 3), u, ratio(ix)) for name, sd, rd, u, ix in c["checks"]
    ]
    n_main = c["main_count"]
    # Organize by engineering topic, independent of PDF vs. Word font metrics.
    left, right = rows[:n_main], rows[n_main:]
    widths = [0.48, 0.135, 0.135, 0.125, 0.125]
    columns = "Verificação|Sd|Rd|Un.|Índice"

    page = [
        ("title", "Índices por componente"),
        (
            "p",
            "O limite é 1,000. As comparações usam valores sem arredondamento. Nas linhas sem unidade, a coluna Sd mostra o índice calculado.",
        ),
        _table(columns, left, widths),
        ("p", _interaction(c)),
        (
            "p",
            "   ·   ".join(
                f"Caso {i} — {v['title']}" for i, v in enumerate(c["patterns"], 1)
            ),
        ),
    ]
    if any(
        a.get("concrete") and a["concrete"].get("pryout", {}).get("oblique")
        for a in c["patterns"]
    ):
        page.append(("p", OBLIQUE))
    page.append(("p", flex_summary(c)))
    details = [
        ("title", "Montagem, hastes e metal-base"),
        ("p", HARDWARE),
        (
            "p",
            "A tabela mostra o maior índice por verificação. A flexão da arruela solta é uma avaliação complementar do detalhe.",
        ),
        _table(columns, right, widths),
    ]
    pages = [front, page, details]
    page = details
    if len(right) + 1.65 * len(c["issues"] + c["warnings"]) > 33:
        page = [("title", "Condições de aplicação")]
        pages.append(page)
    if c["issues"] or c["warnings"]:
        page.append(("h", "Pontos para revisão"))
        page.extend(("p", w) for w in c["issues"] + c["warnings"])
    page.append(("p", c["references"]))
    return pages


def _plate(c):
    d, r, b = c["inputs"], c["result"], c["base"]
    t = r["tensions"]
    C = r["concrete"]
    F = c["foundation"]
    rows = [
        (a["id"], f(a["x"]), f(a["y"]), f(a["tension"] / 1000, 3), ratio(a["beta_n"]))
        for a in c["patterns"][0]["rods"]
    ]
    page = [
        ("title", "Contato e equilíbrio da placa"),
        ("h", r["method"]),
        (
            "p",
            "Sistema em planta com origem no centro da placa, x paralelo às mesas e y paralelo à alma. A pressão q atua para cima e as trações Tᵢ das hastes agem para baixo.",
        ),
        ("eq", "u = 2y/L     v = −2x/B     q = q₀ + q₁u + q₂v  na área comprimida"),
        ("eq", f"q₀ / q₁ / q₂ = {_values(r['pressure'], 5)} MPa"),
        ("eq", "qRd = 0,65 min[fgr, 0,85 f′c min(2, √(A₂/A₁))]"),
        (
            "eq",
            f"qRd = 0,65 × {f(b.nominal_bearing, 3)} = {f(0.65 * b.nominal_bearing, 3)} MPa",
        ),
    ]
    if r["method"].startswith("Hassan"):
        page.extend(
            [
                (
                    "p",
                    "Bloco de contato uniforme. Onde as hastes são tracionadas, a tração varia com a distância ao eixo instantâneo adotado. A pressão calibrada difere da resistência de apoio LRFD.",
                ),
                (
                    "eq",
                    "I = (N + 6|Mx|/L + 6|My|/B)/(B L f′c)     qlim = (0,3084 I + 0,0225) qRd/0,65",
                ),
                (
                    "eq",
                    f"I = {f((d['n'] * 1000 + 6e6 * (abs(d['mx']) / b.length + abs(d['my']) / b.width)) / (b.width * b.length * b.fc), 5)}     qlim = {f(r['limit'], 4)} MPa     q adotada = {f(r['qmax'], 4)} MPa",
                ),
            ]
        )
        if d["check_plastic"]:
            page.append(
                (
                    "eq",
                    f"|Mx|/Mpx + |My|/Mpy = {f(abs(d['mx']))}/{f(d['mpx'])} + {f(abs(d['my']))}/{f(d['mpy'])} = {f(abs(d['mx']) / d['mpx'] + abs(d['my']) / d['mpy'], 4)}",
                )
            )
    if r["method"].endswith("elástica"):
        page.extend(
            [
                (
                    "p",
                    "Modelo complementar de placa rígida com apoio unilateral, sem protensão. O apoio reage apenas à compressão e a haste apenas à tração.",
                ),
                ("eq", "q = kc max(w, 0)     Tᵢ = ka max(−wᵢ, 0)     ka = E At / Leq"),
            ]
        )
    page.extend(
        [
            (
                "eq",
                f"ka = 200 000 × {f(d['at'])}/{f(d['le'])} = {f(b.ka)} N/mm     kc = {f(b.kc, 3)} N/mm³",
            ),
            ("h", "Ações simultâneas nas hastes"),
            _table(
                "Haste|x (mm)|y (mm)|T (kN)|T/Rd", rows, [0.16, 0.2, 0.2, 0.24, 0.2]
            ),
            (
                "eq",
                "N = ∫ q dA − Σ Tᵢ     Mx = ∫ yq dA − Σ yᵢTᵢ     My = −∫ xq dA + Σ xᵢTᵢ",
            ),
            (
                "eq",
                f"N = {f(C[0] / 1000, 4)} − {f(sum(t) / 1000, 4)} = {f(d['n'], 4)} kN",
            ),
            (
                "eq",
                f"Mx = {f(C[1] * b.length / 2e6, 4)} − ({f(sum(a['y'] * a['tension'] for a in c['patterns'][0]['rods']) / 1e6, 4)}) = {f(d['mx'], 4)} kN·m",
            ),
            (
                "eq",
                f"My = {f(C[2] * b.width / 2e6, 4)} + ({f(sum(a['x'] * a['tension'] for a in c['patterns'][0]['rods']) / 1e6, 4)}) = {f(d['my'], 4)} kN·m",
            ),
            (
                "p",
                "Resíduos em N, Mx e My de "
                + " / ".join(f"{v:.3e}".replace(".", ",") for v in r["residual"])
                + " em N e N·mm.",
            ),
            ("h", "Apoio e ancoragem"),
            (
                "p",
                "Concreto normal fissurado, sem crédito por armadura. Barra moldada com porca sextavada pesada em concreto íntegro. Embutimento medido até a face superior da porca enterrada.",
            ),
            (
                "p",
                "Bordas livres do bloco em −x / −y / +x / +y a partir da placa de "
                + _values(F.margins, 1)
                + " mm. "
                + f"Graute de {f(F.grout, 1)} mm.",
            ),
        ]
    )
    cuts = [
        ("title", "Flexão da placa"),
        ("h", "Cortes na seção bruta"),
        (
            "p",
            "Integração das reações externas além do corte, com braços medidos até a linha de referência. A largura transversal completa é indicada por b.",
        ),
        ("eq", "MSd = ∫ q a dA − Σ Tᵢ aᵢ     MRd = 0,90 fy b t²/4"),
        _table(
            "Lado|M (kN·m)|Rd (kN·m)|Índice",
            [
                (direction(a, s), f(m / 1e6, 4), f(cap / 1e6, 4), ratio(abs(m) / cap))
                for a, s, m, cap in r["sections"]
            ],
            [0.16, 0.30, 0.30, 0.24],
        ),
    ]
    if r.get("compression_strips"):
        cuts.extend(
            [
                ("h", "Faixas de pressão"),
                (
                    "p",
                    "Faixa de largura unitária em cada balanço, na posição de maior momento por contato. Os momentos abaixo estão em kN·m/m.",
                ),
                (
                    "eq",
                    "m = (L − 0,95d)/2     n = (B − 0,80bf)/2     t necessário = √(4 MSd/(0,90 fy))",
                ),
                _table(
                    "Lado|Balanço (mm)|MSd|MRd|t nec. (mm)|Índice",
                    [
                        (
                            direction(a["axis"], a["side"]),
                            f(a["projection"]),
                            f(a["peak_moment"] / 1000, 3),
                            f(a["capacity"] / 1000, 3),
                            f(a["required_t"]),
                            ratio(a["ratio"]),
                        )
                        for a in r["compression_strips"]
                    ],
                    [0.1, 0.21, 0.17, 0.17, 0.20, 0.15],
                ),
            ]
        )
    if r["strip"] and max(t) > 0:
        w, a, rd = r["strip"]
        cuts.extend(
            [
                ("h", "Faixa por haste em tração"),
                (
                    "p",
                    "Dispersão a 45° até a mesa, limitada à largura tributária de meia mesa.",
                ),
                (
                    "eq",
                    f"TRd = 0,90 fy b ef t²/(4a) = 0,90 × {f(b.fy, 1)} × {f(w)} × {f(b.plate_t)}² / (4 × {f(a)})",
                ),
                (
                    "eq",
                    f"TRd = {f(rd / 1000, 3)} kN     Tmáx/TRd = {ratio(max(t) / rd)}",
                ),
            ]
        )
    if r["interaction"] is not None:
        cuts.extend(
            [
                ("h", "Interação das resistências uniaxiais parciais"),
                (
                    "p",
                    "Mesmo esforço normal para os dois eixos. As capacidades parciais incluem apoio, flexão da placa e limite de tração das hastes. A equação global requer todos os modos resistentes.",
                ),
                ("eq", "η = (Mx/MRx)² + (My/MRy)² ≤ 1"),
                ("eq", _interaction(c)),
            ]
        )
    uni = r.get("dg1_uniaxial")
    if uni:
        cuts.extend(
            [("h", uni["ref"] + " · " + uni["case"]), ("p", uniaxial_text(uni))]
        )
    return [page, cuts]


def uniaxial_text(v):
    return (
        f"Bloco de {f(v['depth'])} mm a {f(v['pressure'], 3)} MPa. Contato de {f(v['contact'] / 1000)} kN, "
        f"tração máxima por haste de {f(v['rod_max'] / 1000)} kN e espessura requerida de {f(v['required_t'])} mm."
    )


def washer_text(q):
    return (
        f"Arruela solta centrada na haste, paralela à placa. Para o deslocamento radial de {f(q['shift'], 3)} mm, "
        f"a cobertura mínima do furo é {f(q['washer_cover'], 3)} mm e a folga até a borda é {f(q['washer_edge'], 3)} mm. "
        "Valores negativos indicam falta de cobertura ou avanço além da borda. Conferir tolerâncias de montagem."
    )


def _bearing(c):
    if not c["patterns"][0]["bearing"]:
        return []
    b, d = c["base"], c["inputs"]
    page = [
        ("title", "Contato nas paredes dos furos"),
        (
            "p",
            "Estimativa por analogia com a ABNT NBR 8800, 6.3.3.3(a). A reação da haste na placa é oposta ao corte aplicado. O comprimento livre ℓf é medido do furo à borda ou ao furo vizinho nessa direção.",
        ),
        (
            "p",
            "A arruela solta não recebe parcela do cortante no modelo. A mobilização simultânea dos contatos e a transferência do corte com furos alargados precisam de justificativa própria.",
        ),
        (
            "eq",
            f"db = {f(c['db'])} mm     df = {f(c['detail']['df'])} mm     t = {f(b.plate_t)} mm     fu = {f(PLATES[d['steel']].fu)} MPa",
        ),
        ("eq", "Fc,Rd = min(2,4 db t fu, 1,2 ℓf t fu)/1,35"),
        (
            "p",
            "Esmagamento e rasgamento são os dois limites de resistência em kN. O índice divide o cortante resultante por haste pelo menor desses limites.",
        ),
    ]
    for i, pat in enumerate(c["patterns"], 1):
        if pat["model"] != "Principal":
            continue  # Same shear, hole and edge distances.
        page.extend(
            [
                ("h", f"Caso {i} · " + pat["title"]),
                _table(
                    "Haste|Até|ℓf (mm)|V (kN)|Esmagam.|Rasgam.|Índice",
                    [
                        (
                            q["ids"][0],
                            q["limit"],
                            f(q["lf"]),
                            f(q["demand"] / 1000),
                            f(q["bearing_rd"] / 1000),
                            f(q["tearout_rd"] / 1000),
                            ratio(q["ratio"]),
                        )
                        for q in pat["bearing"]
                    ],
                    [0.1, 0.18, 0.14, 0.13, 0.16, 0.16, 0.13],
                ),
            ]
        )
    page.extend(
        [
            ("h", "Arruela na posição de contato"),
            ("p", washer_text(c["patterns"][0]["bearing"][0])),
        ]
    )
    return [page]


def _anchors(c, i, pat):
    d = c["inputs"]
    con = pat["concrete"]
    page = [
        ("title", f"Caso {i} · " + pat["title"]),
        ("h", "Resistência do aço por haste"),
        (
            "p",
            "Rosca no plano de corte, haste sem qualificação de ductilidade e graute. A resistência de tração é limitada ainda pelo valor de cálculo informado.",
        ),
        (
            "eq",
            f"fy = {f(d['fy_rod'])} MPa     fu = {f(d['fu_rod'])} MPa     At = {f(d['at'])} mm²",
        ),
        ("eq", "futa = min(fu, 1,9 fy, 125 ksi)     TRd = min(Tdecl, 0,65 At futa)"),
        ("eq", f"Tdecl = {f(d['rd'])} kN     TRd = {f(c['tr'] / 1000, 3)} kN"),
        ("eq", f"VRd = 0,60 × 0,80 × 0,60 At futa = {f(c['vr'] / 1000, 3)} kN"),
        (
            "p",
            "A interação considera o maior entre βN = T/TRd, βV = V/VRd e, quando ambos excedem 0,20, a razão (βN + βV)/1,20.",
        ),
        _table(
            "Haste|T (kN)|Vx (kN)|Vy (kN)|V (kN)|βN|βV|Índice",
            [
                (
                    a["id"],
                    f(a["tension"] / 1000),
                    f(a["vx"] / 1000),
                    f(a["vy"] / 1000),
                    f(a["shear"] / 1000),
                    ratio(a["beta_n"]),
                    ratio(a["beta_v"]),
                    ratio(a["ratio"]),
                )
                for a in pat["rods"]
            ],
            [0.11, 0.13, 0.13, 0.13, 0.13, 0.12, 0.12, 0.13],
        ),
    ]
    if not con:
        page.append(
            ("p", "Ancoragem no concreto pendente. Consultar as condições do resumo.")
        )
        return [page]
    e = con["envelope"]
    page.extend(
        [
            ("h", "Interação parcial entre modos de aço e de concreto"),
            (
                "eq",
                f"βN = {f(e['beta_N'], 4)}     βV = {f(e['beta_V'], 4)}     η = {ratio(e['ratio'])}",
            ),
            (
                "p",
                "Envoltória dos índices de cada modo com seu grupo correspondente, para a mesma combinação de ações. As hipóteses de distribuição são alternativas.",
            ),
        ]
    )
    entries = con["checks"]
    if not entries:
        page.append(
            ("p", "Nenhuma solicitação de tração ou corte no concreto nesta hipótese.")
        )
        return [page]
    page.append(("h", "Concreto · conferências críticas"))
    groups = {}
    for q in entries:
        key = q["method"].split(" · ")[0]
        if key not in groups or q["ratio"] > groups[key]["ratio"]:
            groups[key] = q

    def details(group):
        return _table(
            "Modo|Hastes|Sd (kN)|Rd (kN)|Índice",
            [
                (
                    a["label"],
                    ", ".join(a["ids"]),
                    f(a["demand"] / 1000, 3),
                    f(a["resistance"] / 1000, 3),
                    ratio(a["ratio"]),
                )
                for a in group
            ],
            [0.36, 0.22, 0.14, 0.14, 0.14],
        )

    page.append(details(groups.values()))
    page.append(
        ("p", "Referências dos modos calculados conforme " + ", ".join(groups) + ".")
    )
    pages = [page]
    if len(entries) > len(groups):
        # Balance the final pages as well, including multi-anchor cases.
        n_pages = (len(entries) + 25) // 26
        chunk = (len(entries) + n_pages - 1) // n_pages
        for offset in range(0, len(entries), chunk):
            pages.append(
                [
                    ("title", f"Caso {i} · seções no concreto"),
                    (
                        "p",
                        pat["title"]
                        + ". Os grupos e hastes são verificados individualmente. Suas capacidades não se somam.",
                    ),
                    details(entries[offset : offset + chunk]),
                ]
            )
    po = con.get("pryout", {})
    if po.get("oblique"):
        rows = po["checks"]
        pages.append(
            [
                ("title", f"Caso {i} · pryout oblíquo"),
                ("p", OBLIQUE),
                (
                    "p",
                    "Para projeções conectadas, usa-se a união das áreas cortada pelas faces livres do concreto. A excentricidade é medida até a interseção das linhas de ação das componentes. Ver ACI 318-19, 17.7.3 e 17.6.2.",
                ),
                ("eq", "VSd = √[(ΣVx)² + (ΣVy)²]     VRd = 0,70 kcp Ncp"),
                ("eq", "Ncp = (A/A₀) ψec ψed Nb     A₀ = 9 hcalc²"),
                _table(
                    "Hastes|hcalc (mm)|A/A₀|ψec|ψed|Ncp (kN)|kcp",
                    [
                        (
                            ", ".join(x["ids"]),
                            f(x["hcalc"]),
                            f(x["area"] / x["area0"], 4),
                            f(x["psi_ec"], 4),
                            f(x["psi_ed"], 4),
                            f(x["ncp"] / 1000, 3),
                            f(x["kcp"], 1),
                        )
                        for x in rows
                    ],
                    [0.22, 0.17, 0.12, 0.11, 0.11, 0.17, 0.10],
                ),
                ("h", "Componentes simultâneas e excentricidades"),
                _table(
                    "Hastes|Vx (kN)|Vy (kN)|ex (mm)|ey (mm)|Índice",
                    [
                        (
                            ", ".join(x["ids"]),
                            f(x["vx"] / 1000),
                            f(x["vy"] / 1000),
                            f(x["ex"]),
                            f(x["ey"]),
                            ratio(x["ratio"]),
                        )
                        for x in rows
                    ],
                    [0.22, 0.16, 0.16, 0.16, 0.16, 0.14],
                ),
            ]
        )
    return pages


def _welds(c):
    w = c["weld"]
    if not c["inputs"]["weld"]:
        return []
    page = [
        ("title", "Soldas entre pilar e placa"),
        (
            "p",
            "Dois filetes externos nas mesas e dois filetes nas faces da alma. Perna nominal z, comprimento útil L e perna de cálculo zc. Filetes contínuos sem reforço de borda.",
        ),
        ("eq", "zc = min(z, L/4)     a = zc/√2"),
        (
            "p",
            "A perna mínima deriva da peça mais fina. No detalhe convencional adota-se como limite de borda a espessura da peça até a transição de 6,3 mm e, a partir dela, essa espessura menos 1,5 mm. Para L inferior a 40 mm a limitação de cálculo continua aplicada. ABNT NBR 8800, 6.2.6.2.1 a 6.2.6.2.3.",
        ),
        _table(
            "Trecho|L (mm)|z (mm)|z mín.|z máx.|zc (mm)",
            [
                (
                    q["part"],
                    f(q["length"]),
                    f(q["leg"]),
                    f(q["minimum"]),
                    f(q["maximum"]),
                    f(q["effective"]) if q["length"] > 0 else "—",
                )
                for q in c["limits"]
            ],
            [0.20, 0.16, 0.16, 0.16, 0.16, 0.16],
        ),
    ]
    if w:
        ix, iy = w["inertia_tensor_mm4"][0][0], w["inertia_tensor_mm4"][1][1]
        s = w["critical_point"]
        page.extend(
            [
                ("h", "Grupo elástico e tensões de garganta"),
                (
                    "p",
                    "Ações integrais, inclusive compressão. Rigidez proporcional à área de garganta. Não há aumento direcional nem crédito por penetração adicional.",
                ),
                (
                    "eq",
                    f"Aw = Σ aL = {f(w['area_mm2'])} mm²     Ix / Iy = {_values([ix, iy], 1)} mm⁴",
                ),
                ("eq", "σz = −N/Aw − Mx y/Ix + My x/Iy"),
                ("eq", f"Jw = Ix + Iy = {f(ix+iy,1)} mm⁴"),
                ("eq", "τx = Vx/Aw − Mz y/Jw     τy = Vy/Aw + Mz x/Jw"),
                (
                    "eq",
                    "σeq = √(σz² + τx² + τy²)     Rd = 0,60 × 485/1,35 = 215,56 MPa",
                ),
                _table(
                    "Segmento|L (mm)|a (mm)|σeq (MPa)|Índice",
                    [
                        (
                            a["id"],
                            f(a["length_mm"]),
                            f(a["throat_mm"]),
                            f(a["max_stress_MPa"]),
                            ratio(a["ratio"]),
                        )
                        for a in w["segments"]
                    ],
                    [0.27, 0.17, 0.17, 0.22, 0.17],
                ),
                (
                    "p",
                    f"Ponto crítico em {s['segment']} com x / y = {_values(s['point_mm'][:2])} mm. Resistência do metal da solda E70 conforme Tabela 9 da ABNT NBR 8800.",
                ),
                (
                    "eq",
                    f"σeq = √[({_values([s['sz_MPa']])})² + ({f(s['sx_MPa'])})² + ({f(s['sy_MPa'])})²] = {f(s['resultant_MPa'])} MPa",
                ),
            ]
        )
    else:
        page.append(
            (
                "p",
                "Grupo não calculado. Consultar as pendências de montagem e de comprimento.",
            )
        )
    return [page]


def reports(case, short, picture=None):
    pages = _summary(case, short)
    if case["primary"]:
        pages += _primary_pages(case, short)
    if not short:
        if not case["primary"]:
            pages += _plate(case)
        if case["flex"] and not case["primary"]:
            pages.append(_flex_details(case))
        pages += _bearing(case)
        for i, pat in enumerate(case["patterns"], 1):
            pages += _anchors(case, i, pat)
        pages += _hardware_details(case)
        pages += _welds(case)
    png = picture if picture is not None else image(case)
    kw = {"content": pages, "title": TITLE, "image_width": 158}
    return word(case, short, png, **kw), pdf(case, short, png, **kw)


def flex_summary(c):
    u = c["flex"]
    if c["primary"] and not u:
        return "N = Mx = My = 0. Sem pressão ou tração no modelo normal. As ações no plano são tratadas separadamente."
    if not c["primary"] and not c["inputs"]["flexible"]:
        return "Placa flexível desativada. A redistribuição das trações pela flexão da placa não foi avaliada."
    if not u:
        return "Placa flexível sem resultado para esta combinação. Consultar as condições de aplicação."
    level = (
        "forças e picos estáveis entre malhas"
        if u["local_converged"]
        else (
            "somente forças estáveis entre malhas"
            if u["converged"]
            else "forças sem convergência"
        )
    )
    return (
        f"Placa flexível · {level}. Maior tração de {f(max(u['tensions']) / 1000, 3)} kN "
        f"e maior acréscimo de {f(max(u['extra_tensions']) / 1000, 3)} kN em relação à referência elástica rígida. "
        f"Variação de forças / pressão / tensão = {_values([u[k] * 100 for k in ('mesh_delta', 'pressure_delta', 'stress_delta')])} %."
    )


def flex_rows(c):
    u = c["flex"]
    if c["primary"]:
        return [
            (a["id"], f(rigid / 1000, 3), f(t / 1000, 3), f((t - rigid) / 1000, 3))
            for a, rigid, t in zip(
                c["patterns"][0]["rods"], u["rigid_tensions"], u["tensions"]
            )
        ]
    return [
        (a["id"], *(f(float(v) / 1000, 3) for v in values))
        for a, *values in zip(
            c["patterns"][0]["rods"],
            c["result"]["tensions"],
            u["rigid_tensions"],
            u["tensions"],
            u["extra_tensions"],
        )
    ]


def flex_results(c):
    u, b = c["flex"], c["base"]
    mesh = lambda k: " × ".join(str(i) for i in u[k])
    dn, dx, dy = u["residual"]
    return [
        (
            "Malhas e elementos",
            f"{mesh('previous_mesh')} para {mesh('mesh')} · {u['cells']} elementos na malha final",
        ),
        ("Rigidezes", f"ka = {f(b.ka)} N/mm   ·   kc = {f(b.kc)} N/mm³"),
        (
            "Placa líquida / contato",
            f"{f(u['plate_area'] / 100)} / {f(u['area'] / 100)} cm²   ·   C = {f(u['contact'] / 1000, 3)} kN",
        ),
        (
            "Pressão / referência",
            f"{f(u['qmax'], 3)} / {f(0.65 * b.nominal_bearing, 3)} MPa",
        ),
        (
            "Tensão / referência",
            f"{f(u['sigma_vm'])} / {f(u['stress_rd'])} MPa   ·   x / y = {_values(u['critical'][:2])} mm",
        ),
        (
            "Deslocamento / giro",
            f"{f(u['deflection'], 4)} mm em relação ao pilar   ·   {f(u['slope'], 5)} rad",
        ),
        (
            "Resíduos N / Mx / My",
            f"{dn / 1000:.3g} kN   ·   {dx / 1e6:.3g} / {dy / 1e6:.3g} kN·m",
        ),
    ]


FLEX_METHOD = (
    "Modelo elástico de placa de Mindlin com elementos MITC4, seção do pilar rígida, furos, "
    "apoio em compressão e hastes em tração sob as arruelas. A referência rígida mantém os furos e as rigidezes. "
    "O acréscimo positivo inclui redistribuição e possível efeito de alavanca. "
    "Cada vetor de trações é verificado em conjunto, sem combinar máximos de hastes de modelos diferentes."
)
FLEX_LIMITS = (
    "Critérios numéricos adotados entre malhas de 3% para forças, 5% para pressão e 10% para tensão. "
    "O pico junto ao contorno rígido do pilar pode ser singular. A comparação elástica serve para localizar "
    "pontos críticos e não representa uma verificação plástica nem uma prescrição do DG1."
)


def _flex_details(c):
    u = c["flex"]
    return [
        ("title", "Placa flexível · análise complementar"),
        ("p", flex_summary(c)),
        ("p", FLEX_METHOD),
        ("h", "Trações por haste em kN"),
        _table(
            "Haste|Principal|Rígida elástica|Flexível|Acréscimo",
            flex_rows(c),
            [0.13, 0.2, 0.25, 0.2, 0.22],
        ),
        ("eq", "ΔTᵢ = máx(0, Tᵢ,flexível − Tᵢ,rígida)"),
        (
            "p",
            "Os índices de placa por faixas e cortes usam o modelo principal. Os casos flexíveis de hastes e concreto só entram nos índices quando as forças convergem.",
        ),
        ("h", "Contato, tensão de flexão e equilíbrio"),
        _pairs(flex_results(c)),
        ("eq", f"mxx / myy / mxy = {_values(u['critical'][2:], 3)} N·mm/mm"),
        ("eq", "σVM = (6/t²) √(mxx² + myy² − mxx myy + 3 mxy²)"),
        ("eq", f"σVM = {f(u['sigma_vm'])} MPa     fy / 1,10 = {f(u['stress_rd'])} MPa"),
        ("p", FLEX_LIMITS),
    ]


def _hardware_details(c):
    content = [("title", "Detalhes das hastes e metal-base"), ("p", HARDWARE)]
    content.extend(("p", note) for note in c["hardware_notes"])
    content.append(
        (
            "p",
            "Casos com solicitações e resistências idênticas aparecem juntos. O resumo apresenta o maior índice de cada verificação.",
        )
    )

    pages = [content]
    rest = max(len(c["hardware"]) - 4, 0)
    sections = max(1, (rest + 5) // 6)
    count = max(1, (rest + sections - 1) // sections)
    for i, q in enumerate(c["hardware"]):
        if i >= 4 and (i - 4) % count == 0:
            pages.append([("title", "Detalhes · equações e substituições")])
        pages[-1].extend(
            [
                ("h", q["label"] + " · caso " + "/".join(q["cases"])),
                ("p", q["reference"]),
                ("eq", q["equation"]),
                ("eq", q["substitution"]),
                (
                    "p",
                    f"Sd = {f(q['sd'], 3)} {q['unit']}   ·   Rd = {f(q['rd'], 3)} {q['unit']}   ·   η = {ratio(q['ratio'])}",
                ),
            ]
        )
    return pages


def _primary_pages(c, short):
    """Trações e componentes de corte da mesma hipótese em ambas as memórias."""
    u, b = c["flex"], c["base"]
    d, pat = c["inputs"], c["patterns"][0]
    rods = pat["rods"]
    pages = []
    page = [("title", "Esforços simultâneos por chumbador")]
    if u:
        page.append(("image", contact_map(c)))
    page.extend(
        [
            (
                "p",
                "Coordenadas dos eixos das hastes em relação ao centro da placa. Vx e Vy incluem a torção. O índice usa o ACI e o teto de tração informado. O controle da NBR aparece no quadro de índices.",
            ),
            _table(
                "Haste|x (mm)|y (mm)|T (kN)|Vx (kN)|Vy (kN)|V (kN)|Índice",
                [
                    (
                        r["id"],
                        f(r["x"]),
                        f(r["y"]),
                        *(f(r[k] / 1000, 3) for k in ("tension", "vx", "vy", "shear")),
                        ratio(r["ratio"]),
                    )
                    for r in rods
                ],
                [0.1, 0.12, 0.12, 0.13, 0.13, 0.13, 0.13, 0.14],
            ),
            (
                "p",
                f"Resistências individuais à tração e ao corte de {f(c['tr']/1000,3)} e {f(c['vr']/1000,3)} kN. "
                f"Graute de {f(d['h_grout'])} mm. Furo de {f(c['detail']['df'])} mm. "
                f"Arruela solta de lado {f(c['detail']['washer_side'])} mm e espessura {f(c['detail']['washer_t'])} mm.",
            ),
        ]
    )
    through = d["path"] == PATHS[2]
    if through:
        j, rx, ry, rm = shear_balance(c)
        page.append(
            (
                "p",
                f"Contato imediato nas quatro hastes. J = Σ(x² + y²) = {f(j,1)} mm². "
                f"Resíduos em Vx, Vy e Mz de {rx/1000:.2g} kN, {ry/1000:.2g} kN e {rm/1e6:.2g} kN·m.",
            )
        )
    elif c["vx"] or c["vy"]:
        page.append(
            (
                "p",
                "Corte transferido por outro dispositivo. Verificar esse caminho à parte. Os filetes recebem o corte integral.",
            )
        )
    if pat.get("free_arm"):
        q = pat["free_arm"]
        page.append(
            (
                "p",
                f"Sem apoio lateral do graute, o braço alternativo é {f(q['arm_mm'])} mm. "
                f"Maior índice de {ratio(q['critical']['ratio'])} em {q['critical']['id']}. "
                "Esta comparação é independente da verificação principal.",
            )
        )
    pages.append(page)
    if short:
        return pages
    if u:
        pages.append(
            [
                ("title", "Equilíbrio e flexão da placa perfurada"),
                ("p", FLEX_METHOD),
                ("eq", "Cⱼ = kc Aⱼ máx(wⱼ, 0)     Tᵢ = ka máx(−w̄ᵢ, 0)"),
                (
                    "eq",
                    f"ka = E At/Le = 200000 × {f(d['at'],3)}/{f(d['le'])} = {f(b.ka)} N/mm",
                ),
                (
                    "p",
                    "w é positivo para baixo. A média sob cada arruela usa a área de contato geométrica com a placa, descontando o furo. Não somar nova força de alavanca.",
                ),
                (
                    "eq",
                    f"N = C − ΣT = {f(u['contact']/1000,3)} − {f(sum(u['tensions'])/1000,3)} = {f(d['n'],3)} kN",
                ),
                (
                    "eq",
                    "Mx = Σ yR     My = −Σ xR     R positivo no apoio e negativo nas hastes",
                ),
                _table(
                    "Haste|Rígida (kN)|MITC4 (kN)|Diferença (kN)",
                    flex_rows(c),
                    [0.16, 0.26, 0.26, 0.32],
                ),
                _pairs(flex_results(c)),
                ("p", FLEX_LIMITS),
                (
                    "p",
                    "Para as forças, controlam-se as quatro trações na escala da maior, a sua soma e o contato total. O denominador mínimo é o maior entre 1 N e 1% da maior resultante de apoio ou tração.",
                ),
            ]
        )
        page = [
            ("title", "Seções da placa e transferência de corte"),
            (
                "p",
                "As forças nodais do apoio e das arruelas nos balanços são integradas no contorno externo do W. A largura líquida desconta as cordas dos furos interceptados. O momento médio por seção é uma verificação complementar à tensão local.",
            ),
            ("eq", "M = Σ Rⱼ aⱼ     MRd = (fy/1,10) bₗ t²/6"),
            _table(
                "Face|M (kN·m)|MRd (kN·m)|Índice",
                [
                    (
                        direction(axis, side),
                        f(m / 1e6, 3),
                        f(cap / 1e6, 3),
                        ratio(abs(m) / cap),
                    )
                    for axis, side, m, cap in u["sections"]
                ],
                [0.17, 0.29, 0.30, 0.24],
            ),
            ("eq", f"mxx / myy / mxy = {_values(u['critical'][2:], 3)} N·mm/mm"),
            ("eq", "σVM = (6/t²) √(mxx² + myy² − mxx myy + 3 mxy²)"),
            (
                "eq",
                f"σVM = {f(u['sigma_vm'])} MPa     fy / 1,10 = {f(u['stress_rd'])} MPa",
            ),
            (
                "p",
                "Esta tensão considera flexão e torção de placa. As forças no plano são verificadas por componente. A análise não combina tensões de membrana com flexão local no mesmo ponto.",
            ),
        ]
    else:
        page = [("title", "Transferência das forças no plano")]
    if through:
        page += [
            ("h", "Corte direto e contribuição da torção"),
            (
                "p",
                "Quatro hastes com a mesma rigidez ao corte, sem folga inicial no cálculo e sem atrito. O apoio por contato no furo real e a resistência do concreto exigem conferência do detalhe.",
            ),
            ("eq", "Vxi = Vx/4 − Mz yi/J     Vyi = Vy/4 + Mz xi/J"),
            (
                "eq",
                f"Vx/4 = {f(c['vx']/4,3)} kN     Vy/4 = {f(c['vy']/4,3)} kN     Mz = {f(c['mz']*1000,3)} kN·mm",
            ),
            _table(
                "Haste|Vx torção (kN)|Vy torção (kN)|V total (kN)",
                [
                    (
                        r["id"],
                        f(r["vx_torsion"] / 1000, 3),
                        f(r["vy_torsion"] / 1000, 3),
                        f(r["shear"] / 1000, 3),
                    )
                    for r in rods
                ],
                [0.15, 0.30, 0.30, 0.25],
            ),
        ]
    else:
        page.append(("p", d["path"] + ". Sem parcela de corte nas hastes."))
    if u or through or c["vx"] or c["vy"]:
        page += [
            ("h", "Tração e corte no aço · ABNT NBR 8800, 6.3.3.4"),
            (
                "p",
                "Comparação por analogia com a barra rosqueada. Usa-se a área bruta e a rosca no plano de corte. A flexão da haste e os limites do detalhe são conferidos à parte.",
            ),
            (
                "eq",
                f"Ft,Rd = 0,75 Ab fu/1,35 = {f(rods[0]['nbr_ft']/1000,3)} kN     Fv,Rd = 0,45 Ab fu/1,35 = {f(rods[0]['nbr_fv']/1000,3)} kN",
            ),
            ("eq", "η = (T/Ft,Rd)² + (V/Fv,Rd)² ≤ 1"),
            _pairs(
                [
                    (
                        "Índice por haste",
                        "   ·   ".join(
                            r["id"] + " = " + ratio(r["nbr_interaction"]) for r in rods
                        ),
                    )
                ]
            ),
        ]
        pages.append(page)
    return pages
