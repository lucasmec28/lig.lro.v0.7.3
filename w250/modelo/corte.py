"""Corte local no concreto, ACI 318-19 (US), §§17.7.2–3.

Hastes pré-instaladas em retângulo 2 x 2, sem solda entre hastes e chapa.
Entradas em mm, MPa, kN. Concreto normal, fissurado, sem crédito de armadura.
As envoltórias adicionais e os limites do procedimento estão em Corte.md.
"""
from itertools import combinations, product
from math import fsum, hypot, isfinite, sqrt

IN = 25.4
KIP = 4.4482216152605  # kN
PSI = KIP / IN**2  # MPa por psi
PHI = 0.70  # Tabelas 17.5.3(b) e (c)


def _borda(c, largura, h, hef, fck, db, pontos, paralelo=False):
    """Uma faixa na face. pontos = [(id, coordenada transversal, corte positivo)].

    Largura é o comprimento da face. Coordenadas medidas desde o centro.
    A projeção de um par deve ser contínua antes da limitação de ca1.
    """
    pontos = sorted(pontos, key=lambda p: p[1])
    t1, t2 = pontos[0][1], pontos[-1][1]
    a, b = largura/2 + t1, largura/2 - t2
    s = t2 - t1
    if min(a, b, c) <= 0 or s > 3*c + 1.e-8 or len(pontos) not in (1, 2):
        raise ValueError("Faixa inválida para a projeção na face.")
    # 17.7.2.1.2. Uma dimensão livre >= 1,5 c torna o limite inoperante.
    ca = min(c, max(a/1.5, b/1.5, h/1.5, s/3.))
    r = 1.5*ca
    largura_proj = min(a, r) + s + min(b, r)
    av0 = 4.5*ca**2
    av = min(largura_proj*min(r, h), len(pontos)*av0)
    v = sum(p[2] for p in pontos)
    if v <= 0:
        raise ValueError("A faixa avaliada deve conter uma ação positiva.")
    # Resultante na direção normal à face, também usada como hipótese
    # de carga girada na verificação paralela de 17.7.2.1(c).
    ev = abs(sum(p[2]*(p[1] - (t1+t2)/2) for p in pontos)/v)
    pec = 1/(1+ev/r)
    ped = 1. if paralelo else min(1., .7+.3*min(a,b)/r)
    ph = max(1., sqrt(r/h))
    # 17.7.2.2.1. Sem benefício de solda à chapa. Unidades nativas da equação.
    le = min(hef, 8*db)
    base = sqrt(min(fck/PSI, 10000.))*(ca/IN)**1.5*KIP/1000.
    vb_a = 7*(le/db)**.2*sqrt(db/IN)*base
    vb_b = 9*base
    vb = min(vb_a, vb_b)
    vcb = (2. if paralelo else 1.)*(av/av0)*pec*ped*ph*vb
    return dict(hastes=sorted(p[0] for p in pontos), c_real_mm=c, ca1_mm=ca, ca2_mm=[a,b],
                s_trans_mm=s, ev_mm=ev, le_mm=le, largura_proj_mm=largura_proj,
                altura_proj_mm=min(r,h), Avc_mm2=av, Avco_mm2=av0, Vb_a_kN=vb_a,
                Vb_b_kN=vb_b, Vb_kN=vb, psi_ec=pec, psi_ed=ped, psi_c=1., psi_h=ph,
                fator_direcao=2. if paralelo else 1., phi=PHI, Vsd_kN=v,
                Vcb_kN=vcb, Vrd_kN=PHI*vcb, U=v/(PHI*vcb))


def _faces(anc, lados, h, hef, fck, db):
    """R17.7.2.1b. Verificações de frente e fundo por linha, inclusive isoladas."""
    for i, sentido in product((0,1), (1,-1)):
        j = 1-i
        face = ('+' if sentido>0 else '-') + 'XY'[i]
        coords = sorted({p[i] for _,p,_ in anc}, reverse=sentido>0)
        c1, c2 = [lados[i]/2-sentido*x for x in coords]
        sep = c2-c1
        trans = sorted({p[j] for _,p,_ in anc})
        # Verifica ambos os sentidos tangenciais, sem compensar sinais.
        for eixo,sg in ((i,sentido),(j,1),(j,-1)):
            paralelo = eixo != i
            modo = 'borda_paralela' if paralelo else 'borda_normal'
            direcao = ('+' if sg>0 else '-') + 'XY'[eixo]
            carga = {(p[i],p[j]): (num,max(0.,sg*v[eixo])) for num,p,v in anc}
            def linha(indice, fator=None):
                ps=[]
                for t in trans:
                    num, valor = carga[coords[indice],t]
                    if fator is not None:
                        valor = fator*sum(carga[x,t][1] for x in coords)
                    if valor>0:
                        ps.append((num,t,valor))
                return ps

            # Cenários de ruptura alternativos. Não somar reações de cenários distintos.
            casos = [('frente_real',c1,linha(0)), ('fundo_real',c2,linha(1)),
                     ('fundo_total',c2,linha(1,1.))]
            if sep<c1:
                casos.append(('frente_total',c1,linha(0,1.)))
            else:
                casos.append(('frente_metade',c1,linha(0,.5)))
            for caso, c, ps in casos:
                grupos = [[p] for p in ps]
                if len(ps)==2 and ps[1][1]-ps[0][1]<3*c:
                    grupos.append(ps)
                for g in grupos:
                    ret = _borda(c,lados[j],h,hef,fck,db,g,paralelo)
                    ret.update(face=face, direcao=direcao, caso=caso,
                               modo=modo, esp_linhas_mm=sep)
                    yield ret


def _conexo(grupo, hef):
    # Agrupar se as projeções 3hef x 3hef se sobrepõem. O vínculo é transitivo.
    visitados = {0}
    while True:
        novos = {j for j, q in enumerate(grupo) if j not in visitados and
                 any(max(abs(q[k]-grupo[i][k]) for k in ('x_mm','y_mm'))<3*hef
                     for i in visitados)}
        if not novos:
            return len(visitados)==len(grupo)
        visitados.update(novos)


def _pryout_vetorial(grupo, esforcos, nc, kcp, eixo=None):
    """Reconstituir a linha de ação das duas componentes do grupo ativo.

    O grupo e a geometria do cone não mudam. Somente a excentricidade e a
    demanda mudam em relação ao controle pela soma dos módulos da R11.
    """
    fx, fy = zip(*(esforcos[p['haste']] for p in grupo))
    if eixo == 0:
        fy = (0.,)*len(grupo)
    if eixo == 1:
        fx = (0.,)*len(grupo)
    vx, vy = fsum(fx), fsum(fy)
    v = hypot(vx, vy)
    cx = fsum(p['x_mm'] for p in grupo)/len(grupo)
    cy = fsum(p['y_mm'] for p in grupo)/len(grupo)
    # Se falta uma componente, a coordenada ao longo da força é livre.
    x = fsum(p['x_mm'] * (q/vy) for p,q in zip(grupo,fy)) if vy else cx
    y = fsum(p['y_mm'] * (q/vx) for p,q in zip(grupo,fx)) if vx else cy
    dx, dy = abs(x-cx), abs(y-cy)
    raio = 1.5*nc['hef_calc_mm']
    px, py = 1/(1+dx/raio), 1/(1+dy/raio)
    fator = px*py/nc['psi_ec']
    nom = nc['Ncb_kN']*fator
    # T_kN é a carga equivalente do cone para pryout, não a tração da haste.
    cone_v = dict(nc, T_kN=v, eNx_mm=dx, eNy_mm=dy, psi_ec_x=px, psi_ec_y=py,
                  psi_ec=px*py, Ncb_kN=nom, phi_Ncb_kN=PHI*nom,
                  fracao_isoladas=nc['fracao_isoladas']*fator, U=v/(PHI*nom))
    return dict(metodo='vetorial', caso='grupo' if eixo is None else 'fileira_'+'XY'[eixo],
                hastes=nc['hastes'], centroide_mm=[cx,cy],
                xR_mm=x, yR_mm=y, Vx_kN=vx, Vy_kN=vy, Vsd_kN=v, kcp=kcp,
                Ncp_kN=nom, Vcp_kN=kcp*nom, phi=PHI, Vrd_kN=PHI*kcp*nom,
                U=v/(PHI*kcp*nom), cone=cone_v)


def _pryout(anc, bx, by, hef, fck, vetor=False):
    if __package__:
        from .tracao import cone
    else:
        from tracao import cone
    kcp = 1. if hef < 2.5*IN else 2.
    if vetor:
        esforcos = {n:v for n,_,v in anc}
        for cargas in zip(*esforcos.values()):
            if min(cargas) < 0 < max(cargas):
                raise ValueError('O pryout vetorial requer cortes sem sentidos opostos no mesmo eixo.')
    # Ações equivalentes para o centro de carga do cone. Ensaiar subconjuntos
    # impede que uma haste pouco solicitada amplie artificialmente a área útil.
    elegiveis = [dict(haste=n,x_mm=x,y_mm=y,T_kN=hypot(*v))
                 for n,(x,y),v in anc if hypot(*v)>0.]
    for n in range(1,len(elegiveis)+1):
        for g in combinations(elegiveis,n):
            if not _conexo(g,hef):
                continue
            nc = cone(list(g),bx,by,hef,fck)
            nom = float(nc['Ncb_kN'])
            v = sum(p['T_kN'] for p in g)
            controle = dict(hastes=[p['haste'] for p in g], kcp=kcp, Ncp_kN=nom,
                            Vcp_kN=kcp*nom, phi=PHI, Vrd_kN=PHI*kcp*nom,
                            Vsd_kN=v, U=v/(PHI*kcp*nom), cone=nc)
            if vetor:
                controle['metodo'] = 'modulos'
                # Grupos físicos completos. Um subconjunto diagonal arbitrário
                # não é um novo grupo de vetores quando a terceira haste atua.
                vizinhos = [p for p in elegiveis if p not in g and _conexo((*g,p),hef)]
                if not vizinhos:
                    yield _pryout_vetorial(g, esforcos, nc, kcp)
                # Corte oblíquo em duas fileiras. Conferir cada componente
                # isolada também preserva o limite quando a outra tende a zero.
                if len(elegiveis) == 3 and len(g) == 2:
                    for eixo in (0,1):
                        if (all(esforcos[p['haste']][eixo] for p in g)
                                and not any(esforcos[p['haste']][eixo] for p in vizinhos)):
                            yield _pryout_vetorial(g, esforcos, nc, kcp, eixo)
            yield controle


def avaliar(hastes, bx, by, hef, fck, db, area_apoio, h, ex=0, ey=0, vetor=False):
    """Retorna índices de borda e pryout. T_kN e area_apoio não entram em V.

    Vx,Vy são as forças aplicadas ao concreto pelas hastes. Os deslocamentos
    ex,ey são somados às coordenadas dadas. Eixos do fuste paralelos à chapa.
    vetor=True inclui a resultante no pryout das distribuições da R29.
    """
    bx,by,hef,fck,db,h,ex,ey = map(float,(bx,by,hef,fck,db,h,ex,ey))
    if not all(isfinite(z) for z in (bx,by,hef,fck,db,h,ex,ey)) or min(bx,by,hef,fck,db,h)<=0:
        raise ValueError('Forneça dimensões e resistência positivas e finitas.')
    if h<=hef:
        raise ValueError('A altura do fuste deve exceder o embutimento efetivo.')
    if len(hastes)!=4:
        raise ValueError('O cálculo de corte exige quatro chumbadores em retângulo.')
    anc = []
    for n,a in enumerate(hastes,1):
        x,y,vx,vy = [float(a[k]) for k in ('x_mm','y_mm','Vx_kN','Vy_kN')]
        if not all(isfinite(z) for z in (x,y,vx,vy)):
            raise ValueError('Há valores não finitos nos chumbadores.')
        if min(bx/2-abs(x+ex),by/2-abs(y+ey))<=db/2:
            raise ValueError('A haste não cabe na seção do fuste.')
        anc.append((int(a.get('haste',n)),(x+ex,y+ey),(vx,vy)))
    xs,ys = [sorted({p[i] for _,p,_ in anc}) for i in (0,1)]
    if (len(xs)!=2 or len(ys)!=2 or len({p for _,p,_ in anc})!=4
           or len({n for n,_,_ in anc})!=4):
        raise ValueError('Exigem-se quatro posições distintas nos vértices de um retângulo alinhado ao fuste.')
    sep = min(xs[1]-xs[0],ys[1]-ys[0])
    if sep<=db:
        raise ValueError('Chumbadores fisicamente sobrepostos ou tangentes.')
    pendencias = []
    if sep<4*db-1.e-7:
        pendencias.append('Espaçamento entre eixos inferior a 4d para haste concretada sem torque. Conferir 17.9.')
    if db>4*IN:
        pendencias.append('Diâmetro acima de 4 pol., fora do domínio de 17.3.2.')
    bordas = list(_faces(anc,(bx,by),h,hef,fck,db))
    pryout = list(_pryout(anc,bx,by,hef,fck,vetor))
    u = lambda r: r['U']
    modos = {m:max((u(r) for r in bordas if r['modo']==m),default=0.)
             for m in ('borda_normal','borda_paralela')}
    modos['pryout'] = max(map(u,pryout),default=0.)
    det = dict(borda_critica=max(bordas,key=u,default=None),
               pryout_critico=max(pryout,key=u,default=None),
               bordas=bordas,pryout=pryout,fc_usado_MPa=min(fck,10000*PSI),
               fissurado=True,credito_armadura=False,phi=PHI,
               b_mm=bx,l_mm=by,h_mm=h,hef_mm=hef,db_mm=db,ex_mm=ex,ey_mm=ey)
    if vetor:
        det['pryout_vetorial'] = True
    return dict(U=max(modos.values()),pendencias=pendencias,modos=modos,detalhes=det)
