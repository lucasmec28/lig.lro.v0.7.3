"""Nó de beiral. Equilíbrio no plano, grupo de filetes e componentes locais.

Não há MEF, contato nem redução de força por apoio direto. A reação do pilar
é aplicada à face inferior da viga. Esforços externos em kN, kN·m.
"""

from math import cos, degrees, hypot, pi, sin, sqrt

from .geometria import alertas, descricao_zona, fmt, posicao_resultante, rec, validar
from .lateral import verificar_lateral
from .modelo import ACOS, ELETRODOS, Item, Resultado, excede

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


def fluxo_mesa(Pcp, Vcp, e, comprimento):
    """Pico elástico por chapa, soma dos dois cordões em N/mm.

    Integrais em [-L/2, L/2]: qn = P/L + 12 Pe s/L³, qt = V/L.
    Resultantes P, V e momento Pe no centro da linha. O pico é em uma ponta.
    """
    return hypot(Pcp * (1 + 6 * abs(e) / comprimento), Vcp) / comprimento


def acoes_painel(p, k, P, T, passo, pendencias):
    """Equilíbrio na combinação real e nas duas hipóteses extremas para o incremento."""
    P0, T0, _, fd0 = forcas(p, k)
    v0 = k.vv + fd0
    nv0 = k.nv or abs(T0)
    if k.nv and 2 * k.nv < abs(T0) - 1e-8:
        pendencias.append(
            "Painel de alma · o maior módulo axial informado nos lados da viga é menor que |T|/2. "
            "Confira o equilíbrio do nó. Adotou-se |T| na combinação original para diagnóstico."
        )
        nv0 = abs(T0)
    passo(
        "Painel · equilíbrio original",
        f"Vv atua à direita, positivo na normal ascendente. À esquerda, Ve = −P₀ − Vv = {f(-P0 - k.vv)} kN. "
        f"V₀ = Vv + Fd,₀ = {f(k.vv)} + ({f(fd0)}) = {f(v0)} kN. "
        f"Nv,₀ = {f(nv0)} kN. A entrada Nv = 0 supõe axial nulo à direita e usa |T₀|. "
        "Para Nv positivo informe o maior módulo axial dos dois lados, já com a transferência tangencial.",
    )
    dp, dt = P - P0, T - T0
    if not (dp or dt):
        return abs(v0), nv0
    # Ao manter o corte à esquerda, o da direita recebe -ΔP. Na outra
    # extremidade do intervalo ele fica fixo. O máximo de |V| ocorre nos extremos.
    direita, esquerda = v0 + dp / 2, v0 - dp / 2
    vsd = max(abs(direita), abs(esquerda))
    nv = nv0 + abs(dt)
    passo(
        "Painel · envoltória com 45 kN",
        f"ΔP = P − P₀ = {f(dp)} kN. Para M constante, cada mesa recebe ΔP/2. "
        f"Com o corte direito fixo, V₀ + ΔP/2 = {f(direita)} kN. "
        f"Com o esquerdo fixo, V₀ − ΔP/2 = {f(esquerda)} kN. "
        f"VSd = máx dos módulos = {f(vsd)} kN. ΔT = T − T₀ = {f(dt)} kN. "
        f"Nv = Nv,₀ + |ΔT| = {f(nv)} kN. "
        "Envoltória analítica do projeto para repartição do incremento entre os dois lados, "
        "de 0 a 100%. Combina-se o maior corte com o limite superior axial por segurança. "
        "A seção 6.1.5.2 estabelece a força mínima. A repartição é hipótese da rotina.",
    )
    return vsd, nv


def interacao(m, n2, v4):
    """Índice proporcional à carga. A raiz positiva é única para esforços não nulos."""
    escala = max(m, sqrt(n2), sqrt(sqrt(v4)))
    if escala == 0:
        return 0.0
    lo, hi = escala, 3 * escala
    for _ in range(54):
        u = (lo + hi) / 2
        if m / u + n2 / u**2 + v4 / u**4 > 1:
            lo = u
        else:
            hi = u
    return hi


def _avaliar(p, k, fator):
    a, g = p.pilar, p.viga
    fy, fu = ACOS[p.aco_pilar]
    yg, _ = ACOS[p.aco_viga]
    ys, us = ACOS[p.aco_chapa]
    fw = ELETRODOS[p.eletrodo]
    r = rec(p)
    c = cos(p.alfa)
    P, T, fe, fd = forcas(p, k, fator)
    avisos = alertas(p)
    passos = []
    itens = []
    pendencias = []
    if not p.zonas_confirmadas:
        pendencias.append(
            "Confirme as duas faixas de extremidade para os perfis e a inclinação atuais. "
            "Os índices usam provisoriamente as faixas exibidas."
        )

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
    if k.n == k.v == k.m == 0:
        pendencias.append("Faltam esforços de projeto do pilar.")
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
    tc = a.tf / c
    Ac = 2 * a.bf * tc + a.tw * la
    Ic = a.bf * tc * p.z**2 / 2 + a.tw * la**3 / 12
    sigma_m = 1000 * abs(P) / Ac + 1e6 * abs(k.m) * xo / Ic
    sigma_a = 1000 * abs(P) / Ac + 1e6 * abs(k.m) * la / (2 * Ic)
    qm = tc * sigma_m / 2
    qa = hypot(a.tw * sigma_a / 2, 1000 * abs(T) / (2 * la))
    passo(
        "Seção ligada · controle adicional",
        f"Terceiro modelo por analogia ao CBCA, exemplo 5.12. Extensão à seção projetada no corte inclinado. tc = tfₚ/cos α = {f(tc)} mm. "
        f"Ac = 2 bfₚ tc + twₚ Lₐ = {f(Ac)} mm². Ic = bfₚ tc z²/2 + twₚ Lₐ³/12 = {f(Ic)} mm⁴. "
        f"σ(x) = 10³ |P|/Ac + 10⁶ |M| x/Ic. σ(xₒ) = {f(sigma_m)} MPa. σ(Lₐ/2) = {f(sigma_a)} MPa. "
        f"qcm = tc σ(xₒ)/2 = {f(qm)} N/mm. qca = √[(twₚ σ(Lₐ/2)/2)² + (10³ T/(2 Lₐ))²] = {f(qa)} N/mm. "
        "Em cada trecho adota-se o maior fluxo dentre os três modelos.",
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
        qgrupo = at * hypot(max(sb, el), sv)
        qc = qa if isweb else qm
        q = max(qgrupo, qc)
        binario = "0" if isweb else f"500 × {f(F)}/{f(area)}"
        add(
            label + " · garganta",
            q,
            at * fwrd,
            "N/mm",
            "q = máx{a √[máx(σb, σel)² + τ²], qc}, qRd = a τw,Rd",
            f"σb = {binario} = {f(sb)} MPa. σel = 10³ |P|/A + 10⁶ |M| x/I = {f(1000 * abs(P) / A)} + {f(1e6 * abs(k.m) * x / I)} = {f(el)} MPa para x = {f(x)} mm. "
            f"τ = {('1000 |T|/Aₐ' if isweb else '0')} = {f(sv)} MPa. q = máx({f(qgrupo)}, {f(qc)}) N/mm. qRd = {f(at)} × {f(fwrd)}.",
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
    grupo = "Pilar junto ao corte"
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
    for lado, Fi, zona in (("Esq.", fe, p.zona_e), ("Dir.", fd, p.zona_d)):
        m = 2.5 if zona & 1 else 5
        Ry = 1.10 * (m * raiz + ln) * yg * g.tw / GA / 1000
        passo(
            lado + " · ação localizada",
            f"{descricao_zona(zona)}. e representa a distância à ponta mais próxima. ℓn = tfₚ/cos α = {f(ln)} mm, sem espalhamento pelas soldas. "
            f"k = tfᵥ + rᵥ = {f(raiz)} mm. F = {f(Fi)} kN.",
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
            red = 0.5 if zona & 4 else 1.0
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
            C = 0.33 if zona & 2 else 0.66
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

    verificar_lateral(p, fe, fd, add, passo, pendencias, avisos, E, GA)
    grupo = "Painel de alma"
    if k.nv is None or k.vv is None:
        pendencias.append("Painel de alma · informe Nv e Vv da viga. Campos em branco não equivalem a zero.")
        passo(
            "Painel de alma",
            "Sem índice. Faltam os esforços da viga para calcular Vv + Fd e a influência de Nv.",
        )
    else:
        lam, lp, lr, cv, Rv = painel(g, yg)
        vsd, nv = acoes_painel(p, k, P, T, passo, pendencias)
        ratio = 1000 * nv / (g.area * yg)
        if ratio >= 1.4:
            raise ValueError(
                f"{k.nome} · N da viga ≥ 1,4 Npl. A expressão de resistência do painel não é positiva. Reveja o perfil e os esforços."
            )
        red = min(1.0, 1.4 - ratio)
        passo(
            "Alma entre as duas forças",
            f"Modelo de ligação similar com funções trocadas. VSd no painel = {f(vsd)} kN. "
            f"λ = hᵥ/twᵥ = {f(lam)}. kv = 5,34, sem aumento pelos pares. λp = 1,10 √(kv E/fy) = {f(lp)}. "
            f"λr = 1,37 √(kv E/fy) = {f(lr)}. Cv = 1 até λp, λp/λ até λr e 1,24 (λp/λ)² acima. Cv = {f(cv)}. "
            f"Npl = Ag fy/1000 = {f(g.area)} × {f(yg)}/1000 = {f(g.area * yg / 1000)} kN. "
            f"Nv de cálculo = {f(nv)} kN.",
        )
        add(
            "Painel · cisalhamento",
            vsd,
            Rv * red,
            "kN",
            "VRd = 0,60 dᵥ twᵥ fy Cv mín(1, 1,4 − Nv/Npl)/(10³ γa1)",
            f"VRd = 0,60 × {f(g.d)} × {f(g.tw)} × {f(yg)} × {f(cv)} × mín(1, 1,4 − {f(ratio)})/1100.",
            "5.4.3 e 5.7.7 por analogia",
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
        # Equilíbrio e interação no recorte. Pcp é a metade de F, sem rateio com a alma.
        Pcp = F * 500
        razao = 0.60 * p.b / (H - p.c)
        Vcp = Pcp * razao
        x_mesa = posicao_resultante(g, p.b, p.c)
        e = x_mesa - (p.c + Lf / 2)
        if F and r["sobreposicao"] > 0 and x_mesa > r["alcance"]:
            pendencias.append(
                "Transferência transversal · a linha de ação na mesa da viga fica fora da projeção "
                f"da mesa do pilar (x = {f(x_mesa)} mm, alcance = {f(r['alcance'])} mm desde a face da alma). "
                "Reveja a largura da chapa ou demonstre a transferência pela flexão transversal da mesa."
            )
        Z = p.t * Lf**2 / 4
        Acp = p.t * Lf
        fyd = ys / GA
        m1 = abs(Pcp * e) / (Z * fyd)
        n2 = (Pcp / (Acp * fyd)) ** 2
        v4 = (sqrt(3) * Vcp / (Acp * fyd)) ** 4
        R = 2 * hypot(Pcp, Vcp) / 1000
        U = interacao(m1, n2, v4)
        passo(
            "Equilíbrio de uma chapa no recorte",
            f"Por analogia a Mashayekh e Uang (2017). Pcp = 10³ F/2 = {f(Pcp)} N. Vcp = 0,60 b Pcp/(H − c) = {f(Vcp)} N. "
            f"bn = b − c = {f(Lf)} mm. e = 0,60 b H/(H − c) − (c + bn/2) = {f(e)} mm. A = bn t = {f(Acp)} mm². Z = t bn²/4 = {f(Z)} mm³. "
            f"fyd = fy/1,10 = {f(fyd)} MPa. Na mesa, R = 2 √(Pcp² + Vcp²)/10³ = {f(R)} kN. Na alma, F = {f(F)} kN. "
            "A posição da resultante na mesa equilibra o binário Vcp H. A força e o momento são verificados também nos filetes, sem aumento direcional.",
        )
        add(
            "Chapa · interação no recorte",
            U,
            1.0,
            "–",
            "μ = |Pcp e|/(Z fyd) + [Pcp/(A fyd)]² + [√3 Vcp/(A fyd)]⁴ ≤ 1",
            f"μ = {f(m1)} + {f(n2)} + {f(v4)} = {f(m1 + n2 + v4)}. O índice U é o inverso do multiplicador de carga que leva μ à unidade. "
            f"Resolução por bisseção de m/U + n²/U² + v⁴/U⁴ = 1, com m, n² e v⁴ iguais às parcelas acima. U = {f(U)}. Para ação nula, U = 0.",
            "UCSD, Eq. 1.10 adaptada · adicional",
            grupo,
        )
        passo(
            "Filetes dos dois enrijecedores",
            f"Em cada interface trabalham quatro linhas. Lf = b − c = {f(Lf)} mm por linha e por mesa. Lw = H − 2c = {f(Lw)} mm na alma. "
            "Para as linhas longitudinais, β = máx(0,6, mín(1, 1,2 − 0,002 Lw/d)) até 300 d, depois β = 180 d/Lw. "
            f"τb das chapas = {f(resistente_corte(p.aco_chapa))} MPa. Cada caminho é conferido para a força integral sem somar as duas mesas.",
        )
        # Por chapa na mesa. Duas faces paralelas, sem contar a mesa oposta.
        d = min(p.de, Lf / 4)
        tb = min(resistente_corte(p.aco_chapa), resistente_corte(p.aco_viga))
        q = fluxo_mesa(Pcp, Vcp, e, Lf)
        passo(
            "Mesa · fluxo elástico nos dois cordões de uma chapa",
            f"Sobreposição projetada com a mesa do pilar = {f(r['sobreposicao'])} mm por lado. "
            f"Do centro da solda para a borda, −Lf/2 ≤ s ≤ Lf/2. M₀ = Pcp e = {f(Pcp * e)} N·mm. "
            f"qn(s) = Pcp/Lf + 12 M₀ s/Lf³. Extremos em s = ±Lf/2 de "
            f"{f(Pcp / Lf * (1 - 6 * e / Lf))} e {f(Pcp / Lf * (1 + 6 * e / Lf))} N/mm. "
            f"qt = Vcp/Lf = {f(Vcp / Lf)} N/mm. qSd = máx √(qn² + qt²) = {f(q)} N/mm. "
            "Os dois filetes iguais dividem o fluxo. Modelo elástico de linha, sem redistribuição plástica "
            "nem fatores locais de entalhe. A mesma envoltória é exigida em cada ligação à mesa.",
        )
        add(
            "Par · filetes nas mesas",
            q,
            2 * d * fwrd / sqrt(2),
            "N/mm",
            "qSd = √{[Pcp (1 + 6 |e|/Lf)]² + Vcp²}/Lf. qRd = 2 d* τw,Rd/√2",
            f"Por chapa, d* = mín({f(p.de)}, {f(Lf)}/4) = {f(d)} mm. "
            f"qSd = √{{[{f(Pcp)} (1 + 6 × {f(abs(e))}/{f(Lf)})]² + {f(Vcp)}²}}/{f(Lf)} = {f(q)} N/mm. "
            f"qRd = 2 × {f(d)} × {f(fwrd)}/√2.",
            REF_W,
            grupo,
        )
        add(
            "Par · metal-base junto à mesa",
            q,
            2 * d * tb,
            "N/mm",
            "qSd = máx √(qn² + qt²). qRd = 2 d* τb,mín",
            f"Por chapa, qSd = {f(q)} N/mm. qRd = 2 × {f(d)} × {f(tb)} N/mm. "
            "Controle de fusão complementar à verificação da seção recortada.",
            "6.5.5 · controle adicional",
            grupo,
        )
        # Na alma, cisalhamento longitudinal centrado nas quatro linhas.
        dw = min(p.de, Lw / 4)
        betaL = beta(Lw, p.de)
        add(
            "Par · filetes na alma",
            F,
            4 * betaL * Lw * dw * fwrd / (1000 * sqrt(2)),
            "kN",
            "FRd = 4 Lw β d* τw,Rd/(10³ √2)",
            f"d* = mín({f(p.de)}, {f(Lw)}/4) = {f(dw)} mm. FRd = 4 × {f(Lw)} × {f(betaL)} × {f(dw)} × {f(fwrd)}/(1000 √2).",
            REF_W,
            grupo,
        )
        qb = min(4 * dw * tb, 2 * p.t * resistente_corte(p.aco_chapa))
        add(
            "Par · metal-base junto à alma",
            F,
            qb * betaL * Lw / 1000,
            "kN",
            "FRd = β Lw mín(4d* τb,mín, 2t τb,chapa)/10³",
            f"FRd = {f(betaL)} × {f(Lw)} × mín(4 × {f(dw)} × {f(tb)}, 2 × {f(p.t)} × {f(resistente_corte(p.aco_chapa))})/1000.",
            "6.5.5 · controle adicional",
            grupo,
        )
    elif any(j.grupo == "Viga receptora" and excede(j.u) for j in itens):
        avisos.append(
            "A mesa ou a alma da viga excede o limite local. Ative os enrijecedores para comparar a alternativa com chapas."
        )
    return Resultado(k, itens, passos, avisos, p, pendencias)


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
