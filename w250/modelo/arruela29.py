"""Arruela superior W250. Triagem local estática por haste, em N, mm e MPa.

As hipóteses de contato, flexão anular e distribuição na solda estão em
docs/ARRUELA_W250_R29.md. A arruela solta não recebe corte. Não há crédito
da fixação da borda na verificação de tração da arruela soldada.
"""
from math import hypot, isfinite, log, pi, sqrt

# ASTM A572 Gr.50, A36, E70 e F1554 Gr.55 com rosca no plano de corte.
_FY, _FU, _FYP, _FUP, _FW, _FUB = 345., 450., 250., 400., 485., 517.
_G1, _G2, _NU = 1.10, 1.35, .30
# db, Fmín e Fmáx da porca heavy hex em polegadas e posição do furo por Fmáx.
# ASME B18.2.2-2010, §§ 3.3, 3.4, 3.6, 3.8.1. Os dois últimos valores
# são as coordenadas positivas da haste no MEF em mm.
_SERIE = {
    "D32": (31.75, 1.938, 2.000, .04, 120., 185.),
    "D38": (38.10, 2.300, 2.375, .04, 120., 185.),
    "D44": (44.45, 2.662, 2.750, .06, 140., 210.),
}


def _positivo(x, *, zero=False):
    if isinstance(x, bool) or not isinstance(x, (float, int)) or not isfinite(x) or x < 0 or (not zero and x == 0):
        raise ValueError("Confira os esforços, a geometria e a perna do filete da arruela.")
    return float(x)


def _anel(a, b, c, nu=_NU):
    """Roark, Tabela 11.2, 1k. Limite de Tresca dos momentos × 4π/T.

    Na notação de Roark, raios a, b, r0 do livro valem c, a, b aqui.
    O anel de reação está em b. Ambas as bordas têm momento radial nulo.
    A translação vertical rígida do anel não afeta os momentos.
    """
    if not 0 < a < b <= c:
        raise ValueError("O furo da placa precisa estar integralmente coberto pela arruela.")
    ga = (2*(1+nu)*log(b/a) + (1-nu)*(b*b-a*a)/c**2) / (1-(a/c)**2)
    gb = ga*(a/b)**2 + (1-nu)*(1-(a/b)**2)
    return max(ga, gb)


def _furo(db, dfa, s, ta, fu, gamma):
    """Contato e rasgamento. Menor ligamento entre o furo e as quatro bordas."""
    return 2.4*db*ta*fu/gamma, 1.2*((s-dfa)/2)*ta*fu/gamma


def _tau(fy, fu):
    return min(.6*fy/_G1, .6*fu/_G2)


def calcular(r, T_N, V_N, *, soldada=False, perna=6.):
    """r é o resumo de um cenário. T_N e V_N são módulos não negativos.

    Os índices de resistência sem aplicação valem zero. O campo Ufuro_integral
    compara o furo com a capacidade plena da haste apenas para informação.
    """
    if type(soldada) is not bool or r["tipo"] not in _SERIE:
        raise ValueError("Use um dos três detalhes da W250 e indique se a arruela é soldada.")
    db, fmin, fmax, k, x, y = _SERIE[r["tipo"]]
    if abs(_positivo(r["diametro"]) - db) > 1.e-7:
        raise ValueError("Bitola incompatível com a porca pesada do detalhe selecionado.")
    s, ta, df, tp = (_positivo(r[n]) for n in ("arruela", "ta", "furo", "t"))
    T, V = (_positivo(u, zero=True) for u in (T_N, V_N))
    w = _positivo(perna) if soldada else 0.
    dfa = db+1.5
    if df <= dfa or ta > 100 or tp > 100:
        raise ValueError("Verifique o furo alargado e a faixa das espessuras do detalhe.")
    avisos = []

    # Cobertura da abertura e distância ao pilar em planta. Na montagem
    # soldada a arruela precisa ficar centrada no furo da placa. Solta, pode
    # acompanhar a haste até o fim de ambas as folgas, em qualquer sentido.
    delta = (dfa-db)/2
    desloc = 0. if soldada else (df-db)/2+delta
    a, b, c = dfa/2, df/2+desloc, s/2
    margem = (65. if r["tipo"] == "D44" else 50.)-c
    if c <= b or margem <= desloc:
        raise ValueError("A arruela pode descobrir o furo ou ultrapassar a borda da placa.")
    dm = (_positivo(r["d"], zero=True) if r.get("solda", "filetes") == "filetes" else 0.)
    rec = _positivo(r.get("recuo", 0), zero=True)
    dx, dy = x-c-74, y-c-133
    # Envoltórias retangulares do perfil e do filete exterior da mesa.
    afast = min(hypot(max(0., dx), max(0., dy)),
                hypot(max(0., dx+rec), max(0., dy-dm)))
    if afast <= 0:
        raise ValueError("A projeção da arruela coincide com o perfil ou seu filete.")

    # Círculo inscrito útil da face da porca, descontando posição e escareado.
    # O diâmetro interno excluído cobre a folga inteira do furo da arruela.
    de = (.95*fmin-k*fmax)*25.4
    di = max(1.08*db, dfa+2*delta)
    vertices = 25.4*fmax*(2/sqrt(3)+k)+2*delta
    if de <= di or vertices > s:
        raise ValueError("A porca pesada não dispõe da área de apoio prevista sobre a arruela.")
    area_n = pi*(de**2-di**2)/4
    # Área de apoio comum, limitada à coroa circular disponível para qualquer
    # sentido da excentricidade admitida. A pressão é uma média de referência.
    area_p = pi*(c*c-b*b)
    Tapoio = min(area_n*_FY, area_p*_FYP)/_G1
    Tpunc = pi*dfa*ta*_tau(_FY, _FU)
    g = _anel(a, b, c)
    mrd = _FY*ta**2/(6*_G1)
    Tflex = 4*pi*mrd/g
    if T > 0:
        avisos.append("Flexão em anel equivalente e pressão média. Confirmar assentamento, "
                      "posição da porca pesada e contato real. Sem crédito de engaste da arruela.")
    if desloc >= afast:
        avisos.append("No fim da folga, a arruela solta pode atingir o perfil ou o filete da mesa. "
                      "Rever a posição e o espaço de montagem.")

    # A haste com rosca no corte fornece a demanda mínima da solda. No furo
    # da arruela a solicitação é V, sem somar crédito pelo furo da placa.
    Fv = .45*pi*db**2/4*_FUB/_G2
    Vc, Vr = _furo(db, dfa, s, ta, _FU, _G2)
    Ve = V if soldada else 0.
    qsd = qrd = qmb = qcap = qacao = es = wmin = wmax = 0.
    udet = desloc/afast
    if soldada:
        # Projeção conservadora do pé até os cantos, sem bônus de direção.
        espaco = min(margem, max(dx, dy), max(dx+rec, dy-dm))
        tmin = min(ta, tp)
        wmin = 3. if tmin <= 6.3 else 5. if tmin <= 12.5 else 6. if tmin <= 19 else 8.
        wmax = min(ta if ta < 6.3 else ta-1.5, s/4, espaco)
        udet = max(wmin/w, w/wmax, 40/s, 5*tmin/s, 25/s)
        if udet > 1:
            avisos.append("Rever a perna, a extensão dos quatro filetes, a sobreposição ou o espaço disponível.")
        if Fv > min(Vc, Vr):
            avisos.append("O furo da arruela resiste a menos que a capacidade integral da haste. "
                          "Verificar pelo corte atuante. O filete mantém a exigência integral.")
        # Momento com a força real e pior orientação para o quadrado. A
        # capacidade integral é uma segunda situação de corte direto.
        es = tp/2+.75*ta
        I = 2*s**3/3
        qcap = Fv/(4*s)
        qacao = hypot(V/(4*s), V*es*s/(sqrt(2)*I))
        qsd = max(qcap, qacao)
        qrd = .60*_FW*w/(sqrt(2)*_G2)
        qmb = min(ta*_tau(_FY, _FU), tp*_tau(_FYP, _FUP))

    modos = {
        "Uflexao": ("Flexão da arruela", T/Tflex),
        "Upuncao": ("Punção sob a porca", T/Tpunc),
        "Uapoio": ("Apoio da porca e da arruela", T/Tapoio),
        "Ucontato": ("Contato no furo da arruela", Ve/Vc),
        "Urasgamento": ("Rasgamento da arruela", Ve/Vr),
        "Usolda": ("Filetes da arruela", qsd/qrd if soldada else 0.),
        "Umetal": ("Metal-base dos filetes da arruela", qsd/qmb if soldada else 0.),
        "Udetalhe": ("Geometria da arruela e dos filetes" if soldada else "Folga junto ao perfil", udet),
    }
    critico, u = max(modos.values(), key=lambda par: par[1])
    return dict(
        U=u, critico=critico, avisos=avisos, soldada=soldada, T_N=T, V_N=Ve,
        lado_mm=s, ta_mm=ta, dfa_mm=dfa, deslocamento_mm=desloc,
        cobre_mm=c-b, margem_mm=margem-desloc, afastamento_mm=afast,
        a_mm=a, b_mm=b, c_mm=c, g=g, braco_mm=b-a,
        m_sd_N=T*g/(4*pi), m_rd_N=mrd, Tflex_N=Tflex, Tpunc_N=Tpunc,
        area_porca_mm2=area_n, area_placa_mm2=area_p, Tapoio_N=Tapoio,
        Vcontato_N=Vc, Vrasgamento_N=Vr, Vrd_N=min(Vc, Vr), Fv_N=Fv,
        Ufuro_integral=Fv/min(Vc, Vr) if soldada else 0.,
        perna_mm=w, perna_min_mm=wmin, perna_max_mm=wmax,
        braco_solda_mm=es, qsd_N_mm=qsd, qrd_N_mm=qrd, qmetal_N_mm=qmb,
        qcap_N_mm=qcap, qacao_N_mm=qacao,
        **{k: valor for k, (_, valor) in modos.items()})
