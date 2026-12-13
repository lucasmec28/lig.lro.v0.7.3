"""Base W Tipo 1. ABNT NBR 8800:2024, Er1:2025, seção 6.7.

A interface usa kN, kN·m, mm e MPa. Internamente, o equilíbrio usa N e N·mm.
Ações de cálculo simultâneas na face superior da placa. N positivo comprime.
"""

from math import isfinite, pi, sqrt, ulp

from .base_analitica import w_profiles
from .base_plate import ANCHORS, DETAIL, STOCK
from .channel_upper_washer import nut_geometry
from .models import STEELS, finite_real
from .upper_washer import component_values

PATHS = ("Atrito placa–graute", "Arruelas soldadas", "Chave de cisalhamento")
STEEL_OPTIONS = ("ASTM A36", "ASTM A572 Gr.50", "USI-CIVIL 300", "USI-CIVIL 350")
DEFAULTS = {
    "project": "Base W engastada",
    "profile": "W 310 x 52,0",
    "bolt": '1"',
    "plate": '1 1/2"',
    "steel": STEEL_OPTIONS[1],
    "nb": 6,
    "axial": 400.0,
    "moment": 100.0,
    "shear": 35.0,
    "path": PATHS[0],
    "fc": 30.0,
    "grout_fc": 60.0,
    "block_l": 900.0,
    "block_b": 650.0,
    "block_h": 950.0,
    "weld": 6.0,
    "lug_bh": 150.0,
    "lug_bv": 180.0,
    "lug_plate": '1"',
}
G1, G2, GC, MU = 1.10, 1.35, 1.40, 0.45
TAB = "6.7.2.1 • Tab. 18, Er1:2025"
GEO = "6.7.2.1 • Fig. 21, Er1:2025"
SHEAR = "6.7.2.5"
KEY = "6.7.2.4"
WELD = "6.2 • Tab. 9"
NOTES = (
    (
        "ABNT NBR 8800:2024, Er1:2025. Base exposta Tipo 1, W centrado sem enrijecedores. "
        "Ações estáticas de cálculo de uma combinação normal de ELU na face superior da placa. "
        "N positivo comprime. M positivo comprime à direita. V positivo atua para a direita, paralelo à alma."
    ),
    (
        "Pilar ASTM A572 Gr.50. Penetração total contínua nas mesas e na alma reta com consumível compatível E7018. "
        "Verificar a execução, a tenacidade aplicável, a inspeção e a transferência local dos esforços no projeto."
    ),
    (
        "Chumbadores ASTM A36, fy = 250 MPa e fu = 400 MPa. Porcas hexagonais pesadas ASTM A563 A, rosca UNC "
        "com engajamento integral. Arruelas especiais ASTM A572 Gr.50 nas duas faces. "
        "Graute expansivo curado em toda a área, bloco retangular centrado e concreto de densidade normal."
    ),
    (
        "O tratamento prescritivo do arrancamento depende de executar o detalhe completo da Tabela 18 corrigida, "
        "inclusive armadura, porcas, embutimento e distância dₐ até a armadura vertical. "
        "Confirmar a ancoragem, a armadura, o bloco e a fundação no projeto de concreto conforme a NBR 6118."
    ),
    (
        "Escopo local por combinação. Não se verificam rigidez rotacional, estabilidade, fadiga, sismo, incêndio, "
        "momento no eixo fraco, torção ou transferência antes da cura."
    ),
)


_LABELS = {
    "project": "identificação",
    "profile": "perfil W",
    "plate": "espessura da placa",
    "bolt": "bitola",
    "steel": "aço da placa",
    "nb": "número de hastes",
    "path": "caminho do corte",
    "axial": "força axial",
    "moment": "momento",
    "shear": "força cortante",
    "fc": "resistência do concreto",
    "grout_fc": "resistência do graute",
    "block_l": "comprimento do bloco",
    "block_b": "largura do bloco",
    "block_h": "altura do bloco",
    "weld": "perna do filete",
    "lug_bh": "largura da chave",
    "lug_bv": "altura da chave",
    "lug_plate": "espessura da chave",
}


def _validate(d):
    if not isinstance(d, dict) or set(d) != set(DEFAULTS):
        raise ValueError("O projeto não corresponde às entradas da base engastada Tipo 1.")
    for key, default in DEFAULTS.items():
        x = d[key]
        if isinstance(default, str):
            if (
                not isinstance(x, str)
                or len(x) > 300
                or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF or ord(c) in (0xFFFE, 0xFFFF) for c in x)
            ):
                raise ValueError(f"Texto inválido no campo {_LABELS[key]}.")
        elif not finite_real(x) or abs(x) > 1e8 or (x != 0 and abs(x) < 1e-12):
            raise ValueError(f"Valor numérico fora do domínio em {_LABELS[key]}.")
        elif x == 0 and (
            (key == "weld" and d["path"] != PATHS[1]) or (key in ("lug_bh", "lug_bv") and d["path"] != PATHS[2])
        ):
            continue
        elif key not in ("axial", "moment", "shear") and x <= 0:
            raise ValueError(f"Informe valor positivo em {_LABELS[key]}.")
    if type(d["nb"]) is not int or d["nb"] not in (4, 6, 8):
        raise ValueError("Escolha 4, 6 ou 8 chumbadores externos em duas linhas iguais.")
    for key, allowed in (
        ("profile", w_profiles()),
        ("bolt", ANCHORS),
        ("plate", STOCK),
        ("lug_plate", STOCK),
        ("steel", STEEL_OPTIONS),
        ("path", PATHS),
    ):
        if d[key] not in allowed:
            raise ValueError(f"Seleção fora do catálogo em {_LABELS[key]}.")


def geometry(data):
    """Detalhe tabulado e limites geométricos. Nunca corrige entradas em silêncio."""
    _validate(data)
    p = w_profiles()[data["profile"]]
    g = dict(DETAIL[data["bolt"]])
    db = ANCHORS[data["bolt"]]
    steel = STEELS[data["steel"]]
    tp = STOCK[data["plate"]]
    a1, a2, a3 = g["a1"], g["a2"], g["a3"]
    k = data["nb"] // 2
    L = p.d + 4 * a1
    B = (k - 1) * a2 + 2 * a1
    a = L / 2 - a1
    margin = max(g["en"], a3 - a1)
    l_min = max(g["Nb_min"], L + 2 * margin)
    nut = nut_geometry(db, db + 1.5)
    ta, ba = g["washer_t"], g["washer_side"]
    thin = min(ta, tp)
    shelf = min(a1 - ba / 2, (a2 - ba) / 2)
    g.update(
        d=p.d,
        bf=p.bf,
        tw=p.tw,
        tf=p.tf,
        clear=p.clear,
        db=db,
        tp=tp,
        fy=steel.fy,
        fu=steel.fu,
        L=L,
        B=B,
        a=a,
        m=(L - 0.95 * p.d) / 2,
        n=(B - 0.8 * p.bf) / 2,
        n0=sqrt(p.d * p.bf) / 4,
        washer_hole=db + 1.5,
        da_max=(g["h1"] - 0.5 * (g["r2"] + db)) / 2,
        block_l_min=l_min,
        block_b_min=B + 2 * margin,
        block_h_min=max(g["h1"] + 100, l_min, data["block_l"]),
        B_min=p.bf + 25,
        grout_fc_min=2 * data["fc"],
        nut_h=nut["height"],
        nut_width=nut["Fmax"],
        shelf=shelf,
        lug_t=STOCK[data["lug_plate"]],
        lug_bh_max=B,
        lug_bv_max=data["block_h"] + g["en"],
        weld_min=3 if thin <= 6.3 else 5 if thin <= 12.5 else 6 if thin <= 19 else 8,
        weld_max=min(ta - 1.5 if ta >= 6.3 else ta, shelf, ba / 4),
        anchors=[
            {"x": x, "y": (j - (k - 1) / 2) * a2, "ft": None, "vr": None} for x in (-a, a) for j in range(k)
        ],
    )
    return g


def _at_most(value, limit):
    # Tolerar só arredondamento da conversão de unidades nas transições de caso.
    return value <= limit or value - limit <= 4 * ulp(limit)


def _f(x):
    """A substituição nunca mascara valores pequenos como zero."""
    return format(x, ".8g").replace(".", ",")


class _Report:
    def __init__(self, data):
        self.data = dict(data)
        self.g = geometry(data)
        self.notes, self.issues = list(NOTES), []
        self.checks, self.equations = [], []
        self.case = "—"

    def eq(self, title, expression, substitution, ref):
        self.equations.append((title, expression, substitution, ref))

    def check(self, key, title, demand, capacity, unit, ref):
        if not all(isfinite(x) and x >= 0 for x in (demand, capacity)):
            raise ArithmeticError("Valores incompatíveis na verificação de " + title)
        ok = _at_most(demand, capacity)
        ratio = demand / capacity if capacity else (0.0 if not demand else None)
        self.checks.append(
            {
                "id": key,
                "nome": title,
                "sd": demand,
                "rd": capacity,
                "unit": unit,
                "ratio": ratio,
                "ref": ref,
                "ok": ok,
            }
        )
        return ok

    def finish(self, outside=None):
        if outside:
            self.issues.append(outside)
            status = "Fora do domínio"
        elif any(not c["ok"] for c in self.checks) or self.issues:
            status = "Não atende à combinação"
        elif not any(self.data[key] for key in ("axial", "moment", "shear")):
            status = "Sem solicitação"
        else:
            status = "Atende no escopo verificado"
        return {
            "data": self.data,
            "geometry": self.g,
            "checks": self.checks,
            "equations": self.equations,
            "status": status,
            "case": self.case,
            "issues": self.issues,
            "notes": self.notes,
        }


def _details(r):
    d, g = r.data, r.g
    a1, a2, a3, en = g["a1"], g["a2"], g["a3"], g["en"]
    L, B = g["L"], g["B"]
    r.eq(
        "Dimensões da placa",
        "L = d + 4a₁   •   B = (nb/2 − 1)a₂ + 2a₁   •   a = L/2 − a₁",
        f"L = {_f(g['d'])} + 4×{a1} = {_f(L)} mm. B = ({d['nb']}/2 − 1)×{a2} + 2×{a1} = {_f(B)} mm. "
        f"a = {_f(L)}/2 − {a1} = {_f(g['a'])} mm.",
        GEO,
    )
    r.eq(
        "Projeções da placa",
        "m = (L − 0,95d)/2   •   n = (B − 0,80bf)/2   •   n₀ = √(d bf)/4",
        f"m = ({_f(L)} − 0,95×{_f(g['d'])})/2 = {_f(g['m'])} mm. "
        f"n = ({_f(B)} − 0,80×{_f(g['bf'])})/2 = {_f(g['n'])} mm. "
        f"n₀ = √({_f(g['d'])}×{_f(g['bf'])})/4 = {_f(g['n0'])} mm.",
        GEO,
    )
    if not r.check("width", "Largura da placa ≥ bf + 25", g["B_min"], B, "mm", GEO):
        r.issues.append("Aumente o número de hastes ou a bitola para acomodar a mesa e os 25 mm adicionais.")
    r.eq(
        "Bloco centrado em planta",
        "g = máx(en, a₃ − a₁)   •   Nb ≥ máx(Nb,mín, L + 2g)   •   Bb ≥ B + 2g",
        f"g = máx({en}, {a3} − {a1}) = {max(en, a3 - a1)} mm. Nb ≥ {_f(g['block_l_min'])} mm. "
        f"Bb ≥ {_f(g['block_b_min'])} mm.",
        TAB + " e)",
    )
    r.eq(
        "Altura do bloco e disposição da armadura",
        "Ab ≥ máx(h₁ + 100, Nb)   •   da,máx = [h₁ − 0,5(r₂ + db)]/2",
        f"Ab ≥ máx({g['h1']} + 100, {_f(max(g['block_l_min'], d['block_l']))}) = {_f(g['block_h_min'])} mm. "
        f"da,máx = [{g['h1']} − 0,5({g['r2']} + {_f(g['db'])})]/2 = {_f(g['da_max'])} mm. "
        f"Armadura mínima Ø{_f(g['rebar_diameter'])} mm a cada {g['S']} mm. Recalcular se da exceder o limite.",
        TAB + " e), h)",
    )
    for k, name in (("block_l", "Comprimento Nb"), ("block_b", "Largura Bb"), ("block_h", "Altura Ab")):
        r.check(k, name + " do bloco", g[k + "_min"], d[k], "mm", TAB + " e)")
    r.check("concrete", "Concreto na porca de ancoragem", g["fck_min"], d["fc"], "MPa", TAB + " b)")
    r.check("grout", "Graute expansivo ≥ 2 fck", 2 * d["fc"], d["grout_fc"], "MPa", "6.7.1.5 d)")
    ta, h = g["washer_t"], g["nut_h"]
    pack = en + g["tp"] + ta + 2 * h
    r.eq(
        "Detalhe em elevação",
        "h₂,nec = en + tp + ta + 2hporca   •   en,nec = ta + hporca",
        f"h₂,nec = {en} + {_f(g['tp'])} + {_f(ta)} + 2×{_f(h)} = {_f(pack)} mm. "
        f"en,nec = {_f(ta)} + {_f(h)} = {_f(ta + h)} mm. Conferir tolerâncias e sobra de rosca.",
        TAB + " • ASME B18.2.2",
    )
    r.check("nut_upper", "Projeção para arruela e duas porcas", pack, g["h2"], "mm", TAB)
    r.check("nut_lower", "Arruela e porca de nivelamento", ta + h, en, "mm", TAB)
    r.eq(
        "Furos, arruelas e roscas",
        "darr = db + 1,5   •   folga = mín(a₁ − ba/2, (a₂ − ba)/2)",
        f"Furo da placa Ø{g['df']} mm. Arruela {g['washer_side']} × {g['washer_side']} × {_f(ta)} mm "
        f"com furo Ø{_f(g['washer_hole'])} mm. Folga ≥ {_f(g['shelf'])} mm antes da solda. "
        f"h₁ = {g['h1']} mm, h₂ = {g['h2']} mm, r₁ = {g['r1']} mm e r₂ = {g['r2']} mm.",
        TAB,
    )


def _actions(r):
    d, g = r.data, r.g
    # No modelo simplificado as reações da chave agem no centro do trecho embutido.
    lever = g["tp"] + (d["lug_bv"] + g["en"]) / 2 if d["path"] == PATHS[2] else 0.0
    M = d["moment"] + d["shear"] * lever / 1000
    g.update(
        ME=M,
        eV=lever,
        e=abs(1000 * M / d["axial"]) if d["axial"] else None,
        sigma_rd=0.85 * d["fc"] / GC,
        sigma_sd=None,
        C=None,
        T=None,
        ft=None,
        lc=None,
        tp_min=None,
        db_min=None,
        vr=None,
        vr_friction=None,
    )
    r.eq(
        "Ações de cálculo",
        "Mef = M + V eV / 1000   •   e = 1000 |Mef| / |N|",
        f"Mef = {_f(d['moment'])} + ({_f(d['shear'])})×{_f(lever)}/1000 = {_f(M)} kN·m. "
        + (f"e = {_f(g['e'])} mm." if g["e"] is not None else "N = 0. Sem divisão pelo esforço axial."),
        "Equilíbrio • 6.7.2.1",
    )
    if lever:
        r.eq(
            "Braço do corte na chave",
            "eV = tp + (bv + en)/2",
            f"eV = {_f(g['tp'])} + ({_f(d['lug_bv'])} + {g['en']})/2 = {_f(lever)} mm.",
            "Equilíbrio • Fig. 24",
        )
        r.notes.append(
            "A correção V eV é uma hipótese de equilíbrio do aplicativo. "
            "Informe M na face superior sem incluir novamente esse efeito."
        )
    r.eq(
        "Contato horizontal sem majoração por confinamento",
        "σc,Rd = 0,85 fck √(A₂/A₁) / γc",
        f"A₂/A₁ = 1. σc,Rd = 0,85×{_f(d['fc'])}/1,40 = {_f(g['sigma_rd'])} MPa.",
        "6.6.5 • Fig. 20",
    )


def _equilibrium(r):
    """Resíduos com os sinais físicos, inclusive na inversão de M."""
    d, g = r.data, r.g
    N, M = 1000 * d["axial"], abs(1e6 * g["ME"])
    a, L, B, nb, e = g["a"], g["L"], g["B"], d["nb"], g["e"]
    P, U = max(0.0, N), max(0.0, -N)
    q = g["sigma_rd"] * B
    ecrit = (L - P / q) / 2
    X = 4 * g["d"] * g["bf"] / (g["d"] + g["bf"]) ** 2 * P / (L * q)
    g.update(X=X, ecrit=ecrit if P else a if U else None)
    if P:
        r.eq(
            "Validade da compressão",
            "X = [4d bf/(d + bf)²] N/(L B σc,Rd) ≤ 1",
            f"X = 4×{_f(g['d'])}×{_f(g['bf'])}/({_f(g['d'])} + {_f(g['bf'])})² "
            f"× {_f(P)}/({_f(L)}×{_f(B)}×{_f(g['sigma_rd'])}) = {_f(X)}.",
            GEO,
        )
        r.check("x", "Limite de X", X, 1.0, "–", GEO)
        r.check("support", "Compressão em toda a área disponível", P / 1000, L * q / 1000, "kN", "6.6.5")
        if X > 1 or not _at_most(P, q * L):
            return "A compressão excede a capacidade de toda a área ou X > 1. Redimensione o apoio antes de calcular o contato."
        r.eq(
            "Limite de excentricidade em compressão",
            "ecr = [L − N/(σc,Rd B)]/2",
            f"ecr = [{_f(L)} − {_f(P)}/({_f(g['sigma_rd'])}×{_f(B)})]/2 = {_f(ecrit)} mm.",
            "6.7.2.2 b), c)",
        )
        r.case = "C1" if not M else "C2" if _at_most(M, P * ecrit) else "C3"
    elif U:
        r.case = "T1" if not M else "T2" if _at_most(M, U * a) else "T3"
        r.eq(
            "Limite de excentricidade em tração",
            "ecr = a",
            f"ecr = {_f(a)} mm. |Mef| = {_f(M / 1e6)} kN·m e |N|a = {_f(U * a / 1e6)} kN·m.",
            "6.7.2.2 d) a f)",
        )
    else:
        r.case = "M0" if M else "V"
        if M:
            r.notes.append(
                "M0 é o limite comum de C3 e T3 para N tendendo a zero. "
                "É uma extensão por equilíbrio, sem caso próprio na seção 6.7."
            )
    case = r.case
    ref = _ref(case)
    C = lc = ft = low = 0.0
    if case in ("C1", "C2"):
        lc = L - 2 * e
        C = P
        r.eq(
            "Faixa de compressão • " + case,
            "ℓc = L − 2e   •   C = N   •   Ft = 0",
            f"ℓc = {_f(L)} − 2×{_f(e)} = {_f(lc)} mm. C = {_f(C / 1000)} kN.",
            ref,
        )
    elif case in ("T1", "T2"):
        ft = (U + M / a) / nb
        low = max(0.0, (U - M / a) / nb)
        r.eq(
            "Tração por haste • " + case,
            "Ft,máx e Ft,mín = (|N| ± |Mef|/a)/nb",
            f"({_f(U)} ± {_f(M)}/{_f(a)})/{nb} = {_f(ft)} e {_f(low)} N. C = 0.",
            ref,
        )
    elif case != "V":
        # C3 e T3 compartilham o mesmo momento em relação à linha de tração.
        # A raiz menor racionalizada evita cancelamento quando e → a em T3.
        H = L / 2 + a
        term = 2 * (M + N * a) / q
        D = H * H - term
        g["discriminant"] = D
        r.eq(
            "Condição de equilíbrio • " + case,
            "H = L/2 + a   •   D = H² − 2(|Mef| + N a)/(σc,Rd B) ≥ 0",
            f"H = {_f(H)} mm. D = {_f(H)}² − 2×({_f(M)} + ({_f(N)})×{_f(a)})/"
            f"({_f(g['sigma_rd'])}×{_f(B)}) = {_f(D)} mm².",
            ref,
        )
        if D < 0:
            return "O radicando D é negativo. Não há equilíbrio no modelo de contato. Altere a base ou reveja as ações."
        lc = term / (H + sqrt(D))
        C = q * lc
        ft = 2 * (C - N) / nb
        r.eq(
            "Faixa de contato e linha tracionada",
            "ℓc = H − √D   •   C = σc,Rd B ℓc   •   Ft = 2(C − N)/nb",
            f"ℓc = {_f(H)} − √{_f(D)} = {_f(lc)} mm. C = {_f(q)}×{_f(lc)} = {_f(C)} N. "
            f"Ft = 2×({_f(C)} − ({_f(N)}))/{nb} = {_f(ft)} N.",
            ref,
        )
        if ft < -1e-7 or not 0 < lc <= L:
            return "O equilíbrio requer tração negativa ou faixa comprimida inadmissível. Reveja a placa."
        ft = max(0.0, ft)
    sign = 1 if g["ME"] >= 0 else -1
    for rod in g["anchors"]:
        rod["ft"] = (ft if rod["x"] * sign < 0 else low) / 1000
    T = sum(rod["ft"] for rod in g["anchors"])
    xc = sign * (L - lc) / 2 if C else 0.0
    residual_n = C / 1000 - T - d["axial"]
    residual_m = (C / 1000 * xc - sum(t["x"] * t["ft"] for t in g["anchors"])) / 1000 - g["ME"]
    if abs(residual_n) > 1e-7 or abs(residual_m) > 1e-7:
        for rod in g["anchors"]:
            rod["ft"] = None
        return "A conferência independente de equilíbrio excedeu a tolerância numérica."
    g.update(
        lc=lc,
        C=C / 1000,
        T=T,
        ft=ft / 1000,
        ft_min=low / 1000,
        xc=xc,
        sigma_sd=C / (B * lc) if lc else 0.0,
        residual_n=residual_n,
        residual_m=residual_m,
    )
    r.eq(
        "Conferência das reações",
        "N = C − ΣFt,i   •   Mef = (C xc − ΣFt,i xi)/1000",
        f"N = {_f(C / 1000)} − {_f(T)} = {_f(d['axial'])} kN. "
        f"xc = {_f(xc)} mm. Mef = ({_f(C / 1000)}×({_f(xc)}) − "
        f"({_f(sum(t['x'] * t['ft'] for t in g['anchors']))}))/1000 = {_f(g['ME'])} kN·m.",
        "Figs. 22 e 23 • equilíbrio",
    )
    return None


def _ref(case):
    cases = ("C1", "C2", "C3", "T1", "T2", "T3")
    if case in cases:
        return "6.7.2.2 " + "abcdef"[cases.index(case)] + ")"
    return "Limite de 6.7.2.2 c), f)" if case == "M0" else "Equilíbrio"


def _plate(r):
    g, d = r.g, r.data
    ref = _ref(r.case)
    m, n, lc = g["m"], g["n"], g["lc"]
    lmax = tc = tt = 0.0
    fy, ft, db = g["fy"], 1000 * g["ft"], g["db"]
    if lc:
        r.eq(
            "Pressão de contato",
            "σc,Sd = C/(B ℓc)",
            f"σc,Sd = {_f(1000 * g['C'])}/({_f(g['B'])}×{_f(lc)}) = {_f(g['sigma_sd'])} MPa.",
            ref,
        )
        r.check("contact", "Pressão de contato", g["sigma_sd"], g["sigma_rd"], "MPa", ref)
        if lc < m:
            p = sqrt(lc * (2 * m - lc))
            lmax = max(p, n)
            r.eq(
                "Contato curto, ℓc < m",
                "p = √[ℓc(2m − ℓc)]   •   ℓmáx = máx(p, n)",
                f"p = √[{_f(lc)}×(2×{_f(m)} − {_f(lc)})] = {_f(p)} mm. "
                f"ℓmáx = máx({_f(p)}, {_f(n)}) = {_f(lmax)} mm.",
                ref,
            )
        elif r.case.startswith("C"):
            x = g["X"]
            lam = min(1.0, 2 * sqrt(x) / (1 + sqrt(1 - x)))
            lmax = max(m, n, lam * g["n0"])
            g["lambda"] = lam
            r.eq(
                "Contato longo em compressão",
                "λ = mín[1, 2√X/(1 + √(1 − X))]   •   ℓmáx = máx(m, n, λn₀)",
                f"λ = mín[1, 2√{_f(x)}/(1 + √(1 − {_f(x)}))] = {_f(lam)}. "
                f"ℓmáx = máx({_f(m)}, {_f(n)}, {_f(lam * g['n0'])}) = {_f(lmax)} mm.",
                ref,
            )
        else:
            lmax = max(m, n)
            r.eq(
                "Contato longo em T3 ou momento puro",
                "ℓmáx = máx(m, n)",
                f"ℓmáx = máx({_f(m)}, {_f(n)}) = {_f(lmax)} mm.",
                ref,
            )
        tc = lmax * sqrt(2 * g["sigma_sd"] * G1 / fy)
        r.eq(
            "Flexão sob pressão do concreto",
            "tc = ℓmáx √[2σc,Sd/(fy/γa₁)]",
            f"tc = {_f(lmax)}×√[2×{_f(g['sigma_sd'])}/({_f(fy)}/1,10)] = {_f(tc)} mm.",
            ref,
        )
    if ft:
        tt = sqrt(2 * d["nb"] * ft * (m - g["a1"]) * G1 / (g["B"] * fy))
        r.eq(
            "Flexão junto à linha tracionada",
            "tt = √[2nb Ft,máx (m − a₁)/(B fy/γa₁)]",
            f"tt = √[2×{d['nb']}×{_f(ft)}×({_f(m)} − {g['a1']})/({_f(g['B'])}×{_f(fy)}/1,10)] = {_f(tt)} mm.",
            ref,
        )
    tmin = max(tc, tt)
    db_min = sqrt(4 * ft * G2 / (0.75 * pi * 400))
    ft_rd = 0.75 * pi * db**2 / 4 * 400 / G2
    g.update(tp_min=tmin, db_min=db_min, lmax=lmax, t_contact=tc, t_tension=tt, ft_rd=ft_rd / 1000)
    if tmin:
        r.eq(
            "Placa de base",
            "tp,mín = máx(tc, tt)",
            f"tp,mín = máx({_f(tc)}, {_f(tt)}) = {_f(tmin)} mm. Adotado {_f(g['tp'])} mm.",
            ref,
        )
        r.check("plate", "Espessura da placa", tmin, g["tp"], "mm", ref)
    if ft:
        r.eq(
            "Tração por chumbador",
            "db,mín = √[4Ft,máx/(0,75π fub/γa₂)]   •   Ft,Rd = 0,75(π db²/4) fub/γa₂",
            f"db,mín = √[4×{_f(ft)}/(0,75π×400/1,35)] = {_f(db_min)} mm. "
            f"Ft,Rd = 0,75π×{_f(db)}²×400/(4×1,35) = {_f(ft_rd)} N.",
            ref,
        )
        r.check("db", "Diâmetro da haste", db_min, db, "mm", ref)
        r.check("tension", "Ruptura à tração da haste", ft / 1000, ft_rd / 1000, "kN", "6.3.3.1")


def _column(r):
    d, g = r.data, r.g
    # Campo estaticamente admissível na interface, sem somar contato direto.
    z = g["d"] - g["tf"]
    flange = abs(d["axial"]) / 2 + abs(d["moment"]) * 1000 / z
    A = g["bf"] * min(g["tp"], g["tf"])
    Aw = g["clear"] * min(g["tp"], g["tw"])
    f = min(345, g["fy"]) / G1
    r.eq(
        "Pilar e placa • penetração total nas mesas",
        "Fmáx = |N|/2 + |M|/(d − tf)   •   FRd = bf mín(tp, tf) mín(fy)/γa₁",
        f"Fmáx = {_f(abs(d['axial']))}/2 + {_f(abs(d['moment']) * 1000)}/{_f(z)} = {_f(flange)} kN. "
        f"FRd = {_f(A)}×{_f(f)}/1000 = {_f(A * f / 1000)} kN.",
        WELD,
    )
    r.check("flange_cjp", "Penetração total nas mesas • normal", flange, A * f / 1000, "kN", WELD)
    r.eq(
        "Pilar e placa • penetração total na alma",
        "τmáx = 1,5 |V|/Aw   •   τRd = 0,60 mín(fy)/γa₁",
        f"Aw = {_f(g['clear'])}×{_f(min(g['tp'], g['tw']))} = {_f(Aw)} mm². "
        f"τmáx = 1,5×{_f(1000 * abs(d['shear']))}/{_f(Aw)} = {_f(1500 * abs(d['shear']) / Aw)} MPa. "
        f"τRd = 0,60×{_f(f)} = {_f(0.6 * f)} MPa.",
        WELD,
    )
    r.check("web_cjp", "Penetração total na alma • corte", 1500 * abs(d["shear"]) / Aw, 0.6 * f, "MPa", WELD)
    r.notes.append(
        "Modelo local da união soldada. As mesas recebem N e M na face superior. "
        "A alma reta recebe V com pico de 1,5 vez a média, hipótese do aplicativo. "
        "Confirmar comprimentos efetivos e distribuição no detalhe executado."
    )


def _key(r):
    d, g = r.data, r.g
    bh, bv, t = d["lug_bh"], d["lug_bv"], g["lug_t"]
    en, fy, fu = g["en"], g["fy"], g["fu"]
    V = 1000 * abs(d["shear"])
    sigma = 1.7 * d["fc"] / GC
    bearing = sigma * bh * (bv - en)
    tmin = sqrt(2 * V * (bv + en) * G1 / (bh * fy))
    g.update(lug_t_min=tmin, lug_sigma_rd=sigma, lug_bearing=bearing / 1000)
    r.eq(
        "Chave • pressão lateral",
        "σv,Rd = 1,70 fck/γc   •   VRd = σv,Rd (bv − en) bh",
        f"A₂/A₁ = 4. σv,Rd = 1,70×{_f(d['fc'])}/1,40 = {_f(sigma)} MPa. "
        f"VRd = {_f(sigma)}×({_f(bv)} − {en})×{_f(bh)} = {_f(bearing)} N.",
        KEY,
    )
    r.eq(
        "Chave • flexão",
        "tv,mín = √[2 |V| (bv + en)/(bh fy/γa₁)]",
        f"tv,mín = √[2×{_f(V)}×({_f(bv)} + {en})/({_f(bh)}×{_f(fy)}/1,10)] = {_f(tmin)} mm.",
        KEY,
    )
    r.check("lug_plate", "Chave • espessura mínima", tmin, t, "mm", KEY)
    r.check("lug_tmax", "Chave • limite pela placa", t, g["tp"], "mm", KEY)
    r.check("lug_width", "Chave • largura sob a base", bh, g["B"], "mm", "Fig. 24")
    if bv == g["lug_bv_max"]:
        r.issues.append(
            "A ponta da chave coincide com o fundo do bloco. Reserve espaço para cobrimento e armadura."
        )
    else:
        r.check("lug_depth", "Chave • altura abaixo da placa", bv, g["lug_bv_max"], "mm", "Fig. 24")
    shear = 0.60 * bh * t * min(fy / G1, fu / G2)
    r.eq(
        "Chave sem furos • corte",
        "VRd,aço = 0,60 bh tv mín(fy/γa₁, fu/γa₂)",
        f"VRd,aço = 0,60×{_f(bh)}×{_f(t)}×mín({_f(fy)}/1,10, {_f(fu)}/1,35) = {_f(shear)} N.",
        "6.5.5",
    )
    r.check("lug_shear", "Chave • corte no aço", V / 1000, shear / 1000, "kN", "6.5.5")
    # Penetração total dispensa o dimensionamento da solda pelo binário de VRd
    # de 6.7.2.4. Checagem elástica suplementar do metal-base para V aplicado.
    t0 = min(t, g["tp"])
    stress = 3 * V * (bv + en) / (bh * t0**2)
    tau = 1.5 * V / (bh * t0)
    r.eq(
        "Chave • penetração total na raiz",
        "σ = 3 |V| (bv + en)/(bh t²)   •   τ = 1,5 |V|/(bh t)",
        f"t = mín(tp, tv) = {_f(t0)} mm. σ = 3×{_f(V)}×({_f(bv)} + {en})/"
        f"({_f(bh)}×{_f(t0)}²) = {_f(stress)} MPa. τ = 1,5×{_f(V)}/({_f(bh)}×{_f(t0)}) = {_f(tau)} MPa.",
        WELD,
    )
    r.check("lug_cjp", "Chave • união por penetração total", max(stress, tau / 0.6), fy / G1, "MPa", WELD)
    r.notes.append(
        "Chave centrada no mesmo aço da placa, com penetração total contínua. A seção da união é "
        "verificada elasticamente para V aplicado. Projetar a armadura e conferir ruptura lateral "
        "do concreto, cobrimento, nicho e interferências no bloco conforme 6.7.2.4 e NBR 6118."
    )
    return bearing / 1000


def _washers(r):
    g, d = r.g, r.data
    t, b, db = g["washer_t"], g["washer_side"], g["db"]
    w, tp = d["weld"], g["tp"]
    u = component_values(db, b, b, t, tp, w)
    fv = u["F_N"] / 1000
    cap = 5 * db**2 * g["sigma_rd"] / 1000
    alpha = 1.45 * (tp + 0.5 * t) / db * 400 / 250 * G1 / G2
    g.update(alpha=alpha, fv_rd=fv)
    r.eq(
        "Hastes com a rosca no corte",
        "Fv,Rd = 0,45(π db²/4) fub/γa₂   •   α = 1,45(tp + 0,5ta) fub γa₁/(db fyb γa₂)",
        f"Fv,Rd = 0,45π×{_f(db)}²×400/(4×1,35) = {_f(1000 * fv)} N. "
        f"α = 1,45×({_f(tp)} + 0,5×{_f(t)})×400×1,10/({_f(db)}×250×1,35) = {_f(alpha)}.",
        "6.3.3.2 a) • " + SHEAR,
    )
    r.eq(
        "Limites adicionais por haste",
        "Vc = 5db² σc,Rd   •   Vi = Fv,Rd √[1 − (Ft,i/Ft,Rd)²]",
        f"Vc = 5×{_f(db)}²×{_f(g['sigma_rd'])}/1000 = {_f(cap)} kN. "
        f"Ft,Rd = {_f(g['ft_rd'])} kN. Fv,Rd = {_f(fv)} kN.",
        "6.3.3.4 • " + SHEAR,
    )
    r.notes.append(
        "Em 6.7.2.5, o termo subtraído indica índice 1 e o radical indica i. "
        "Usa-se a maior tração simultânea no termo subtraído de todas as barras, por segurança. "
        "Cada haste também respeita a interação geral de tração e corte."
    )
    valid = _at_most(g["ft"], g["ft_rd"])
    if not valid:
        r.issues.append(
            "A tração excede a resistência da haste. Não se atribui capacidade ao grupo para o corte."
        )
    per_row = {}
    for rod in g["anchors"]:
        ft = rod["ft"]
        if ft not in per_row:
            if valid:
                radical = (1 + alpha**2) * fv**2 - (0.533 * ft) ** 2
                steel = (sqrt(radical) - alpha * 0.533 * g["ft"]) / (1 + alpha**2)
                interaction = fv * sqrt(max(0.0, 1 - (ft / g["ft_rd"]) ** 2))
                per_row[ft] = min(steel, interaction, cap)
                r.eq(
                    f"Corte por haste com Ft = {_f(ft)} kN",
                    "Vs = [√((1 + α²) Fv,Rd² − (0,533 Ft,i)²) − 0,533 α Ft,máx]/(1 + α²)",
                    f"Vs = [√((1 + {_f(alpha)}²)×{_f(fv)}² − (0,533×{_f(ft)})²) − "
                    f"0,533×{_f(alpha)}×{_f(g['ft'])}]/(1 + {_f(alpha)}²) = {_f(steel)} kN. "
                    f"VRd,i = mín({_f(steel)}, {_f(interaction)}, {_f(cap)}) = {_f(per_row[ft])} kN.",
                    SHEAR,
                )
            else:
                per_row[ft] = 0.0
        rod["vr"] = per_row[ft]
    total = sum(rod["vr"] for rod in g["anchors"])
    r.eq(
        "Corte no grupo",
        "VRd = Σ VRd,i",
        f"VRd = {d['nb'] // 2}×({_f(g['anchors'][0]['vr'])} + {_f(g['anchors'][-1]['vr'])}) = {_f(total)} kN.",
        SHEAR,
    )
    r.eq(
        "Filetes da arruela • solicitação por comprimento",
        "Mw = Fv,Rd (tp/2 + 0,75ta)   •   q = √[(Fv,Rd/4b)² + (Mw b/2I)²]",
        f"Mw = {_f(u['F_N'])}×({_f(tp)}/2 + 0,75×{_f(t)}) = {_f(u['M_envelope_Nmm'])} N·mm. "
        f"I = 2b³/3 = {_f(u['Iy_line_mm3'])} mm³. q = √({_f(u['q_shear_Npmm'])}² + "
        f"{_f(u['q_normal_envelope_Npmm'])}²) = {_f(u['q_resultant_Npmm'])} N/mm.",
        WELD,
    )
    r.eq(
        "Filetes da arruela • resistência",
        "qRd = 0,60 fw (w/√2)/γw₂",
        f"qRd = 0,60×485×({_f(w)}/√2)/1,35 = {_f(u['q_weld_Rd_Npmm'])} N/mm.",
        WELD,
    )
    r.check(
        "weld_metal",
        "Arruela • quatro filetes superiores",
        u["q_resultant_Npmm"],
        u["q_weld_Rd_Npmm"],
        "N/mm",
        WELD,
    )
    r.check("weld_min", "Arruela • perna mínima", g["weld_min"], w, "mm", "6.2.6.2 • Tab. 11")
    r.check("weld_max", "Arruela • perna máxima e folga", w, g["weld_max"], "mm", "6.2.6.2 • geometria")
    r.check("weld_len", "Arruela • extensão do filete", max(4 * w, 40.0), b, "mm", "6.2.6.2.3")
    r.check("overlap", "Arruela • sobreposição", max(5 * min(t, tp), 25.0), b, "mm", "6.2.6.2.5")
    r.eq(
        "Parede do furo da arruela",
        "Fc,Rd = mín(1,2 ℓf, 2,4 db) ta fu/γa₂",
        f"ℓf = ({b} − {_f(g['washer_hole'])})/2 = {_f(u['lc_mm'])} mm. "
        f"Fc,Rd = mín(1,2×{_f(u['lc_mm'])}, 2,4×{_f(db)})×{_f(t)}×450/1,35 = {_f(u['hole_Rd_N'])} N.",
        "6.3.3.3 a)",
    )
    r.check(
        "washer_hole", "Arruela • pressão no furo para Fv,Rd", fv, u["hole_Rd_N"] / 1000, "kN", "6.3.3.3 a)"
    )
    r.notes.append(
        "Arruela superior centrada com quatro filetes contínuos E7018 de passe único. "
        "Para os filetes e o furo adota-se Fv,Rd integral. O braço tp/2 + 0,75ta é uma hipótese adicional "
        "do aplicativo. Confirmar acesso à solda, flexão local e transferência ao metal-base."
    )
    return total


def calculate(data):
    """Uma combinação simultânea. Entradas incompletas são rejeitadas antes do cálculo."""
    r = _Report(data)
    d, g = r.data, r.g
    _details(r)
    _actions(r)
    if not 20 <= d["fc"] <= 50:
        return r.finish("O modelo adota concreto de densidade normal com 20 ≤ fck ≤ 50 MPa.")
    if d["path"] == PATHS[2] and d["lug_bv"] <= g["en"]:
        return r.finish("A chave precisa atravessar o graute, com bv maior que en.")
    if d["path"] == PATHS[1] and not 1e-6 <= d["weld"] <= 1e6:
        return r.finish("A perna de solda está fora do domínio numérico do modelo local.")
    reason = _equilibrium(r)
    if reason:
        return r.finish(reason)
    _plate(r)
    _column(r)
    tau = min(0.2 * d["fc"] / GC, 4.0)
    resistance = min(MU * g["C"] / G2, tau * g["L"] * g["B"] / 1000)
    g["vr_friction"] = resistance
    if d["path"] == PATHS[0]:
        if not g["C"] and not d["shear"]:
            r.notes.append(
                "Sem pressão de contato. Qualquer combinação com cortante nessa condição requer dispositivo específico."
            )
        r.eq(
            "Corte por atrito",
            "τc,Rd = mín(0,2 fck/γc, 4)   •   VRd = mín(μ C/γa₂, τc,Rd L B)",
            f"τc,Rd = mín(0,2×{_f(d['fc'])}/1,40, 4) = {_f(tau)} MPa. "
            f"VRd = mín(0,45×{_f(g['C'])}/1,35, {_f(tau)}×{_f(g['L'])}×{_f(g['B'])}/1000) "
            f"= {_f(resistance)} kN.",
            "6.7.2.1 a 6.7.2.3",
        )
        if not _at_most(abs(d["shear"]), resistance):
            r.issues.append(
                "O atrito é insuficiente ou inexiste contato. Escolha arruelas soldadas ou chave para todo o corte."
            )
    else:
        r.notes.append(
            "O dispositivo escolhido recebe o corte total, sem somar atrito ou outro caminho resistente."
        )
        resistance = _washers(r) if d["path"] == PATHS[1] else _key(r)
    g["vr"] = resistance
    r.check("shear", "Corte • " + d["path"], abs(d["shear"]), resistance, "kN", "6.7.2.2 a 6.7.2.5")
    return r.finish()
