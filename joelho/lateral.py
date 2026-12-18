"""Alma da viga e detalhe do apoio. ABNT NBR 8800:2024, 5.7.5, 5.7.8 e 5.7.9."""

from math import pi, sqrt

from .geometria import fmt, fora_do_dominio, rec
from .modelo import ACOS, excede


def _pares_aplicaveis(p):
    """Elegibilidade geométrica. Os controles de resistência continuam ativos."""
    if not p.enrijecer or fora_do_dominio(p):
        return False
    r = rec(p)
    return p.b >= r["bmin"] and p.t >= r["tmin"] and p.de >= r["de"]


def _apoio(p, pares, passo, pendencias, avisos):
    """A exigência de detalhe no apoio independe da carga e da dispensa de 5.7.5."""
    titulo = "Apoio da viga · 5.7.8"
    global_apoio = (
        "O projeto deve garantir o impedimento do giro longitudinal da viga no apoio (6.1.7). "
        "Confira como a contenção transmite os esforços à estrutura."
    )
    if p.apoio == "restrito":
        passo(
            titulo,
            "O projetista indicou restrição ao giro da viga em torno do eixo longitudinal ou ligação "
            "da alma a outra viga ou pilar. A exigência específica de 5.7.8 não se aplica. " + global_apoio,
        )
        return
    if pares:
        passo(
            titulo,
            "Adotam-se pares de altura total, soldados à alma e a ambas as mesas, inclusive para a hipótese "
            "de apoio inicialmente livre à torção e alma sem ligação direta. Verificar as dimensões e os "
            "filetes. Esse detalhe não dispensa 5.7.5. " + global_apoio,
        )
        avisos.append(global_apoio)
        return
    if p.apoio == "livre":
        detalhe = (
            "Sem restrição ao giro longitudinal e sem ligação da alma a outra viga ou pilar, são obrigatórios "
            "enrijecedores de altura total soldados à alma e a ambas as mesas."
        )
    else:
        detalhe = (
            "Confirme se o apoio restringe o giro longitudinal da viga ou se a alma é ligada a outra viga ou "
            "pilar. Na ausência de ambos, são obrigatórios enrijecedores de altura total soldados à alma e a "
            "ambas as mesas."
        )
    if p.enrijecer:
        detalhe += " Reveja as interferências e os mínimos dos pares e dos filetes informados."
    passo(titulo, detalhe + " " + global_apoio)
    pendencias.append(titulo + " · " + detalhe)


def verificar_lateral(p, fe, fd, add, passo, pendencias, avisos, E, ga):
    pares = _pares_aplicaveis(p)
    _apoio(p, pares, passo, pendencias, avisos)
    g = p.viga
    h, tw, tf = g.h, g.tw, g.tf
    forca = max(fe, 0) + max(fd, 0)
    titulo = "Flambagem lateral da alma"
    if not forca:
        passo(titulo, "Não há componente comprimindo a mesa da viga.")
        return
    if p.travado:
        passo(
            titulo,
            "Deslocamento lateral relativo das mesas impedido no nó conforme declarado pelo projetista. Dispensa por 5.7.5.1. Verificar o sistema de contenção conforme 4.12.",
        )
        return
    ramos = ("livre", "impedida") if p.rotacao == "incerta" else (p.rotacao,)
    limite = h * g.bf / (tw * (1.7 if p.rotacao == "livre" else 2.3))
    passo(
        titulo,
        f"Admite-se a mesa carregada comprimida, inclusive no binário. Soma conservadora das compressões no mesmo trecho, sem abater a tração. F = máx(0, Fₑ) + máx(0, Fd) = {fmt(forca, 4)} kN. "
        f"h = {fmt(h)} mm. Rotação {p.rotacao}. Na dúvida, envolvem-se os ramos aplicáveis. Para dispensa geométrica, ℓ < {fmt(limite, 3)} mm (limite aproximado).",
    )
    if not p.lb:
        pendencias.append(
            "Flambagem lateral da alma (5.7.5) · informe o maior trecho destravado das duas mesas que contém o nó ou confirme a contenção relativa no ponto da força."
        )
        return
    rho = h * g.bf / (tw * p.lb)
    cr = (32 if p.abaixo_mr else 16) * E
    passo(
        "Trecho destravado",
        f"ρ = (h/tw)/(ℓ/bf) = ({fmt(h)}/{fmt(tw)})/({fmt(p.lb)}/{fmt(g.bf)}) = {fmt(rho, 5)}. Cr = {int(cr / E)}E = {fmt(cr)} MPa. "
        "Usa-se 32E somente com |MSd| da viga abaixo de Mr (início do escoamento sem tensões residuais) em todas as combinações. Nos demais casos, 16E.",
    )
    for rot in ramos:
        livre = rot == "livre"
        lim, b = (1.70, 0.0) if livre else (2.30, 0.94)
        if p.lb < h * g.bf / (tw * lim):
            passo("Rotação " + rot, f"ρ > {fmt(lim)}. Dispensada por 5.7.5.3.")
            continue
        rd = cr * tw**3 * tf * (b + 0.37 * rho**3) / (1000 * ga * h * h)
        formula = "FRd = Cr tw³ tf (B + 0,37 ρ³)/(10³ γa1 h²)"
        conta = f"ρ ≤ {fmt(lim)}. FRd = {fmt(cr)} × {fmt(tw)}³ × {fmt(tf)} × ({fmt(b)} + 0,37 × {fmt(rho, 5)}³)/(1100 × {fmt(h)}²) = {fmt(rd, 4)} kN."
        # A escolha da alternativa independe do valor de U da alma sem reforço.
        # No ramo livre, a alma permanece ativa mesmo com pares de altura total.
        usar_pares = not livre and pares
        add(
            "Flambagem lateral da alma · rotação " + rot,
            forca,
            rd,
            "kN",
            formula,
            conta,
            "5.7.5.2 b" if livre else "5.7.5.2 a",
            "Viga sem reforço" if usar_pares else titulo,
            info=usar_pares,
        )
        if usar_pares:
            passo(
                "Rotação impedida · 5.7.5.4",
                "A ligação escolhida emprega pares de altura total soldados à alma e a ambas as mesas. "
                "Cada par com a faixa de alma é verificado para a força integral da linha comprimida, "
                "independentemente do índice da alma sem reforço. A resistência sem chapas para rotação "
                "impedida aparece apenas na comparação. As seções recortadas e os filetes mantêm verificações próprias.",
            )
            _pares(p, fe, fd, add, E, ga)
            continue
        if excede(forca / rd):
            avisos.append(
                "Rotação livre · prever contenção das duas mesas conforme 4.12 e 5.7.5.5. Só os pares não eliminam esse modo."
                if livre
                else "Rotação impedida · prever contenção da mesa tracionada conforme 4.12 ou pares adequados nas duas faces conforme 5.7.5.4."
            )


def _pares(p, fe, fd, add, E, ga):
    g = p.viga
    tw = g.tw
    fy = min(ACOS[p.aco_chapa][0], ACOS[p.aco_viga][0])
    for lado, z, F in (("Esq.", p.zona_e, fe), ("Dir.", p.zona_d, fd)):
        if F <= 0:
            continue
        # Limita-se a faixa para não duplicar a alma dos pares próximos.
        s = min((12 if z else 25) * tw, rec(p)["espacamento"])
        A = 2 * p.b * p.t + s * tw
        I = 2 * p.t * ((p.b + tw / 2) ** 3 - (tw / 2) ** 3) / 3 + s * tw**3 / 12
        Ne = pi**2 * E * I / (0.75 * g.h) ** 2
        lam = sqrt(A * fy / Ne)
        chi = 0.658 ** (lam**2) if lam <= 1.5 else 0.877 / lam**2
        add(
            lado + " · par e faixa de alma",
            F,
            chi * A * fy / (ga * 1000),
            "kN",
            "NRd = χ A fy/(10³ γa1), λ₀ = √(A fy/Ne)",
            f"Faixa s de 25tw interna ou 12tw próxima à ponta, limitada ao passo dos pares. s = {fmt(s)} mm. A = 2bt + s tw = {fmt(A)} mm². "
            f"I = 2t [(b + tw/2)³ − (tw/2)³]/3 + s tw³/12 = {fmt(I)} mm⁴. Ne = π² EI/(0,75h)² = {fmt(Ne / 1000)} kN. "
            f"fy mín. = {fmt(fy)} MPa. λ₀ = {fmt(lam, 5)}. χ = 0,658^(λ₀²) até 1,5 e 0,877/λ₀² acima. χ = {fmt(chi, 5)}. Exige também atender b/t, mínimos, recortes e filetes.",
            "5.7.5.4, 5.7.9.3–4 e 5.3",
            "Flambagem lateral da alma",
        )
