"""Componentes da base Tipo 2. Unidades internas em N, mm e MPa."""
from math import ceil, pi
from .base_plate import DETAIL, detail_reference
from .base_analitica import ANCHORS, fmt
from .column_base_weld import cjp_resistance, type2_uplift_values
from .concrete_anchorage import PSI
from .concrete_headed import evaluate_headed
from .concrete_shear import evaluate_shear, aci_steel, interaction
from .models import Check, STEELS

CURRENT = "CJP contínua e arruelas dimensionadas"
LEGACY = "Geometria anterior · detalhe a confirmar"
SPEC = ("Pilar W ASTM A572 Gr.50, topo da placa e extremidade do pilar preparados para contato integral. "
        "Solda de penetração total na alma e nas mesas, consumível compatível E7018, sem chapa de espera remanescente. "
        "Hastes A36 com certificação simultânea F1554 Gr.36, porcas pesadas ASTM A563 A de acabamento compatível, "
        "roscas UNC com engajamento integral e sem protensão. Ponta inferior projetada uma bitola além da porca. Arruelas superiores A572 Gr.50. Graute integral curado.")
FOUNDATION = "O resultado termina na transferência ao concreto. O projeto global do bloco, sua armadura e o apoio da fundação são verificados no projeto civil."
DG = "AISC Design Guide 1, 3ª ed., §4.5.3, Tab. 4-3"
ACI = "ACI 318-19, capítulo 17 · concreto normal fissurado, condição B"
NBR = "ABNT NBR 8800:2024 corrigida 2025, §§6.2, 6.5 e 6.7"
# Máximo furo coberto, largura e espessura mínima da arruela, em polegadas.
DG_WASHER = {
    '3/4"': (1+5/16, 2, .25), '7/8"': (1+9/16, 2.5, .375),
    '1"': (1.875, 3, .375), '1 1/4"': (2.125, 3.5, .375),
    '1 1/2"': (2.375, 4, .375), '1 3/4"': (2.875, 4.5, .75),
    '2"': (3.25, 5, .75),
}


def dimensions(data):
    key = data['bolt']
    row = DETAIL[key]
    if data['detail'] == LEGACY:
        return row['a2'], row['washer_side'], row['washer_t']
    rod = ANCHORS[key.replace('"','″')]
    _, width, thick = DG_WASHER[key]
    return (max(row['a2'], ceil(4*rod.db)), max(row['washer_side'], ceil(25.4*width)),
            max(row['washer_t'], 25.4*thick))


def add_components(data, c, r, rods, nut, cone):
    pending = []
    g = r.geometry
    g['pendencias_tipo2'] = pending
    t = g['Ft_max']
    v = abs(c.V) if c.native_anchor_shear else 0.
    requested = bool(t or v)
    current = data['detail'] == CURRENT
    plate = STEELS[c.plate_steel]

    def add(key, label, sd, rd, unit, eq, values, ref=NBR):
        row = Check('p2_'+key, label, sd, rd, unit, ref, eq, values, '')
        r.checks.append(row)
        return row

    if not current:
        pending.append("Confirmar o detalhe de fabricação para verificar a união pilar–placa, as arruelas e as porcas.")
    else:
        p = c.column
        col = STEELS['ASTM A572 Gr.50']
        if max(p.tw,p.tf) > 50:
            pending.append("Seção espessa. Especificar e comprovar tenacidade do aço e do metal da solda.")
        fusion = cjp_resistance(p.clear,p.tw,c.tp,col.fy,plate.fy)
        # A extensão reta e a espessura menor limitam também a seção do metal-base.
        tau = 1.5*abs(c.V)/fusion['A_MB_mm2']
        f = min(plate.fy,col.fy)/1.10
        fr = min(plate.fu,col.fu)/1.35
        n = 0.
        if c.N > 0:
            # Ignorar concordâncias e comprimentos curvos na área de contato.
            area = 2*p.bf*p.tf+p.clear*p.tw
            n = c.N/area
            add('bearing_column','Contato da extremidade preparada do pilar',c.N,area*f,'N',
                'N ≤ (2 bf tf + hreto tw) mín(fy)/γa1',
                f'A = {fmt(area,2)} mm², σ = {fmt(n,3)} MPa, limite elástico = {fmt(f,2)} MPa.')
        if t:
            if 2*c.a2-p.tw > p.clear:
                pending.append("As faixas de tração do DG1 ultrapassam a alma reta. A união pilar–placa exige outra distribuição.")
            else:
                s = type2_uplift_values(c.N,c.a2,p.tw,p.clear,c.tp,col.fy,col.fu,plate.fy,plate.fu)
                n = 2*t/(s['b_eff_mm']*min(p.tw,c.tp))
                add('strip','Flexão transversal da placa entre haste e alma',
                    s['m_plate_Nmm_per_mm'],s['m_plate_Rd_Nmm_per_mm'],'N·mm/mm',
                    'm = Ti e / bef ≤ fy tp² / (4 γa1)',
                    f"e = {fmt(s['e_mm'],2)} mm, bef = 2e = {fmt(s['b_eff_mm'],2)} mm, Ti = {fmt(t/1000,3)} kN.",
                    'AISC DG1, exemplo 4.7-3, com resistência NBR')
                add('strip_shear','Corte transversal da faixa de placa',t/s['b_eff_mm'],
                    min(s['plate_strip_shear_yield_Rd_N_per_mm'],s['plate_strip_shear_rupture_Rd_N_per_mm']),
                    'N/mm','Ti / bef ≤ mín(0,6 fy tp / γa1, 0,6 fu tp / γa2)',
                    f"bef = {fmt(s['b_eff_mm'],2)} mm, tp = {fmt(c.tp,2)} mm.")
        if c.N or c.V:
            vn = min(f,fr)
            vt = min(.6*f,.6*fr,.6*485/1.35)
            add('union','Alma, solda CJP e metal-base na seção de fusão',n/vn+tau/vt,1.,'–',
                '|σ| / σRd + |τ| / τRd ≤ 1',
                f"Seção reta fundida A = {fmt(fusion['A_MB_mm2'],2)} mm². σ = {fmt(n,3)} MPa, "
                f"τ = 1,5 |V|/A = {fmt(tau,3)} MPa. Limites {fmt(vn,3)} e {fmt(vt,3)} MPa. "
                "Envelope linear elástico conservador. Todo o corte é atribuído à alma.")
        if t:
            dh, width, thick = DG_WASHER[data['bolt']]
            if DETAIL[data['bolt']]['df'] > 25.4*dh+1e-8:
                pending.append("O furo real excede o diâmetro de referência da arruela no DG1. Verificar a arruela à flexão sobre o furo.")
            g['arruela_axial'] = (25.4*dh,25.4*width,25.4*thick)
        if c.native_anchor_shear and c.washer_clearance>=0:
            u = g.get('upper_washer',{})
            if u.get('q_resultant_Npmm') is not None:
                z = u['q_resultant_Npmm']
                cap = min(.6*345*c.anchor_washer_t/1.1,.6*450*c.anchor_washer_t/1.35,
                          .6*plate.fy*c.tp/1.1,.6*plate.fu*c.tp/1.35)
                add('washer_metal','Arruela e placa junto aos quatro filetes',z,cap,'N/mm',
                    'qres ≤ mín(0,6 t fy/γa1, 0,6 t fu/γa2) nos dois metais-base',
                    f"qres = {fmt(z,3)} N/mm, ta = {fmt(c.anchor_washer_t,2)} mm, tp = {fmt(c.tp,2)} mm.")
            if t:
                hole = DETAIL[data['bolt']]['df']
                inner = c.db+1.5
                arm = (hole-inner)/2
                bend = pi*hole*345*c.anchor_washer_t**2/(4*1.10)
                add('washer_bending','Flexão da arruela soldada sobre o furo',t*arm,bend,'Nmm',
                    'MSd = Ti (df − dfa)/2; MRd = fy π df ta²/(4 γa1)',
                    f"Ti = {fmt(t/1000,3)} kN, braço = {fmt(arm,3)} mm, df = {fmt(hole,2)} mm; ta = {fmt(c.anchor_washer_t,3)} mm.",
                    'RISAConnection v14, General Reference, pp. 243–244 · setores radiais; resistência com γa1 da NBR')
                # Use the smaller opening perimeter rather than the larger nut bearing circle.
                punch = pi*inner*c.anchor_washer_t*min(.6*345/1.10,.6*450/1.35)
                add('washer_punch','Punção da arruela superior',t,punch,'N',
                    'VRd = π dfa ta mín(0,6fy/γa1, 0,6fu/γa2)',
                    f"Diâmetro conservador do perímetro = {fmt(inner,2)} mm; ta = {fmt(c.anchor_washer_t,3)} mm.",
                    'RISAConnection v14, punção da arruela; área de cisalhamento e resistências NBR §6.5')
            if v:
                pending.append("Verificar o caminho do corte na placa perfurada entre a alma do W e o contorno das arruelas soldadas, incluindo o momento local da haste. O índice da ancoragem já inclui tração e corte.")
    limits = detail_reference(c)
    for axis,real in [('Nb',c.block_xmax-c.block_xmin),('Bb',c.block_ymax-c.block_ymin),('Ab',c.block_h)]:
        add('geom_'+axis,'Dimensão do bloco · '+axis,limits[axis],real,'mm',
            'Dimensão real ≥ mínimo geométrico da Tabela 18 corrigida',
            f"Mínimo {fmt(limits[axis],1)} mm, projeto {fmt(real,1)} mm.",NBR)
    add('geom_spacing','Passo mínimo dos chumbadores sem protensão',4*c.db,c.a2,'mm',
        's ≥ 4 db',f"s = {fmt(c.a2,2)} mm, db = {fmt(c.db,3)} mm.",ACI+' §17.9.2')
    # 76.2 mm envelopes common cast-in cover cases. Use clear cover to nut.
    cover = min(min(c.block_xmax,c.block_ymax)-c.a-nut['corners_max']/2,
                c.block_h-c.hef-nut['height']-c.db)
    add('geom_cover','Cobrimento livre adotado para a montagem enterrada',76.2,cover,'mm',
        'cmín ≥ 76,2 mm',f"Faces laterais e fundo, incluindo projeção inferior especificada de uma bitola. cmín = {fmt(cover,2)} mm.",
        'Critério conservador do detalhe · ACI 318-19 §§17.9 e 20.5')
    if not requested:
        g['ancoragem_aci'] = "Sem solicitação de tração ou corte nos chumbadores."
        return
    if c.fck>10000*PSI or c.hef>25*25.4:
        pending.append("Concreto ou embutimento fora do domínio implementado para a ancoragem ACI (10.000 psi e 25 pol.).")
        g['ancoragem_aci'] = "Fora do domínio de cálculo."
        return
    bounds = (c.block_xmin,c.block_ymin,c.block_xmax,c.block_ymax)
    summary = []
    tensile = []
    shear = []
    if cone:
        tensile.extend(dict(demand=x.demand,resistance=x.resistance)
                        for x in r.checks if x.id in ('p2_cone','p2_pullout'))
    if t:
        proof = 75000*PSI
        add('nut','Compatibilidade da porca pesada com a haste A36',400.,proof,'MPa',
            'fu mínimo da haste ≤ tensão mínima de prova da porca pesada',
            f"400 MPa ≤ {fmt(proof,2)} MPa para acabamento galvanizado. Engajamento integral e acabamento compatível.",
            'ASTM A563 Grade A heavy hex, UNC · requisito do detalhe')
        d = dict(family='buried_nut',bearing_area_ref='ASME B18.2.2, heavy hex',effective_area_qualified=True,
                 detail_confirmed=True,detail_ref='Porca pesada, concretagem direta em prisma íntegro.',
                 intact_concrete=True,actual_available_bearing_area=nut['area'])
        side = evaluate_headed(rods,bounds,c.hef,c.fck,nut['area'],d)['sideface']
        if side['checks']:
            worst = max(side['checks'],key=lambda x:x['ratio'])
            add('sideface','Ruptura lateral do concreto · '+', '.join(worst['ids']),
                worst['demand'],worst['resistance'],'N','ϕNsb = ϕ Nsb,básico × fatores de borda e grupo',
                f"Grupo {', '.join(worst['ids'])}. Nnom = {fmt(worst['nominal']/1000,3)} kN. Abr = {fmt(nut['area'],2)} mm².",ACI+' §17.6.4')
            tensile.extend(side['checks'])
        if side['status'] in ('pending','invalid'):
            pending.extend(side['reasons'])
        if side['status']=='not_applicable':
            summary.append("Ruptura lateral dispensada pelo critério hef ≤ 2,5 ca1.")
        elif side['status']=='calculated':
            summary.append("Ruptura lateral verificada nas faces suscetíveis.")
        else:
            summary.append("Ruptura lateral fora do domínio integral do modelo.")
    else:
        summary.append("Tração nula nas quatro hastes.")
    if v:
        by_mode = {'breakout':[], 'pryout':[]}
        for desc,mode,sign in [('quatro hastes','equal_four',0),('linha dianteira','near_row',1),('linha oposta','documented',-1)]:
            dist = dict(mode=mode,qualified=True,reference='DG1 §4.3.3, duas linhas simétricas.',
                        parallel_model='virtual_perpendicular',optional_envelope=True)
            if sign<0:
                dist['forces']={a['id']:v/2 if a['x']*c.V<0 else 0. for a in rods}
            route=evaluate_shear(rods,bounds,c.hef,c.fck,c.block_h,c.db,c.V,dist)
            for modekey in by_mode:
                sub=route[modekey]
                if sub['status'] not in ('not_demanded','calculated'):
                    pending.extend(sub.get('reasons') or route.get('reasons') or [desc+' fora do domínio ACI.'])
                by_mode[modekey].extend((a,desc) for a in sub['checks'])
        for key,label,eq in [('breakout','Ruptura de borda ao corte','ϕVcb = 0,70 (AVc/AVco) ψec ψed ψh kpar Vb'),
                             ('pryout','Arrancamento por alavanca (pryout)','ϕVcp = 0,70 kcp Ncp')]:
            if by_mode[key]:
                w,desc = max(by_mode[key],key=lambda pair:pair[0]['ratio'])
                shear.extend(a for a,_ in by_mode[key])
                vals = (f"AVc/AVco = {fmt(w['area']/w['area0'],4)}, Vb = {fmt(w['vb']/1000,3)} kN, "
                        f"ψec = {fmt(w['psi_ec'],3)}, ψed = {fmt(w['psi_ed'],3)}, ψh = {fmt(w['psi_h'],3)}, kpar = {fmt(w['parallel_factor'],1)}"
                        if key=='breakout' else f"kcp = {fmt(w['kcp'],1)}, Ncp = {fmt(w['ncp']/1000,3)} kN")
                add(key,label,w['demand'],w['resistance'],'N',eq,
                    f"{desc}, {', '.join(w['ids'])}. {vals}.",ACI+(' §17.7.2' if key=='breakout' else ' §17.7.3'))
        summary.append("Corte nas hastes. Envoltória da divisão em quatro, da linha dianteira e da oposta, incluindo bordas paralelas.")
        group=g.get('anchor_shear',{})
        if group.get('rods'):
            rd=min(a['rd'] for a in group['rods'])
            add('leading','NBR · duas hastes mobilizadas na linha de borda',v,2*rd,'N',
                '|V| ≤ 2 mín(VRd,i)',f"VRd,i = {fmt(rd/1000,3)} kN. Conferência adicional à soma das quatro hastes.",NBR+' · DG1 §4.3.3')
    else:
        summary.append("Corte nulo nas hastes. Borda ao corte e pryout sem solicitação.")
    thread=ANCHORS[data['bolt'].replace('"','″')].threads_inch
    area=pi*(c.db-.9743*25.4/thread)**2/4
    steel=aci_steel(tension=t,shear=v/2,area_tension=area,area_shear=area,fy=250,fu=400)
    for row in steel['checks']:
        normal=row['id'].startswith('aci_tension')
        if not row['demand']:continue
        (tensile if normal else shear).append(row)
        add('steel_n' if normal else 'steel_v',row['label'],row['demand'],row['resistance'],'N',
            'ϕNsa = 0,65 Ase futa' if normal else 'ϕVsa = 0,60 × 0,80 × 0,60 Ase futa',
            f"Ase = π(db − 0,9743 × 25,4/n)²/4 = {fmt(area,2)} mm², n = {fmt(thread,1)} fios/pol., futa = 400 MPa.",ACI)
    if t and v and tensile and shear:
        res=interaction(tensile,shear)
        add('interaction','Interação da ancoragem · tração e corte',res['ratio'],1.,'–',
            'η = máx(βN, βV, (βN+βV)/1,2 se ambos > 0,20)',
            f"βN = {fmt(res['beta_N'],4)}, βV = {fmt(res['beta_V'],4)}. Envoltória dos índices individuais e de grupo.",ACI+' §17.8')
    g['ancoragem_aci']=' '.join(summary)
