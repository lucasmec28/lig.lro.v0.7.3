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
        "roscas UNC com engajamento integral e sem protensão. Ponta inferior projetada uma bitola além da porca. Arruelas A572 Gr.50, também entre a face inferior da placa e a porca de nivelamento. Graute integral curado.")
FOUNDATION = "O resultado termina na transferência ao concreto. O projeto global do bloco, sua armadura e o apoio da fundação são verificados no projeto civil."
DG = "AISC Design Guide 1, 3ª ed., §4.5.3, Tab. 4-3"
ACI = "ACI 318-19, capítulo 17 · concreto normal fissurado, condição B"
NBR = "ABNT NBR 8800:2024 corrigida 2025, §§6.2, 6.5 e 6.7"
# ASME B18.2.2, porca hexagonal pesada. Altura mínima em polegadas,
# complementar à máxima de channel_upper_washer.nut_geometry.
MIN_NUT = {'3/4"':.710,'7/8"':.833,'1"':.956,'1 1/4"':1.187,
           '1 1/2"':1.433,'1 3/4"':1.679,'2"':1.925}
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

    layout = mounting(c,data,nut)
    g['montagem_tipo2'] = layout
    g['detalhe_tipo2'] = (
        f"Passo a₂ de {fmt(c.a2,1)} mm. Até a ponta inferior, de {fmt(layout['tip_min'],1)} a "
        f"{fmt(layout['tip'],1)} mm conforme a altura da porca. Conferir em fabricação. A Tabela 18 corrigida indica a₂ de {fmt(layout['a2'],1)} mm e "
        f"h₁ de {fmt(layout['h1'],1)} mm. A ancoragem usa o embutimento efetivo real e o modelo ACI. "
        "As dimensões fora da tabela não têm presunção de atendimento pelo item 6.7.1.5."
    )
    g['civil_tipo2'] = (
        f"Bloco · Tabela 18, nota h. Referência de armadura mínima Ø {fmt(layout['bar'],1)} mm, "
        f"S = {fmt(layout['spacing'],0)} mm. Conferir a distância dₐ entre eixos do chumbador e da armadura vertical "
        f"até {fmt(layout['da'],1)} mm. Para dₐ maior, recalcular a armadura mínima. Dimensionar pela NBR 6118."
    )
    g['roscas_tipo2'] = (
        f"Projeção superior h₂ de {fmt(layout['h2'],0)} mm. Para as porcas pesadas e uma bitola abaixo da porca enterrada, "
        f"prever roscas de pelo menos {ceil(layout['thread_top'])} mm acima e {ceil(layout['thread_bottom'])} mm abaixo. "
        f"Referências r₁ e r₂ de {fmt(layout['r1'],0)} e {fmt(layout['r2'],0)} mm. Conferir ajuste e tolerâncias."
    )
    if c.washer_clearance >= 0 and layout['clearance'] < -1.e-8:
        from .models import Issue
        r.issues.append(Issue('interference','A arruela intercepta a concordância estimada do perfil. Rever perfil ou bitola.',NBR))
    if current:
        add('geom_lower','Porca e arruela de nivelamento sob a placa',layout['lower_pack'],c.grout_t,'mm',
            'ta + hporca ≤ en',f"Arruela de {fmt(c.anchor_washer_t,3)} mm e porca de até {fmt(nut['height'],3)} mm. "
            "Conferir tolerâncias da montagem.",NBR+' · Tabela 18, nota d')
        if c.native_anchor_shear and c.washer_clearance >= 0:
            add('geom_toe','Arruela · espaço para filete junto à concordância',c.upper_washer.leg,layout['clearance'],'mm',
                'z ≤ g livre', f"Folga de {fmt(layout['clearance'],3)} mm com raio de concordância estimado "
                "a partir da altura reta da alma. Conferir o perfil fornecido.",'Montagem do conjunto')
        add('geom_stack','Projeção superior disponível para a montagem',layout['upper_pack'],layout['h2'],'mm',
            'en + tp + ta + hporca + db ≤ h₂',
            "Uma bitola de sobra acima da porca superior como critério de montagem.",'Detalhe adotado · Tabela 18')
        if requested and layout['tip_min']+1e-6 < layout['h1']:
            pending.append("A montagem não garante h₁ da Tabela 18 com a menor altura da porca. Os índices ACI usam o hef informado. "
                           "Validar a solução alternativa ou ajustar o comprimento do chumbador.")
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
        if (c.N or c.V) and not (t and 2*c.a2-p.tw > p.clear):
            vn = min(f,fr)
            vt = min(.6*f,.6*fr,.6*485/1.35)
            # Compensating local couple at the weld plane, absent on the friction route.
            mw = v*(c.tp/2+.75*c.anchor_washer_t)
            bending = 6*mw/(fusion['A_MB_mm2']*p.clear)
            add('union','Alma, solda CJP e metal-base na seção de fusão',(n+bending)/vn+tau/vt,1.,'–',
                '(|σN| + |σM|) / σRd + |τ| / τRd ≤ 1',
                f"Seção reta fundida A = {fmt(fusion['A_MB_mm2'],2)} mm². σN = {fmt(n,3)} MPa. M = {fmt(mw/1000,3)} kN·mm. σM = 6M/(A hreto) = {fmt(bending,3)} MPa. "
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
            if v:
                shear_checks(c, g, t, v, plate, add, pending)
        if t:
            hole = DETAIL[data['bolt']]['df']
            inner = c.db+1.5
            arm = (hole-inner)/2
            bend = pi*hole*345*c.anchor_washer_t**2/(4*1.10)
            add('washer_bending','Flexão da arruela superior sobre o furo',t*arm,bend,'Nmm',
                'MSd = Ti (df − dfa)/2; MRd = fy π df ta²/(4 γa1)',
                f"Ti = {fmt(t/1000,3)} kN, braço = {fmt(arm,3)} mm, df = {fmt(hole,2)} mm; ta = {fmt(c.anchor_washer_t,3)} mm.",
                'RISAConnection v14, General Reference, pp. 243–244 · setores radiais; resistência com γa1 da NBR')
            # Use the smaller opening perimeter rather than the larger nut bearing circle.
            punch = pi*inner*c.anchor_washer_t*min(.6*345/1.10,.6*450/1.35)
            add('washer_punch','Punção da arruela superior',t,punch,'N',
                'VRd = π dfa ta mín(0,6fy/γa1, 0,6fu/γa2)',
                f"Diâmetro conservador do perímetro = {fmt(inner,2)} mm; ta = {fmt(c.anchor_washer_t,3)} mm.",
                'RISAConnection v14, punção da arruela; área de cisalhamento e resistências NBR §6.5')
    limits = detail_reference(c)
    limits['Ab'] = layout['min_h']
    for axis,real in [('Nb',c.block_xmax-c.block_xmin),('Bb',c.block_ymax-c.block_ymin),('Ab',c.block_h)]:
        add('geom_'+axis,'Dimensão do bloco · '+axis,limits[axis],real,'mm',
            'Dimensão real ≥ mínimo geométrico da Tabela 18 corrigida',
            f"Mínimo {fmt(limits[axis],1)} mm, projeto {fmt(real,1)} mm."
            + (" Em Ab, adota-se o maior entre h₁ + 100, Nb mínimo e Nb de projeto." if axis=='Ab' else ""),NBR)
    add('geom_spacing','Passo mínimo dos chumbadores sem protensão',4*c.db,c.a2,'mm',
        's ≥ 4 db',f"s = {fmt(c.a2,2)} mm, db = {fmt(c.db,3)} mm.",ACI+' §17.9.2')
    # Adopted cover to the lower tip and the outside of the nut.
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

def mounting(c, data, nut):
    """Clear layout and tabular comparisons in millimetres, independent of loads."""
    ref = detail_reference(c)
    # Nb in the Ab expression is the project's actual longitudinal dimension.
    # Keep the minimum Nb in the envelope when that dimension itself fails.
    min_depth = max(ref['Ab'], data['block_l'])
    tip = c.hef + nut['height'] + c.db
    min_nut = 25.4*MIN_NUT[data['bolt']]
    tip_min = c.hef+min_nut+c.db
    thread_top = max(ref['r1'],ref['h2']-c.grout_t+c.anchor_washer_t+nut['height'])
    thread_bottom = ceil(max(ref['r2'],nut['height']+c.db))
    da = (min(tip_min,ref['h1'])-.5*(thread_bottom+c.db))/2
    g = c.washer_clearance
    root = max(0., (c.column.d-2*c.column.tf-c.column.clear)/2)
    if root:
        # At a quarter-circle rolled root the plate's inward corner must
        # stay outside the material arc joining web and flange.
        x = c.column.d/2 - c.column.tf - c.a - c.anchor_washer_side/2
        y = c.a - c.column.tw/2 - c.anchor_washer_side/2
        # Intersection of both equal offsets with the root arc. The far
        # corner of the box around the fillets is a conservative fit test.
        if abs(x-y) < root:
            from math import sqrt
            g = min(g,(x+y-2*root+sqrt(2*root*root-(x-y)**2))/2)
    return dict(min_l=ref['Nb'],min_b=ref['Bb'],min_h=min_depth,tip=tip,
                h1=ref['h1'],h2=ref['h2'],r1=ref['r1'],r2=ref['r2'],a2=ref['a2'],
                spacing_matches=ref['matches_spacing'],clearance=g,
                min_hef=ref['h1']-min_nut-c.db,tip_min=tip_min,
                thread_top=thread_top,thread_bottom=thread_bottom,
                upper_pack=c.grout_t+c.tp+c.anchor_washer_t+nut['height']+c.db,
                bar=ref['rebar_diameter'],spacing=ref['S'],da=da,
                max_hef=data['block_h']-76.2-nut['height']-c.db,
                lower_pack=c.anchor_washer_t+nut['height'])


def shear_checks(c, g, t, v, plate, add, pending):
    """Independent rod and nominal strip checks before the optional local panel."""
    # Equilibrated, symmetrical hypotheses tried by the ACI calculations:
    # each leading or trailing pair receives all V, or all four share it.
    # Largest individual demand is V/2 and V/2 crosses each half-plate.
    f = v/2
    arm = (c.tp+c.anchor_washer_t/2)/2
    m = f*arm
    area = pi*c.db**2/4
    z = c.db**3/6
    ft = t/area + m/z
    fv = f/area
    tn, vn = .75*.75*400, .75*.45*400
    ratio = (ft/tn)**2 + (fv/vn)**2
    add('rod_bending','Haste · tração, flexão local e corte',ratio,1.,'–',
        '(ft / ϕFnt)² + (fv / ϕFnv)² ≤ 1',
        f'Q = |V|/2 = {fmt(f/1000,3)} kN. M = Q (tp + ta/2)/2 = {fmt(m/1000,3)} kN·mm. '
        f'Z = db³/6 = {fmt(z,2)} mm³. A = πdb²/4 = {fmt(area,2)} mm². '
        f'ft = Ti/A + M/Z = {fmt(ft,2)} MPa. fv = Q/A = {fmt(fv,2)} MPa. '
        f'ϕFnt = {fmt(tn,1)} MPa e ϕFnv = {fmt(vn,1)} MPa.',
        'AISC DG1, 3ª ed., §4.3.3, equações 4-27 e 4-28. AISC 360, comentário C-J3-4a e Tabela J3.2.')
    # Sections parallel to V. The longitudinal cut through one row loses
    # two hole diameters. Restrict it to the portion attached to the web.
    h = c.column.clear
    d0 = c.upper_washer.base_hole+2
    bnet = c.B - 2*d0
    g['corte_local']=dict(arm=arm,m=m,rod_force=f,diameter=d0,web_length=h,
                          net_length=h-2*d0,net_width=bnet)
    if h < c.a2+c.anchor_washer_side+2*c.upper_washer.leg or min(h-2*d0,bnet)<=0:
        pending.append("O contorno das soldas ou os furos saem da faixa reta usada para a transferência. "
                       "Verificar a placa perfurada com a geometria real.")
        return
    ag = h*c.tp
    an = (h-2*d0)*c.tp
    add('plate_gross','Placa · corte na seção bruta de cada lado da alma',f,.6*plate.fy*ag/1.1,'N',
        '|V|/2 ≤ 0,60 fy Ag / γa1',f'Ag = hreto tp = {fmt(ag,2)} mm². '
        f'V por lado = {fmt(f/1000,3)} kN.',NBR+' · 6.5.5')
    add('plate_net','Placa · corte na seção líquida pelos dois furos',f,.6*plate.fu*an/1.35,'N',
        '|V|/2 ≤ 0,60 fu Anv / γa2',
        f'Anv = [hreto − 2 (df + 2)] tp = [{fmt(h,1)} − 2 × {fmt(d0,1)}] × {fmt(c.tp,2)} '
        f'= {fmt(an,2)} mm². As duas aberturas são descontadas mesmo com uma linha ativa.',
        NBR+' · 6.5.5 e 5.2.4')
    # Alternative block paths, with either one or two physical holes, from
    # either end of the web strip. Take V/2 at each candidate (pair envelope).
    # The clear distance to the physical free end is >= the strip end used.
    ant = (c.B-c.a2-d0)*c.tp/2
    if ant <= 0:
        pending.append("Ligamento transversal insuficiente para a verificação de rasgamento da placa.")
        return
    for count in (1,2):
        length = (h-c.a2)/2 + (count-1)*c.a2
        agv = length*c.tp
        anv = agv-(count-.5)*d0*c.tp
        rd = (min(.6*plate.fu*anv,.6*plate.fy*agv)+.5*plate.fu*ant)/1.35
        add('plate_block_'+str(count),'Placa · rasgamento lateral com '+('um furo' if count==1 else 'dois furos'),f,rd,'N',
            'Rd = [mín(0,60fu Anv, 0,60fy Agv) + 0,5fu Ant] / γa2',
            f'lv = {fmt(length,2)} mm. Agv = lv tp = {fmt(agv,2)} mm². '
            f'Anv = Agv − ({count} − 0,5) d₀ tp = {fmt(anv,2)} mm². '
            f'Ant = (B − a₂ − d₀) tp/2 = {fmt(ant,2)} mm². Cts = 0,5. '
            'Triagem na faixa de alma com a força de uma linha inteira distribuída entre os dois lados.',
            NBR+' · 6.5.6. Hipótese de faixa simétrica.')
    # The weld couple at the upper face already contains the rod bending
    # moment. Transferring to the midplane adds tp/2, not another rod arm.
    moment = v*(arm+c.anchor_washer_t/2+c.tp/2)
    w = bnet*c.tp**2/6
    axial = v/(bnet*c.tp)
    bending = moment/w
    g['corte_local'].update(moment=moment,area=bnet*c.tp,w=w)
    add('plate_section','Placa · seção transversal perfurada sob o corte',axial+bending,
        min(plate.fy/1.1,plate.fu/1.35),'MPa','σ = |V|/An + Mloc/Wn ≤ mín(fy/γa1, fu/γa2)',
        f'bn = B − 2 d₀ = {fmt(bnet,2)} mm. An = bn tp. Wn = bn tp²/6 = {fmt(w,2)} mm³. '
        f'Mloc = |V| [(tp + ta/2)/2 + ta/2 + tp/2] = {fmt(moment/1000,3)} kN·mm. '
        f'σ = {fmt(axial,3)} + {fmt(bending,3)} MPa. Envoltória nominal da linha carregada.',
        'Modelo elástico complementar de seção líquida. Braço de flexão da haste pelo DG1 §4.3.3.')
    # The bearing assumed for the local panel must also be admissible on
    # the actual footprint. Keep the NBR gross-area checks independent.
    hole = pi*c.upper_washer.base_hole**2/4
    if c.N>0:
        area = c.L*c.B-4*hole
        add('plate_pressure','Graute e concreto · pressão sem a área dos furos',c.N/area,c.sigma_rd,'MPa',
            'p = N/(L B − π df²) ≤ σc,Rd',
            f"Área de apoio em compressão de {fmt(area,1)} mm². Furos sem reação.",
            "Hipótese do painel. Limite de contato da NBR 8800, §6.6.5.")
    elif t:
        area = c.anchor_washer_side**2-hole
        add('plate_pressure','Contato da arruela superior com a placa',t/area,min(plate.fy,345)/1.10,'MPa',
            'p = Ti/(s² − π df²/4) ≤ mín(fy)/γa1',
            f"Área de apoio por arruela de {fmt(area,1)} mm². Descontado o furo da placa.",
            "Hipótese de contato uniforme do painel. Limite elástico complementar.")
    local_panel(c, g, plate, add, pending)


def local_panel(c, g, plate, add, pending):
    """The analytical path remains available if the numerical check fails."""
    p = c.column
    if g['montagem_tipo2']['clearance']+1.e-8 < c.upper_washer.leg or c.B < p.bf+25-1.e-8:
        pending.append("Corrigir a montagem antes de avaliar a distribuição bidimensional na placa.")
        return
    geometry = (c.L,c.B,p.d,p.bf,p.tw,p.tf,c.a,c.anchor_washer_side,c.upper_washer.base_hole)
    try:
        from .rotulada_painel import panel, LIMIT
        out = panel(geometry,c.tp,c.anchor_washer_t,c.N,c.V)
    except (ImportError, MemoryError, ArithmeticError, RuntimeError, ValueError) as exc:
        reason = str(exc) if isinstance(exc,ValueError) else type(exc).__name__
        pending.append(f"Painel bidimensional indisponível ({reason}). Verificar a interação local N e V. "
                       "As verificações analíticas permanecem disponíveis.")
        return
    g['painel_tipo2'] = out
    w = out['worst']
    g['resumo_painel'] = (
        f"Painel perfurado · máximo de {fmt(w['vm'],2)} MPa para {w['case']}. "
        f"Região crítica em x = {fmt(w['x'],1)} mm e y = ±{fmt(w['y'],1)} mm. "
        f"Variação máxima entre malhas de {fmt(100*out['delta'],2)}% para a tolerância de {fmt(100*LIMIT,0)}%. "
        "Modelo elástico complementar com seção W rígida e arruelas centradas. "
        "Verificar em obra o apoio contínuo e a mobilização simétrica. Folgas assimétricas, "
        "efeito de alavanca e contato não linear exigem análise específica."
    )
    if not out['stable']:
        pending.append("A distribuição bidimensional é sensível à malha. Refinar o modelo local e conferir "
                       "a região de pico. O valor exibido é diagnóstico e não comprova resistência.")
        return
    face = "superior" if w['face']==1 else "inferior"
    add('panel','Painel perfurado · flexão e membrana sob N e V',w['vm'],plate.fy/1.10,'MPa',
        'σenv = √[σx² − σx σy + σy² + 3(τxy² + τt²)] ≤ fy/γa1',
        f"Face {face}, x = {fmt(w['x'],2)} mm, y = ±{fmt(w['y'],2)} mm. Em MPa, "
        f"σx = {fmt(w['sx'],2)}, σy = {fmt(w['sy'],2)}, τxy = {fmt(w['tau'],2)}, "
        f"τt = {fmt(w['transverse'],2)}. Máximo das duas malhas e das três distribuições de V.",
        "Limite elástico complementar do modelo local. A NBR 8800 não prescreve este painel.")
