"""Nó de beiral. Equilíbrio no plano, grupo de filetes e componentes locais.

Não há MEF, contato nem redução de força por apoio direto. A reação do pilar
é aplicada à face inferior da viga. Esforços externos em kN, kN·m.
"""

from math import cos, sin, pi, sqrt, hypot, degrees
from .modelo import Item, Resultado, ACOS, ELETRODOS
from .geometria import validar, rec, alertas, fmt

E = 200000.0
GA = 1.10
GR = GW = 1.35
REF_W = "6.2.2.2, 6.2.5, Tab. 9 e 6.2.6.2.3"


def f(x):
    return fmt(x, 4) if abs(x) >= 0.001 or x == 0 else f"{x:.4g}".replace(".", ",")


def beta(L, d):
    return 180 * d / L if L > 300 * d else max(0.6, min(1.0, 1.2 - 0.002 * L / d))


def resistente_corte(aco):
    fy, fu = ACOS[aco]
    return min(0.60 * fy / GA, 0.60 * fu / GR)


def painel(g, fy):
    lam = g.h / g.tw
    lp = 1.10 * sqrt(5.34 * E / fy)
    lr = 1.37 * sqrt(5.34 * E / fy)
    cv = 1.0 if lam <= lp else lp / lam if lam <= lr else 1.24 * (lp / lam) ** 2
    return lam, lp, lr, cv, 0.60 * fy * g.d * g.tw * cv / GA / 1000


def forcas(p, k, fator=1.0):
    c, s = cos(p.alfa), sin(p.alfa)
    P = fator * (k.n * c - k.v * s)
    T = fator * (k.v * c + k.n * s)
    return P, T, P / 2 - k.m * 1000 / p.z, P / 2 + k.m * 1000 / p.z


def _avaliar(p, k, fator):
    a, g = p.pilar, p.viga
    fy, fu = ACOS[p.aco_pilar]
    yg, ug = ACOS[p.aco_viga]
    ys, us = ACOS[p.aco_chapa]
    fw = ELETRODOS[p.eletrodo]
    r = rec(p)
    c = cos(p.alfa)
    P, T, fe, fd = forcas(p, k, fator)
    avisos = alertas(p)
    passos = []
    itens = []

    def passo(titulo, conta):
        passos.append((titulo, conta))

    def add(nome, sd, rd, un, formula, conta, ref, grupo, info=False):
        if rd <= 0:
            raise ValueError("Resistência nula em " + nome + ". Confira a geometria e as solicitações.")
        itens.append(Item(nome, abs(sd), rd, un, formula, conta, ref, grupo, info))

    passo(
        "Equilíbrio na face inferior",
        f"α = arctan(i/100) = {f(degrees(p.alfa))}°. N ↑, V → e M anti-horário. "
        f"F = √(N² + V²) = {f(hypot(k.n, k.v))} kN. Fator aplicado a N e V = {f(fator)}. M permanece {f(k.m)} kN·m. "
        "Para 0 < F < 45 kN envolvem-se o caso informado e o piso da seção 6.1.5.2. Não há direção de força em momento puro.",
    )
    passo(
        "Componentes locais",
        f"P = N cos α − V sen α = {f(k.n * fator)} × {f(c)} − ({f(k.v * fator)}) × {f(sin(p.alfa))} = {f(P)} kN. "
        f"T = V cos α + N sen α = {f(k.v * fator)} × {f(c)} + ({f(k.n * fator)}) × {f(sin(p.alfa))} = {f(T)} kN. "
        f"z = (dₚ − tfₚ)/cos α = ({f(a.d)} − {f(a.tf)})/{f(c)} = {f(p.z)} mm.",
    )
    passo(
        "Forças nas mesas do pilar",
        f"Fₑ = P/2 − 1000 M/z = {f(fe)} kN. Fd = P/2 + 1000 M/z = {f(fd)} kN. "
        f"ΣF = {f(fe + fd)} kN. (Fd − Fₑ) z/2000 = {f((fd - fe) * p.z / 2000)} kN·m. "
        "Sinal positivo indica compressão local da viga. A alma do pilar transmite T. Não há crédito de contato.",
    )
    if abs(k.n) > 0 and k.v == k.m == 0:
        avisos.append(
            "Em carga axial pura, confira também a recomendação de 6.1.5.3 para a resistência mínima da ligação, conforme o dimensionamento global da barra."
        )
    if k.n == k.v == k.m == 0:
        avisos.append("Pilar sem ações. Introduza esforços de projeto antes de interpretar os resultados.")
    if max(fe, fd) > 0 and not p.travado:
        avisos.append(
            "Sem confirmação do travamento lateral relativo das mesas da viga. Verificar a flambagem lateral da alma conforme 5.7.5."
            + (" Os pares de chapas não dispensam essa conferência." if p.enrijecer else "")
        )
    grupo = "Detalhamento"
    for label, d, ref in [("Mesa do pilar", p.dm, r["dm"]), ("Alma do pilar", p.da, r["da"])] + (
        [("Enrijecedor", p.de, r["de"])] if p.enrijecer else []
    ):
        add(
            label + " · perna mínima",
            ref,
            d,
            "mm",
            "d mín. ≤ d adotada",
            f"Mínimo {f(ref)} mm para a peça mais fina de cada junta. Adotado {f(d)} mm.",
            "6.2.6.2.1, Tab. 11",
            grupo,
        )
    # Modelo de equilíbrio (metade da força por face) e segundo modelo de grupo elástico.
    grupo = "Soldas do pilar"
    xo = a.d / (2 * c)
    xi = xo - a.tf / c
    lo = a.bf
    li = r["li"]
    la = r["la"]
    # Usa a garganta do lado de ângulo obtuso em todas as faces das mesas.
    eta = cos(pi / 4 + abs(p.alfa) / 2)
    ao = min(p.dm, lo / 4) * eta
    ai = min(p.dm, li / 4) * eta
    aw = min(p.da, la / 4) / sqrt(2)
    Ao = ao * lo
    Ai = 2 * ai * li
    Aw = 2 * aw * la
    A = 2 * (Ao + Ai) + Aw
    I = 2 * (Ao * xo**2 + Ai * xi**2) + Aw * la**2 / 12
    fwrd = 0.60 * fw / GW
    F = max(abs(fe), abs(fd))
    passo(
        "Filetes efetivos",
        f"Lₒ = bfₚ = {f(lo)} mm. Lᵢ = (bfₚ − twₚ)/2 − rₚ = {f(li)} mm por ramo interno. "
        f"Lₐ = hₚ/cos α = {f(la)} mm por face da alma. Retornos e curvas excluídos. "
        f"d* = mín(d, L/4). Para as mesas, a = d* cos[(90° + |α|)/2] = {f(eta)} d*. "
        f"Gargantas externa, interna e da alma (d*/√2) de {f(ao)}, {f(ai)} e {f(aw)} mm.",
    )
    passo(
        "Grupo elástico e binário",
        f"Aₒ = aₒ Lₒ = {f(Ao)} mm². Aᵢ = 2 aᵢ Lᵢ = {f(Ai)} mm². Aₐ = 2 aₐ Lₐ = {f(Aw)} mm². "
        f"A = 2(Aₒ + Aᵢ) + Aₐ = {f(A)} mm². xₒ = dₚ/(2 cos α) = {f(xo)} mm. "
        f"xᵢ = xₒ − tfₚ/cos α = {f(xi)} mm. I = 2(Aₒ xₒ² + Aᵢ xᵢ²) + Aₐ Lₐ²/12 = {f(I)} mm⁴. "
        "Envoltória de dois modelos em equilíbrio. No binário cada face da mesa recebe metade da força. "
        "Na distribuição elástica, a tensão normal varia linearmente ao longo da viga. Em ambos, T atua nas duas soldas da alma.",
    )
    passo(
        "Resistência por unidade de comprimento",
        f"τw,Rd = 0,60 fw/γw2 = 0,60 × {f(fw)}/1,35 = {f(fwrd)} MPa. qRd = a τw,Rd. "
        "Para a face de fusão usa-se, como controle conservador de cisalhamento, "
        "τb = mín(0,60 fy/1,10, 0,60 fu/1,35) no mais fraco dos dois aços. "
        f"τb do pilar = {f(resistente_corte(p.aco_pilar))} MPa. τb da viga = {f(resistente_corte(p.aco_viga))} MPa.",
    )
    tau = min(resistente_corte(p.aco_pilar), resistente_corte(p.aco_viga))
    for label, x, at, face, area in [
        ("Mesa externa", xo, ao, min(p.dm, lo / 4), Ao),
        ("Mesa interna", xi, ai, min(p.dm, li / 4), Ai),
        ("Alma", la / 2, aw, min(p.da, la / 4), Aw),
    ]:
        isweb = label == "Alma"
        sb = 0 if isweb else F * 500 / area
        el = 1000 * abs(P) / A + 1e6 * abs(k.m) * x / I
        sv = 1000 * abs(T) / Aw if isweb else 0.0
        q = at * hypot(max(sb, el), sv)
        binario = "0" if isweb else f"500 × {f(F)}/{f(area)}"
        add(
            label + " · garganta",
            q,
            at * fwrd,
            "N/mm",
            "q = a √[máx(σb, σel)² + τ²], qRd = a τw,Rd",
            f"σb = {binario} = {f(sb)} MPa. σel = 10³ |P|/A + 10⁶ |M| x/I = {f(1000 * abs(P) / A)} + {f(1e6 * abs(k.m) * x / I)} = {f(el)} MPa para x = {f(x)} mm. "
            f"τ = {('1000 |T|/Aₐ' if isweb else '0')} = {f(sv)} MPa. qRd = {f(at)} × {f(fwrd)}.",
            REF_W,
            grupo,
        )
        add(
            label + " · fusão",
            q,
            face * tau,
            "N/mm",
            "qRd = d* mín(τb,pilar, τb,viga)",
            f"q = {f(q)} N/mm. qRd = {f(face)} × {f(tau)} N/mm.",
            "6.5.5 · controle local",
            grupo,
        )
    # O pilar também é verificado na seção normal imediatamente adjacente.
    grupo = "Pilar junto ao corte"
    h = a.d - 2 * a.tf
    A0 = 2 * a.bf * a.tf + h * a.tw
    I0 = (a.bf * a.d**3 - (a.bf - a.tw) * h**3) / 12
    sig = 1000 * abs(k.n * fator) / A0 + 1e6 * abs(k.m) * a.d / (2 * I0)
    add(
        "Pilar · tensão normal",
        sig,
        fy / GA,
        "MPa",
        "σ = 10³ |N|/A₀ + 10⁶ |M| dₚ/(2 I₀) ≤ fy/γa1",
        f"Sem raios, h₀ = dₚ − 2 tfₚ = {f(h)} mm. A₀ = 2 bfₚ tfₚ + h₀ twₚ = {f(A0)} mm². "
        f"I₀ = [bfₚ dₚ³ − (bfₚ − twₚ) h₀³]/12 = {f(I0)} mm⁴. σ = {f(1000 * abs(k.n * fator) / A0)} + {f(sig - 1000 * abs(k.n * fator) / A0)}. σRd = {f(fy)}/1,10.",
        "Triagem elástica da seção",
        grupo,
    )
    add(
        "Pilar · força por mesa",
        F,
        a.tf * a.bf * min(fy / GA, fu / GR) / 1000,
        "kN",
        "F = máx |Fᵢ| ≤ tfₚ bfₚ mín(fy/γa1, fu/γa2)/10³",
        f"F = {f(F)}. FRd = {f(a.tf)} × {f(a.bf)} × mín({f(fy / GA)}, {f(fu / GR)})/1000.",
        "6.5 · área contínua",
        grupo,
    )
    add(
        "Pilar · corte na alma",
        T,
        a.h * a.tw * resistente_corte(p.aco_pilar) / 1000,
        "kN",
        "|T| ≤ hₚ twₚ τb/10³",
        f"VRd = {f(a.h)} × {f(a.tw)} × {f(resistente_corte(p.aco_pilar))}/1000.",
        "6.5.5",
        grupo,
    )
    # Viga receptora: a abscissa e muda o ramo de três expressões distintas.
    grupo = "Viga sem reforço" if p.enrijecer else "Viga receptora"
    ln = a.tf / c
    raiz = g.tf + g.r
    for lado, Fi, x in (("Esq.", fe, -p.z / 2), ("Dir.", fd, p.z / 2)):
        e = p.balanco - x
        m = 5 if e > g.d else 2.5
        Ry = 1.10 * (m * raiz + ln) * yg * g.tw / GA / 1000
        passo(
            lado + " · ação localizada",
            f"e = B − x = {f(p.balanco)} − ({f(x)}) = {f(e)} mm. ℓn = tfₚ/cos α = {f(ln)} mm, sem espalhamento pelas soldas. "
            f"k = tfᵥ + rᵥ = {f(raiz)} mm. F = {f(Fi)} kN. A extremidade esquerda é considerada distante.",
        )
        add(
            lado + " · escoamento da alma",
            Fi,
            Ry,
            "kN",
            "FRd = 1,10 (m k + ℓn) fy tw/(10³ γa1)",
            f"m = 5 para e > dᵥ e 2,5 nos demais casos. FRd = 1,10 × ({f(m)} × {f(raiz)} + {f(ln)}) × {f(yg)} × {f(g.tw)}/1100.",
            "5.7.3",
            grupo,
            p.enrijecer,
        )
        local = Ry
        if Fi < 0 and a.bf >= 0.15 * g.bf:
            red = 0.5 if e < 10 * g.tf else 1.0
            Rb = red * 6.25 * g.tf**2 * yg / GA / 1000
            local = min(local, Rb)
            add(
                lado + " · flexão da mesa",
                Fi,
                Rb,
                "kN",
                "FRd = η 6,25 tfᵥ² fy/(10³ γa1)",
                f"Tração. η = 0,5 se e < 10 tfᵥ, senão 1. FRd = {f(red)} × 6,25 × {f(g.tf)}² × {f(yg)}/1100.",
                "5.7.2",
                grupo,
                p.enrijecer,
            )
        if Fi > 0:
            C = 0.66 if e >= g.d / 2 else 0.33
            u = ln / g.d
            B = 3 * u if C == 0.66 or u <= 0.2 else 4 * u - 0.2
            Rw = C * g.tw**2 * (1 + B * (g.tw / g.tf) ** 1.5) * sqrt(E * yg * g.tf / g.tw) / GA / 1000
            local = min(local, Rw)
            add(
                lado + " · enrugamento",
                Fi,
                Rw,
                "kN",
                "FRd = C tw² [1 + B (tw/tf)^(1,5)] √(E fy tf/tw)/(10³ γa1)",
                f"C = 0,66 se e ≥ dᵥ/2 ou 0,33 se menor. u = ℓn/dᵥ = {f(u)}. B = 3u, salvo C = 0,33 e u > 0,2, quando B = 4u − 0,2. "
                f"FRd = {f(C)} × {f(g.tw)}² × [1 + {f(B)} × ({f(g.tw)}/{f(g.tf)})^(1,5)] × √(200000 × {f(yg)} × {f(g.tf)}/{f(g.tw)})/1100.",
                "5.7.4",
                grupo,
                p.enrijecer,
            )
        if p.enrijecer:
            passo(
                lado + " · par de chapas",
                f"ΔF = máx(0, |F| − mín FRd local) = máx(0, {f(abs(Fi))} − {f(local)}) = {f(max(0.0, abs(Fi) - local))} kN. "
                "Por opção conservadora, o par e seus filetes são dimensionados para |F| integral. Os índices da viga sem reforço são informativos. Não há soma de capacidades.",
            )

    grupo = "Painel de alma"
    lam, lp, lr, cv, Rv = painel(g, yg)
    nv = k.nv or abs(T)
    if k.nv and 2 * k.nv < abs(T) - 1e-8:
        avisos.append(
            "O axial indicado para a viga é menor que metade da ação tangencial. Verifique o equilíbrio. Usou-se |T| no painel."
        )
        nv = abs(T)
    ratio = 1000 * nv / (g.area * yg)
    if ratio >= 1.4:
        raise ValueError(
            f"{k.nome} · N da viga ≥ 1,4 Npl. A expressão de resistência do painel não é positiva. Reveja o perfil e os esforços."
        )
    red = min(1.0, 1.4 - ratio)
    passo(
        "Alma entre as duas forças",
        f"Modelo de ligação similar com funções trocadas. Vv é a força do balanço direito, positiva na normal ascendente. "
        f"V no painel = Vv + Fd = {f(k.vv)} + ({f(fd)}) = {f(k.vv + fd)} kN. "
        f"λ = hᵥ/twᵥ = {f(lam)}. kv = 5,34, sem aumento pelos pares. λp = 1,10 √(kv E/fy) = {f(lp)}. "
        f"λr = 1,37 √(kv E/fy) = {f(lr)}. Cv = 1 até λp, λp/λ até λr e 1,24 (λp/λ)² acima. Cv = {f(cv)}. "
        f"Npl = Ag fy/1000 = {f(g.area)} × {f(yg)}/1000 = {f(g.area * yg / 1000)} kN. "
        f"Nv de cálculo = {f(nv)} kN. A entrada zero adota |T| para o balanço livre de axial. Caso contrário usar o maior módulo axial ao lado do painel, já incluindo a transferência tangencial.",
    )
    add(
        "Painel · cisalhamento",
        k.vv + fd,
        Rv * red,
        "kN",
        "VRd = 0,60 dᵥ twᵥ fy Cv mín(1, 1,4 − Nv/Npl)/(10³ γa1)",
        f"VRd = 0,60 × {f(g.d)} × {f(g.tw)} × {f(yg)} × {f(cv)} × mín(1, 1,4 − {f(ratio)})/1100.",
        "5.4.3 e 5.7.7 por analogia",
        grupo,
    )
    add(
        "Viga · axial de referência",
        nv,
        g.area * yg / GA / 1000,
        "kN",
        "Nv ≤ Ag fy/(10³ γa1)",
        f"NRd = {f(g.area)} × {f(yg)}/1100. Conferir estabilidade e interação no modelo global.",
        "Escoamento bruto",
        grupo,
    )
    if p.enrijecer:
        grupo = "Enrijecedores"
        add(
            "Enrijecedores · largura",
            r["bmin"],
            p.b,
            "mm",
            "b ≥ bfᵥ/3 − twᵥ/2",
            f"b mín. = {f(g.bf)}/3 − {f(g.tw)}/2.",
            "5.7.9.5",
            grupo,
        )
        add(
            "Enrijecedores · espessura",
            r["tmin"],
            p.t,
            "mm",
            "t ≥ máx(tfᵥ/2, b/16)",
            f"t mín. = máx({f(g.tf)}/2, {f(p.b)}/16).",
            "5.7.9.5",
            grupo,
        )
        H = g.d - 2 * g.tf
        Lf = p.b - p.c
        Lw = H - 2 * p.c
        An = 2 * Lf * p.t
        Ag = 2 * p.b * p.t
        compressao = max(0, fd, fe)
        tracao = max(0, -fd, -fe)
        passo(
            "Seção de um par",
            f"Chapas simétricas soldadas às duas mesas e à alma. Altura H = dᵥ − 2 tfᵥ = {f(H)} mm. "
            f"Ag = 2 b t = {f(Ag)} mm². An = 2 (b − c) t = {f(An)} mm². "
            f"Tração máxima = {f(tracao)} kN. Compressão máxima = {f(compressao)} kN. Sem contato por ajuste.",
        )
        if tracao > 0:
            add(
                "Enrijecedores · tração",
                tracao,
                min(Ag * ys / GA, An * us / GR) / 1000,
                "kN",
                "NRd = mín(Ag fy/γa1, An fu/γa2)/10³",
                f"NRd = mín({f(Ag)} × {f(ys)}/1,10, {f(An)} × {f(us)}/1,35)/1000.",
                "5.2 e 5.7.9.1",
                grupo,
            )
        if compressao > 0:
            # Adota-se o par sozinho, seção reduzida pelos recortes em toda a extensão.
            # Não se usa a faixa de alma de 5.7.9.4 para alegar estabilidade lateral da viga.
            Is = 2 * p.t * ((p.b + g.tw / 2) ** 3 - (p.c + g.tw / 2) ** 3) / 3
            Ne = pi**2 * E * Is / (0.75 * H) ** 2
            l0 = sqrt(An * ys / Ne)
            chi = 0.658 ** (l0**2) if l0 <= 1.5 else 0.877 / l0**2
            passo(
                "Compressão das chapas",
                f"Triagem adicional de flexão em torno do eixo da alma. Par solidário, seção recortada sem faixa colaborante da alma. "
                f"I = 2t [(b + twᵥ/2)³ − (c + twᵥ/2)³]/3 = {f(Is)} mm⁴. "
                f"Ne = π² E I/(0,75 H)² = {f(Ne / 1000)} kN. λ₀ = √(An fy/Ne) = {f(l0)}. "
                f"χ = 0,658 elevado a λ₀² até 1,5 e 0,877/λ₀² acima de 1,5. χ = {f(chi)}. "
                "Verificação complementar do par sem substituir as verificações de contenção lateral da viga.",
            )
            add(
                "Enrijecedores · compressão",
                compressao,
                chi * An * ys / GA / 1000,
                "kN",
                "NRd = χ An fy/(10³ γa1)",
                f"NRd = {f(chi)} × {f(An)} × {f(ys)}/1100.",
                "5.3 e 5.7.9.2 · controle adicional",
                grupo,
            )
            add(
                "Enrijecedores · esbeltez",
                p.b / p.t,
                0.56 * sqrt(E / ys),
                "–",
                "b/t ≤ 0,56 √(E/fy)",
                f"{f(p.b)}/{f(p.t)} ≤ 0,56 √(200000/{f(ys)}). Se excedido, redimensionar a chapa. Sem área efetiva reduzida.",
                "Triagem de chapa em balanço",
                grupo,
            )
        passo(
            "Filetes dos dois enrijecedores",
            f"Em cada interface trabalham quatro linhas. Lf = b − c = {f(Lf)} mm por linha e por mesa. Lw = H − 2c = {f(Lw)} mm na alma. "
            "Para as linhas longitudinais, β = máx(0,6, mín(1, 1,2 − 0,002 Lw/d)) até 300 d, depois β = 180 d/Lw. "
            f"τb das chapas = {f(resistente_corte(p.aco_chapa))} MPa. Cada caminho é conferido para a força integral sem somar as duas mesas.",
        )
        for titulo, L, betaL in (("mesas", Lf, 1.0), ("alma", Lw, beta(Lw, p.de))):
            d = min(p.de, L / 4)
            area = 4 * betaL * L * d / sqrt(2)
            tb = min(resistente_corte(p.aco_chapa), resistente_corte(p.aco_viga))
            add(
                "Par · filetes nas mesas" if titulo == "mesas" else "Par · filetes na alma",
                F,
                area * fwrd / 1000,
                "kN",
                "FRd = 4 L β d* τw,Rd/(10³ √2)",
                f"d* = mín({f(p.de)}, {f(L)}/4) = {f(d)} mm. FRd = 4 × {f(L)} × {f(betaL)} × {f(d)} × {f(fwrd)}/(1000 √2).",
                REF_W,
                grupo,
            )
            # Teste no metal de base ao longo das faces de fusão e na própria chapa,
            # sem contar a mesma espessura duas vezes.
            # Na face junto à mesa o esforço é normal à seção recortada
            # (ver tração e compressão do par). Na alma há cisalhamento longitudinal.
            qb = 4 * d * tb
            if titulo == "alma":
                qb = min(qb, 2 * p.t * resistente_corte(p.aco_chapa))
            add(
                "Par · metal-base junto à " + ("alma" if titulo == "alma" else "mesa"),
                F,
                qb * betaL * L / 1000,
                "kN",
                "FRd = β L mín(4d* τb,mín, 2t τb,chapa)/10³"
                if titulo == "alma"
                else "FRd = 4 L d* τb,mín/10³",
                f"FRd = {f(betaL)} × {f(L)} × mín(4 × {f(d)} × {f(tb)}, 2 × {f(p.t)} × {f(resistente_corte(p.aco_chapa))})/1000."
                if titulo == "alma"
                else f"FRd = 4 × {f(L)} × {f(d)} × {f(tb)}/1000.",
                "6.5.5 · controle adicional",
                grupo,
            )
    elif any(j.grupo == "Viga receptora" and j.u > 1 for j in itens):
        avisos.append(
            "A mesa ou a alma da viga excede o limite local. Ative os enrijecedores para comparar a alternativa com chapas."
        )
    return Resultado(k, itens, passos, avisos)


def calcular(p):
    """Mantém a solicitação original quando a força mínima alivia outro efeito."""
    from dataclasses import replace

    validar(p)
    saida = []
    for k in p.casos:
        saida.append(_avaliar(p, k, 1.0))
        R = hypot(k.n, k.v)
        if 0 < R < 45:
            saida.append(_avaliar(p, replace(k, nome=k.nome + " · 45 kN"), 45 / R))
    return saida
