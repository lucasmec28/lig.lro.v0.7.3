"""Planar oblique cut, local-to-plate loads and skewed weld geometry.

The positive angle rises away from the column. Plate x points away from
the column and plate y points down: eN=(cos a,-sin a), eV=(sin a,cos a).
Weld legs are measured ALONG the fusion faces (NBR 6.2.2.2b), not as the
perpendicular inspection dimension sometimes called w in AWS Annex A.
"""
import math

AWS = 'AWS D1.1/D1.1M:2020, 4.4.3 e Tabela 4.2'
PROCESSES = {'': 'Selecione o processo', 'SMAW': 'Eletrodo revestido · SMAW',
             'FCAW-S': 'Arame tubular autoprotegido · FCAW-S',
             'FCAW-G': 'Arame tubular com gás · FCAW-G',
             'GMAW': 'MIG/MAG · GMAW (exceto curto-circuito)'}
POSITIONS = {'': 'Selecione a posição', 'F/H': 'Plana ou horizontal · F/H',
             'V/OH': 'Vertical ou sobrecabeça · V/OH'}
LOAD_NOTE = ('Informe os esforços de cálculo já combinados e majorados nos eixos locais da barra: '
             'N paralelo ao eixo (positivo em tração; negativo em compressão) e V perpendicular à barra, '
             'no plano da alma. V positivo segue a seta V+ do croqui; negativo atua no sentido oposto. '
             'Confira o sinal no extremo da barra analisado: não copie automaticamente o sinal de uma '
             'reação de apoio ou de um eixo local do Robot com sentido diferente. Não decomponha antes '
             'de digitar: o app calcula as componentes na chapa. Momento externo nulo.')
ANGLE_NOTE = ('Ângulo em relação à horizontal, olhando da coluna para a barra: positivo sobe; '
              'negativo desce; zero é horizontal. Chapa vertical, paralela à mesa da coluna.')


def rotation(angle):
    if type(angle) not in (int, float) or not math.isfinite(angle) or abs(angle) >= 90:
        raise ValueError('Ângulo deve ser finito e estar estritamente entre −90° e +90°.')
    a=math.radians(angle)
    return math.cos(a), math.sin(a)


def plate_actions(angle, N, V):
    co,si=rotation(angle)
    return dict(N_plate=N*co+V*si, V_plate=V*co-N*si,
                N_from_N=N*co, N_from_V=V*si, V_from_N=-N*si, V_from_V=V*co)


def z_loss(dihedral, process, position):
    """None means not covered/information missing; never silently select a WPS."""
    if dihedral >= 60: return 0.
    if dihedral < 30: return None
    if process not in PROCESSES or position not in POSITIONS or not process or not position:
        return None
    if process=='GMAW' and position=='V/OH': return None
    # AWS D1.1:2020 Table 4.2, mm; checked against 2015 Table 2.2.
    if dihedral >= 45:
        return 3. if process=='SMAW' or position=='V/OH' else 0.
    if position=='F/H':return 3. if process=='FCAW-S' else 6.
    return 10. if process=='FCAW-G' else 6.


def weld_geometry(c):
    co,si=rotation(c.inclination)
    b=c.beam;ww=c.weld;wf=c.flange_weld_size
    root=max(0.,(b.d-2*b.tf-b.clear)/2)
    Lw=b.clear/co-2*ww
    Lo=b.bf-2*wf
    Li=max(0.,(b.bf-b.tw)/2-root-2*wf)
    wo=min(wf,c.overhang,Lo/4);wi=min(wf,Li/4)
    gw=min(ww,Lw/4)/math.sqrt(2)
    def segment(beta,w,L):
        z=z_loss(beta,c.weld_process,c.weld_position)
        # Missing process/position is a pending check, with no acute-side credit.
        a=max(0.,w*math.cos(math.radians(beta)/2)-(z or 0.)) if z is not None else 0.
        return dict(angle=beta,leg=w,length=L,z_loss=z,throat=a,area=a*L,qualified=z is not None)
    top=[segment(90-c.inclination,wo,Lo),segment(90+c.inclination,wi,Li)]
    bottom=[segment(90+c.inclination,wo,Lo),segment(90-c.inclination,wi,Li)]
    areas=[p[0]['area']+2*p[1]['area'] for p in (top,bottom)]
    if c.inclination==0: # retain the delivered arithmetic at zero angle
        areas=[(wo*Lo+2*wi*Li)/math.sqrt(2)]*2
    return dict(web_length=Lw,outer_length=Lo,inner_length=Li,
                web_area=2*gw*Lw,web_throat=gw,outer_leg=wo,inner_leg=wi,
                top=top,bottom=bottom,flange_areas=areas,flange_area=min(areas),
                qualified=all(s['qualified'] for p in (top,bottom) for s in p))


def row_components(c):
    """Areas in the TRUE section, allocated to vertical projected bands."""
    b=c.beam;co,_=rotation(c.inclination)
    bounds=[-c.ext_top]+[(a+d)/2 for a,d in zip(c.rows,c.rows[1:])]+[c.plate_depth+c.ext_bottom]
    Aw=b.area-2*b.bf*b.tf
    def overlap(lo,hi,a,d):return max(0.,min(hi,d)-max(lo,a))
    web=[];flange=[]
    for lo,hi in zip(bounds,bounds[1:]):
        lo*=co;hi*=co
        flange.append(b.bf*(overlap(lo,hi,0,b.tf)+overlap(lo,hi,b.d-b.tf,b.d)))
        web.append(Aw*overlap(lo,hi,b.tf,b.d-b.tf)/(b.d-2*b.tf))
    return web,flange


def inclined_assumptions(c):
    return [LOAD_NOTE,ANGLE_NOTE,
        'Corte plano na face da chapa, passando pelo eixo da barra e pelo centro do grupo. Sem excentricidade adicional nem momento externo. Projeções: dc=d/cosα; tfc=tf/cosα; hc=h/cosα; largura e espessura da alma inalteradas. Passo e sobras medidos na vertical da chapa.',
        'Transformação vetorial com sinal: Nch=N cosα+V senα; Vch=V cosα−N senα. Nch positivo afasta a chapa da coluna; Vch positivo é vertical para baixo. N e V originais verificam a barra e suas parcelas soldadas.',
        'Modelo nominal: N dividido entre alma e mesas por áreas reais; V exclusivamente na alma. Cada parcela é girada separadamente. Bandas tributárias recebem a parcela normal da alma e das mesas; parcelas positivas solicitam parafusos, negativas solicitam contato. Conservadoramente, não se cancela tração da mesa com compressão da alma, nem o inverso, mesmo dentro da mesma banda. Pressão de contato pela maior tensão normal comprimida de cada parte do corte.',
        'Cisalhamento dos parafusos uniforme, com Vch resultante. Cortes e flexão da chapa usam conservadoramente |Vch,alma|+2|Vch,mesa|, preservando forças internas mesmo quando suas componentes se cancelam na resultante. A alma da coluna recebe a soma dos módulos das parcelas normais.',
        'Filetes das mesas com pernas iguais medidas ao longo das faces de fusão, sem abertura nominal de raiz. Garganta geométrica a=w cos(ψ/2), com ψ=90°±α; subtrai-se a perda Z quando aplicável. Especificar as gargantas efetivas e preparar a borda obtusa no detalhamento de fabricação conforme AWS D1.1. Sem crédito à convexidade, penetração adicional ou ganho direcional.',
        'Soldas: '+PROCESSES.get(c.weld_process,c.weld_process)+'; '+POSITIONS.get(c.weld_position,c.weld_position)+'. Quando a perda Z é necessária e faltam dados ou não há cobertura, não há crédito ao lado agudo e a conclusão da solda permanece pendente.',
        'Interferências de montagem conferidas na projeção sobre a face da chapa. O raio de ferramenta é o envelope informado; comprimento de soquete, protrusão real de parafusos e acesso tridimensional devem ser conferidos no detalhamento.']
