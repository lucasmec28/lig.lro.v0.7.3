"""R27 | Ruptura do concreto em tração, ACI 318-19 em unidades usuais dos EUA.

A interface usa kN, mm, mm² e MPa. Concreto normal fissurado, haste moldada
no local, porca pesada como cabeça, sem contribuição de armadura. Hipóteses,
limites e contas públicas em Tracao.md. Este módulo não aprova a ligação.
"""
from itertools import combinations
if __package__:
    from .bitolas import BITOLAS
else:
    from bitolas import BITOLAS
from math import fsum, hypot, isfinite, pi, sqrt

IN = 25.4                         # mm
LBF = 4.4482216152605 / 1000.     # kN
PSI = 1000. * LBF / IN**2         # MPa
PHI = 0.70                        # tabelas 17.5.3(b) e (c)
FACES = ('-X', '+X', '-Y', '+Y')
# Envoltória de verificação de montagem, em polegadas. Porca heavy hex.
# Chaves = diâmetro. Valores = distância entre vértices e altura máximas.
_PORCAS = {round(b.db/IN,8): (b.vertices, b.altura) for b in BITOLAS.values()}
_PONTA = 10.   # mm abaixo da porca. Hipótese de estudo
_COB = 50.     # mm. Referência de estudo, sujeita ao projeto de durabilidade


def _numero(x, nome, positivo=False):
    x = float(x)
    if not isfinite(x) or (positivo and x <= 0):
        raise ValueError(f'Valor inválido de {nome}.')
    return x


def _mm(x):
    return f'{x:.4f}'.rstrip('0').rstrip('.').replace('.', ',')


def conferir_altura(h, hef, db):
    """Confere a montagem até a ponta. O cobrimento adicional é um aviso separado."""
    h = _numero(h, 'altura disponível de concreto', True)
    hef = _numero(hef, 'embutimento efetivo', True)
    db = _numero(db, 'diâmetro da haste', True)
    medidas = _PORCAS.get(round(db/IN, 8))
    esp = medidas[1]*IN if medidas else db
    limite = hef + esp + _PONTA
    if h < limite - 1.e-9:
        raise ValueError(
            f'A porca e a ponta da haste não cabem na altura informada de {_mm(h)} mm. '
            f'Faltam {_mm(limite-h)} mm. O modelo exige pelo menos {_mm(limite)} mm '
            f'para o embutimento de {_mm(hef)} mm, a porca de {_mm(esp)} mm '
            f'e a ponta de {_mm(_PONTA)} mm, ainda sem cobrimento inferior. '
            'Confira a altura disponível e o embutimento.')
    return medidas, esp, max(0., h-limite)


def _dados(hastes, bx, by, ex, ey):
    """Preserva os números de entrada quando disponíveis, inclusive para subgrupos."""
    x0, y0 = _numero(ex, 'ex'), _numero(ey, 'ey')
    pts = []
    for j, r in enumerate(hastes, 1):
        x = _numero(r['x_mm'], 'x') + x0
        y = _numero(r['y_mm'], 'y') + y0
        if abs(x) >= bx / 2 or abs(y) >= by / 2:
            raise ValueError('Eixo de haste fora da face superior do fuste.')
        pts.append((int(r.get('haste', r.get('id', j))), x, y, max(0., _numero(r['T_kN'], 'tração'))))
    if not 1 <= len(pts) <= 4 or len({(p[1], p[2]) for p in pts}) != len(pts):
        raise ValueError('Informe de uma a quatro hastes em posições distintas.')
    if len({p[0] for p in pts}) != len(pts):
        raise ValueError('Identificadores de hastes repetidos.')
    return tuple(pts)


def _bordas(pts, bx, by):
    return (bx/2 + min(p[1] for p in pts), bx/2 - max(p[1] for p in pts),
            by/2 + min(p[2] for p in pts), by/2 - max(p[2] for p in pts))


def _area(retangulos):
    """União exata de retângulos alinhados por faixas verticais disjuntas."""
    xs = sorted({x for x1, x2, y1, y2 in retangulos for x in (x1, x2)})
    area = 0.
    for a, b in zip(xs, xs[1:]):
        ys = sorted((y1, y2) for x1, x2, y1, y2 in retangulos if x1 <= a and b <= x2)
        fim = -float('inf')
        for y1, y2 in ys:
            area += (b - a) * max(0., y2 - max(fim, y1))
            fim = max(fim, y2)
    return area


def _nb(hef, fc):
    # ACI 318-19, 17.6.2.2.1 e 17.6.2.2.3. Não inserir MPa/mm nas constantes US.
    z = hef / IN
    k, a = (16., 5./3.) if 11 * IN <= hef <= 25 * IN else (24., 1.5)
    return LBF * k * sqrt(fc / PSI) * z**a, k, a


def _calcular(pts, bx, by, hef, fc):
    """Um conjunto de hastes tracionadas. Geometria de 17.6.2.1.1/2/4."""
    n = len(pts)
    if not n:
        raise ValueError('O grupo deve ter pelo menos uma tração positiva.')
    dist = _bordas(pts, bx, by)
    perto = [d for d in dist if d < 1.5 * hef]
    # Maior espaçamento das linhas em planta, conforme MNL-17(21), E21.
    s = max(max(p[j] for p in pts) - min(p[j] for p in pts) for j in (1, 2))
    z = min(hef, max(max(perto)/1.5, s/3.)) if len(perto) >= 3 else hef
    r = 1.5 * z
    livres = [(x - r, x + r, y - r, y + r) for i, x, y, t in pts]
    recortes = [(max(a, -bx/2), min(b, bx/2), max(c, -by/2), min(d, by/2))
                for a, b, c, d in livres]
    A0 = 9. * z**2
    Au = min(n * A0, _area(livres))
    A = min(Au, _area(recortes))
    # Registro didático à profundidade real. Estes valores não entram de
    # novo na resistência, pois a limitação a h' já foi aplicada acima.
    if z == hef:
        livre_real, area_real = Au, A
    else:
        r0 = 1.5 * hef
        reais = [(x-r0, x+r0, y-r0, y+r0) for i,x,y,t in pts]
        livre_real = min(n * 9. * hef**2, _area(reais))
        area_real = min(livre_real, _area([(max(a,-bx/2), min(b,bx/2),
                                           max(c,-by/2), min(d,by/2)) for a,b,c,d in reais]))
    if min(A, Au) <= 0:
        raise ValueError('Área projetada nula. Confira a geometria.')
    T = fsum(p[3] for p in pts)
    def ecc(j):
        centro = fsum(p[j] for p in pts) / n
        return abs(fsum((p[j] - centro) * p[3] for p in pts)) / T
    dx, dy = ecc(1), ecc(2)
    px, py = 1. / (1. + dx/r), 1. / (1. + dy/r)
    pe = min(1., 0.70 + 0.30 * min(dist) / r)
    Nb, k, a = _nb(z, fc)
    Ncb = Nb * (A/A0) * px * py * pe
    return dict(hastes=[p[0] for p in pts], n=n, T_kN=T, hef_mm=hef, hef_calc_mm=z,
                ca_mm=dict(zip(FACES, dist)), ca_min_mm=min(dist), n_bordas=len(perto),
                s_max_mm=s, ANc_mm2=A, ANco_mm2=A0, uniao_livre_mm2=Au,
                red_sobreposicao=Au/(n*A0), red_bordas=A/Au, red_area=A/(n*A0),
                ANc_real_mm2=area_real, ANco_real_mm2=9.*hef**2, uniao_real_mm2=livre_real,
                red_sobreposicao_real=livre_real/(n*9.*hef**2), red_bordas_real=area_real/livre_real,
                projecoes_mm=recortes, eNx_mm=dx, eNy_mm=dy,
                psi_ec_x=px, psi_ec_y=py, psi_ec=px*py, psi_ed=pe,
                kc_US=k, expoente=a, Nb_kN=Nb, Ncb_kN=Ncb, phi_Ncb_kN=PHI*Ncb,
                fracao_isoladas=Ncb/(n*_nb(hef, fc)[0]), U=T/(PHI*Ncb))


def cone(hastes, bx, by, hef, fck, ex=0, ey=0):
    """Resistência nominal de um grupo já selecionado. Pode ser usada em pryout.

    T_kN são os pesos positivos da resultante. Neste nível o chamador controla
    os subconjuntos, o agrupamento e, se pertinente, a regra de interação.
    """
    bx, by, hef, fck = [_numero(v, k, True) for k, v in
                        [('bx', bx), ('by', by), ('hef', hef), ('fck', fck)]]
    pts = _dados(hastes, bx, by, ex, ey)
    return _calcular(tuple(p for p in pts if p[3] > 0), bx, by, hef, min(fck, 10000*PSI))


def _componentes(pts, hef):
    """Componentes conexas das projeções quadradas à profundidade real."""
    outros = list(pts)
    while outros:
        fila = [outros.pop(0)]
        for a in fila:
            for b in outros[:]:
                if max(abs(a[1]-b[1]), abs(a[2]-b[2])) < 3 * hef:
                    fila.append(b)
                    outros.remove(b)
        yield tuple(sorted(fila))


def _cones(pts, hastes, bx, by, hef, fc):
    """Triagem numérica do cone na mudança de sinal da reação.

    A faixa é uma escolha do estudo, independente do ACI. Em N, usamos o
    piso da tolerância de compressão residual do MEF e a escala relativa
    do seu controle de equilíbrio. A tração remanescente é mantida quando
    a haste entra na projeção. No limite T → 0+, muda apenas a geometria.
    Nenhuma reação do MEF é ajustada. O corte usa cone() separadamente.
    """
    tol_N = max(.001, 1.e-7 * (1000. * max(p[3] for p in pts)))
    brutas = tuple(sorted(p for p in pts if p[3] > 0.))
    firmes = tuple(p for p in brutas if p[3] * 1000. > tol_N)
    # _dados trunca compressões em zero. Não promover uma compressão
    # significativa a uma haste de tração na faixa de incerteza.
    incertas = tuple(sorted(p for p, h in zip(pts, hastes)
                            if abs(float(h['T_kN'])) * 1000. <= tol_N)) if firmes else ()
    base = firmes or brutas
    cache = {}

    def calcular(sub):
        if sub not in cache:
            cache[sub] = _calcular(sub, bx, by, hef, fc)
        return cache[sub]

    cenarios = []
    critico = None
    for i in range(len(incertas) + 1):
        for incluir in combinations(incertas, i):
            ativas = tuple(sorted(base + incluir))
            grupos, extras = [], []
            for bloco in _componentes(ativas, hef):
                # Uma projeção sem demanda não define excentricidade.
                if not any(p[3] > 0 for p in bloco):
                    continue
                grupos.append(calcular(bloco))
                for n in range(1, len(bloco)):
                    for sub in combinations(bloco, n):
                        if any(p[3] > 0 for p in sub) and len(list(_componentes(sub, hef))) == 1:
                            extras.append(calcular(sub))
            if not incluir:
                grupos_ref, extras_ref = grupos, extras
            crit = max(grupos + extras, key=lambda c: c['U'], default=None)
            if crit and (critico is None or crit['U'] > critico['U']):
                critico = crit
            cenarios.append(dict(incluidas=[p[0] for p in incluir],
                                 ativas=[p[0] for p in ativas], bruto=ativas == brutas,
                                 critico=crit['hastes'] if crit else [],
                                 U_grupos=max((g['U'] for g in grupos), default=0.),
                                 U_cone=crit['U'] if crit else 0.))
    transicao = dict(tol_N=tol_N, significativas=[p[0] for p in firmes],
                     incertas=[p[0] for p in incertas], cenarios=cenarios)
    return grupos_ref, extras_ref, critico, transicao


def _lateral(pts, bx, by, hef, fc, area):
    """ACI 17.6.4. Duas hastes na mesma linha e junto à mesma face."""
    checks, pend = [], []
    for face, nome in enumerate(FACES):
        por_linha = {}
        for p in pts:
            dist = _bordas((p,), bx, by)
            ca = dist[face]
            if hef > 2.5 * ca:
                por_linha.setdefault(ca, []).append(p)

        def registrar(linha, ca, fator, tipo, ca2=None, s=0.):
            Nsb = 160. * (ca/IN) * sqrt(area / IN**2) * sqrt(fc/PSI) * LBF
            Nu = fsum(p[3] for p in linha)
            checks.append(dict(face=nome, tipo=tipo, hastes=[p[0] for p in linha],
                               ca1_mm=ca, ca2_mm=ca2, s_mm=s, fator=fator, T_kN=Nu,
                               Nsb0_kN=Nsb, Nsb_kN=Nsb*fator, phi_Nsb_kN=PHI*Nsb*fator,
                               U=Nu/(PHI*Nsb*fator)))
        for ca, linha in por_linha.items():
            eixo = 2 if face < 2 else 1
            for p in linha:
                ca2 = (by if face < 2 else bx)/2 - abs(p[eixo])
                # O teste da menor borda controla a haste de canto. A face
                # oposta ao eixo perpendicular é conferida separadamente.
                if ca2 >= ca:
                    registrar((p,), ca, min(1., (1.+ca2/ca)/4.), 'individual', ca2)
            if len(linha) == 2:
                s = abs(linha[1][eixo] - linha[0][eixo])
                if s < 6. * ca:
                    registrar(linha, ca, 1. + s/(6.*ca), 'linha', s=s)
        if len(por_linha) > 1:
            # Situação extrema. Sem extrapolar a regra para várias linhas.
            todos = [p for linha in por_linha.values() for p in linha]
            registrar(todos, min(por_linha), .5, 'triagem de duas linhas')
            pend.append(f'Duas linhas suscetíveis à ruptura lateral na face {nome}. '
                        'Conferir o conjunto. A triagem concentra as forças em uma haste de canto.')
    return checks, pend


def avaliar(hastes, bx, by, hef, fck, db, area_apoio, h, ex=0, ey=0):
    """Tração de quatro hastes nos vértices de um retângulo paralelo ao fuste.

    ex e ey deslocam o centro da placa para +X e +Y no fuste. h é a espessura
    de concreto disponível e hef chega à face superior da porca embutida.
    """
    bx, by, hef, fck, db, area, h = [
        _numero(v, k, True) for k, v in [('bx', bx), ('by', by), ('hef', hef),
        ('fck', fck), ('db', db), ('área de apoio', area_apoio), ('h', h)]]
    hastes = tuple(hastes)
    pts = _dados(hastes, bx, by, ex, ey)
    if len(pts) != 4 or any(len({p[j] for p in pts}) != 2 for j in (1, 2)):
        raise ValueError('Use quatro hastes nos cantos de um retângulo paralelo ao fuste.')
    medidas, esp, cobrimento = conferir_altura(h, hef, db)
    ca = min(_bordas(pts, bx, by))
    if ca <= db/2:
        raise ValueError('Haste intercepta a borda do concreto.')
    s = min(hypot(a[1] - b[1], a[2] - b[2]) for a, b in combinations(pts, 2))
    if s <= db:
        raise ValueError('Interferência entre hastes.')
    pend = []
    if db > 4*IN:
        pend.append('Diâmetro maior que 4 pol. Fora do domínio de 17.3.2.')
    if s + 1e-7 < 4*db:
        pend.append('Espaçamento menor que 4db. Rever o fendilhamento conforme 17.9.')
    fc = min(fck, 10000*PSI)
    if fck > fc:
        pend.append('Resistência do concreto limitada a 10 000 psi conforme 17.3.1.')
    if fck < 2500*PSI:
        pend.append('Concreto abaixo da referência estrutural de 2 500 psi.')
    raio_min = sqrt(area/pi + (db/2)**2)
    if medidas:
        raio = max(raio_min, medidas[0]*IN/2)
    else:
        raio = max(raio_min, db)
        pend.append('Dimensões da cabeça fora da série heavy hex estudada. Conferir a porca real.')
    if raio >= min(ca, s/2):
        pend.append('Verificar interferência geométrica da cabeça com o fuste ou a porca vizinha.')
    if ca - raio < _COB:
        pend.append('Recobrimento lateral insuficiente na triagem da porca inferior. '
                    'Conferir 50 mm de referência aos vértices.')
    if cobrimento < _COB - 1.e-9:
        pend.append('Altura insuficiente para o cobrimento de referência. '
                    f'Após a porca e a ponta, restam {_mm(cobrimento)} mm dos {_mm(_COB)} mm '
                    'previstos na triagem. Conferir o cobrimento de projeto.')

    grupos, extras, crit, transicao = _cones(pts, hastes, bx, by, hef, fc)
    T = max(p[3] for p in pts)
    Np = 8. * area * fc / 1000.
    brutas = tuple(p for p in pts if p[3] > 0.)
    lateral, revisar = _lateral(brutas, bx, by, hef, fc, area)
    modos = dict(cone=crit['U'] if crit else 0., arrancamento=T/(PHI*Np),
                 lateral=max((b['U'] for b in lateral), default=0.))
    det = dict(phi=PHI, fc_MPa=fc, ca_min_mm=ca, espacamento_min_mm=s,
               raio_porca_mm=raio, esp_porca_mm=esp, ponta_mm=_PONTA,
               cobrimento_lateral_mm=ca-raio, cobrimento_inferior_mm=cobrimento,
               cobrimento_ref_mm=_COB, sobra_abaixo_apoio_mm=h-hef,
               area_apoio_mm2=area, Tmax_kN=T, Np_kN=Np, phi_Np_kN=PHI*Np,
               U_cone_grupos=max((b['U'] for b in grupos), default=0.),
               grupos=grupos, subconjuntos=extras, cone_critico=crit,
               lateral=lateral, ativas=transicao['cenarios'][0]['ativas'], transicao=transicao)
    return dict(U=max(modos.values()), modos=modos, pendencias=pend+revisar, detalhes=det)
