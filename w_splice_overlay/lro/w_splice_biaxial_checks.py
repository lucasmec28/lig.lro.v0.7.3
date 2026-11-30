"""Component checks driven by the signed physical distribution.

Only traceable checks enter this module. Unqualified mixed block paths stay
explicitly pending; a passing bolt check is never a complete splice approval.
"""
from __future__ import annotations
from dataclasses import asdict
import math

from .models import STEELS, BOLTS
from .w_splice import NBR, GAMMA_A1, GAMMA_A2, TOL
from .w_splice_biaxial import distributed_project, input_errors
from .w_splice_conventional import (check, issue, directional_clearance, net_rectangle,
                                    compression_strip, web_ltb, tension_checks,
                                    mechanics as old_web_mechanics, web_paths)


def bearing(out, c, case_id, component, holes, forces, bounds, t, fu):
    """NBR contact/tearout in the actual vector, without ad hoc x/y screen."""
    for j, (point, force) in enumerate(zip(holes, forces)):
        q = math.hypot(*force)
        lc = directional_clearance(point, force, holes, bounds, c.hole_diameter)
        resistance = 2.4*c.db*t*fu/GAMMA_A2
        if lc is not None:
            if lc <= 0:
                issue(out, 'invalid_geometry', component+': ligamento de contato não positivo.')
                continue
            resistance = min(resistance, 1.2*lc*t*fu/GAMMA_A2)
        check(out, f'{case_id}:{component}:bearing:{j}', 'Contato e rasgamento no furo', component,
              q, resistance, 'N', 'min(1,2 lc t fu; 2,4 db t fu)/γa2', NBR+', 6.3.3.3(a)',
              mechanism='bearing', point=point, force=force, clear_distance=lc,
              physical_bounds=bounds, thickness=t, fu=fu)


def bolt_checks(out, c, case_id, component, groups, resistance):
    for group in groups:
        for j,b in enumerate(group['bolts']):
            check(out, f'{case_id}:{component}:bolt:{group["side"]}:{j}',
                  'Corte por plano físico do parafuso', component,
                  b['resultant'], resistance, 'N', '√(qx²+qy²) ≤ α Ab fub/γa2',
                  NBR+', 6.3.3.2', mechanism='bolt_shear', side=group['side'],
                  point=(b['x'],b['y']), qx=b['qx'], qy=b['qy'],
                  physical_shear_plane=component)


def plate_section_checks(out, c, case_id, identifier, piece, steel, hole_levels, length, Le,
                         local_widths=None):
    """Independent rectangular cover, with actual cut resultants and holes.

    N/M interaction follows 5.5.1.2, with pure axial and flexural capacities
    stated separately. The elastic M/V yield screen follows Fakury's plate
    stress model; it is not represented as a special NBR fracture equation.
    """
    b,t=piece['width'],piece['thickness']
    net=net_rectangle(b,t,out['geometry']['dn'],hole_levels)
    compression=compression_strip(b,t,Le,steel.fy,local_widths)
    bending=web_ltb(b,t,Le,steel.fy)
    Ae=min(net['An_mm2'],.85*net['Ag_mm2'])
    Nt=min(steel.fy*net['Ag_mm2']/GAMMA_A1,steel.fu*Ae/GAMMA_A2)
    Nc=compression['R_N']
    Mg=bending['MRd_Nmm']
    Mn=steel.fu*net['Znet_mm3']/GAMMA_A2
    Vg=.6*steel.fy*net['Ag_mm2']/GAMMA_A1
    Vn=.6*steel.fu*net['An_mm2']/GAMMA_A2
    if min(Ae,Nt,Nc,Mg,Mn,Vg,Vn)<=0:
        raise ArithmeticError(identifier+': seção resistente não positiva.')
    groups=piece['groups']
    row_x={b['x'] for group in groups for b in group['bolts']}
    rows=[]
    for k,cut in enumerate(piece['cuts']):
        N,V,M=cut['N'],cut['V'],cut['moment']
        # A cut exactly on a hole row has the actual net properties; the
        # unperforated middle of the gap is never treated as a perforated row.
        at_holes=cut['x'] in row_x
        Rn=Nt if N>=0 else Nc
        Rm=min(Mg,Mn) if at_holes else Mg
        Rv=min(Vg,Vn) if at_holes else Vg
        prefix=f'{case_id}:{identifier}:cut{k}'
        common=dict(cut=cut.copy(), perforated=at_holes)
        check(out,prefix+':axial','Tração da tala' if N>=0 else 'Compressão da tala',identifier,
              abs(N),Rn,'N','min(fy Ag/γa1; fu Ae/γa2)' if N>=0 else 'χ Aef fy/γa1; peça independente',
              NBR+', 6.5.3' if N>=0 else NBR+', 6.5.4 corrigido; 5.3',
              mechanism='tension' if N>=0 else 'compression',**common)
        check(out,prefix+':bending','Flexão da tala no seu plano',identifier,abs(M),Rm,'N mm',
              'MRd retangular, Cb=1; na linha de furos, também fu Znet/γa2',
              NBR+', anexo D; Fakury p.317 (seção líquida)',mechanism='bending',**common)
        check(out,prefix+':shear','Cisalhamento da tala',identifier,abs(V),Rv,'N',
              'min(0,60fy Ag/γa1; 0,60fu Anv/γa2) na linha de furos',
              NBR+', 6.5.5',mechanism='shear',**common)
        # Keep the code interaction on the gross flexural resistance from
        # Annex D; rupture checks are separately reported, not substituted
        # into a claim that 5.5 prescribes a mixed net-fracture equation.
        n=abs(N)/Rn;m=abs(M)/Mg
        interaction=n+8*m/9 if n>=.2 else n/2+m
        check(out,prefix+':NM','Interação axial e flexão da tala',identifier,interaction,1.,'ratio',
              'n≥0,2: n+(8/9)m; n<0,2: n/2+m',NBR+', 5.5.1.2',
              mechanism='axial_bending',axial_ratio=n,moment_ratio=m,**common)
        # Maxima of sigma and tau need not be at the same fibre. Combining
        # both maxima is the explicit conservative envelope used by Fakury.
        sigma=abs(N)/net['Ag_mm2']+abs(M)/net['Wg_mm3']
        tau=1.5*abs(V)/net['Ag_mm2']
        check(out,prefix+':elastic','Tensões elásticas combinadas na tala',identifier,
              math.hypot(sigma,math.sqrt(3)*tau),steel.fy/GAMMA_A1,'MPa',
              '√[(|N|/Ag+|M|/Wg)²+3(1,5|V|/Ag)²]',
              'Mecânica elástica; extensão explícita do modelo de tensões de Fakury p.317',
              mechanism='elastic_yield',sigma_envelope=sigma,tau_envelope=tau,**common)
        rows.append(common)
    out['sections'][case_id+':'+identifier]=dict(net=net,compression=compression,bending=bending,
                                               Nt=Nt,Nc=Nc,Mg=Mg,Mnet=Mn,Vg=Vg,Vnet=Vn,
                                               length=length,Le=Le,cuts=rows)
    # The scalar N-only block check remains valid only for a uniform axial
    # field. Do not scale it by a force resultant under in-plane moments.
    if all(abs(p[k])<1e-8 for p in piece['cuts'] for k in ('V','moment')):
        force=max(0.,*(p['N'] for p in piece['cuts']))
        if force:
            tension_checks(c,out,case_id,identifier,b,t,c.flange_cover_end,c.flange_pitch,
                           c.flange_rows,hole_levels,steel,force,True)
    elif identifier.startswith(('top_','bottom_')):
        issue(out,'engineering_pending',identifier+': rasgamento em bloco e interação de ruptura líquida sob ações não uniformes ainda em qualificação. As verificações calculadas continuam disponíveis.',
              NBR+', 6.5.3 e 6.5.6',code='FLANGE_MIXED_BLOCK_AND_NET_PENDING',component=identifier,case_id=case_id)


def _evaluate(c):
    out=distributed_project(c)
    out.update(checks=[],sections={},materials={},status='CALCULATION_IN_PROGRESS')
    p=c.profile;g=out['geometry']
    for key,name in [('member',c.member_steel),('flange',c.flange_steel),('web',c.web_steel)]:
        s=STEELS.get(name)
        if s is None:
            issue(out,'invalid_input','Material não cadastrado: '+name)
            return finish(out)
        plate=key!='member';thicknesses=[c.flange_t] if key=='flange' else [c.web_t] if key=='web' else [p.tf,p.tw]
        permitted=s.plate_allowed if plate else s.rolled_allowed
        lo,hi=(s.plate_min,s.plate_max) if plate else (s.profile_min,s.profile_max)
        if not permitted or any(not lo<=t<=hi for t in thicknesses):
            issue(out,'unsupported_scope',key+': aço/produto/espessura fora do cadastro.')
            return finish(out)
        out['materials'][key]=asdict(s)
    fs,ws,ms=(STEELS[name] for name in (c.flange_steel,c.web_steel,c.member_steel))
    if c.bolt not in BOLTS or c.db not in (16.,20.,24.,30.):
        issue(out,'unsupported_scope','Parafuso fora do cadastro métrico qualificado.')
        return finish(out)
    if c.torsion!=0 or not c.static or not c.normal_combination or not c.concentric or p.family!='W':
        issue(out,'unsupported_scope','O modelo requer W coaxiais, ações estáticas de combinação última normal, sem torção.')
        return finish(out)
    maxhole={16.:18.,20.:22.,24.:27.,30.:33.}[c.db]
    if not c.db<c.hole_diameter<=maxhole:
        issue(out,'unsupported_scope','Furo fora da faixa circular padrão da Tabela 14.')
        return finish(out)
    fit_only={'outer_width_fit','inner_assembly_fit','inner_web_clear','web_flange_clear','inner_root_fit',
              'web_root_fit','root_clear_height','root_radius_vertical'}
    if any(key not in fit_only for key in g['errors']):
        return finish(out)
    if c.flange_rows<2:
        issue(out,'unsupported_scope','O modelo local exige pelo menos duas posições de parafusos em cada ponta das talas de mesa.')
        return finish(out)
    # Tool-size checks and industrial presets are practical warnings. Actual
    # collisions and normative spacing requirements keep their own status.
    for item in out['issues']:
        if item['severity']=='access_pending':item['severity']='warning'
    if c.minimum_action_policy=='pending' or not c.minimum_reference.strip():
        issue(out,'engineering_pending','Selecionar a política da recomendação de resistência mínima e registrar sua referência.',NBR+', 6.1.5.3',code='MINIMUM_ACTION_POLICY')
    if not c.integrity_included:
        issue(out,'engineering_pending','Ações de integridade aplicáveis não confirmadas na entrada.',NBR+', 4.13; 6.1.5')
    if c.assembly_detail!='complete_row_supported_detail_v1':
        issue(out,'engineering_pending','O apoio local nas filas completas precisa corresponder ao detalhe das talas.',code='ROW_RESTRAINT')
    if c.no_slip_required:
        issue(out,'service_pending','Verificação de deslizamento com os cinco esforços ainda em integração; ELU por contato preservado.',code='BIAXIAL_SLIP_PENDING')
    Ab=math.pi*c.db*c.db/4
    alpha=.56 if c.threads_excluded_verified else .45
    rb=alpha*Ab*BOLTS[c.bolt]/GAMMA_A2
    out['bolt_resistance']=dict(area=Ab,coefficient=alpha,per_plane=rb)
    LeF=max(c.gap+2*c.flange_member_end,c.flange_pitch)
    LeW=max(c.gap+2*c.web_member_end,c.web_pitch)
    gf=g['flange_gauge_mm']
    for load in out['cases']:
        case=load['case'];cid=case['id']
        for pos,flange in load['flanges'].items():
            for piece in flange['distribution']['pieces']:
                ident=pos+'_'+piece['name']
                cols=[-gf/2,gf/2] if piece['name']=='outer' else [0.]
                local=[('AA',gf),('AL',(piece['width']-gf)/2),('AL',(piece['width']-gf)/2)] if piece['name']=='outer' else None
                plate_section_checks(out,c,cid,ident,piece,fs,cols,g['flange_length_mm'],LeF,local)
                bolt_checks(out,c,cid,ident,piece['groups'],rb)
                bolts=[b for gr in piece['groups'] for b in gr['bolts']]
                bearing(out,c,cid,ident,[(b['x'],b['y']) for b in bolts],[(b['qx'],b['qy']) for b in bolts],
                        (-g['flange_length_mm']/2,g['flange_length_mm']/2,-piece['width']/2,piece['width']/2),c.flange_t,fs.fu)
            for side,bolts in flange['member_bolts'].items():
                bounds=(None,-c.gap/2,-p.bf/2,p.bf/2) if side=='left' else (c.gap/2,None,-p.bf/2,p.bf/2)
                bearing(out,c,cid,'member_'+pos+'_'+side,[(b['x'],b['z']) for b in bolts],
                        [(b['qx'],b['qz']) for b in bolts],bounds,p.tf,ms.fu)
        web={**load['web'],'width':c.web_height,'thickness':c.web_t}
        for side in ('negative','positive'):
            ident='web_'+side
            plate_section_checks(out,c,cid,ident,web,ws,g['web_y_mm'],g['web_length_mm'],LeW)
            bolt_checks(out,c,cid,ident,web['groups'],rb)
            bolts=[b for gr in web['groups'] for b in gr['bolts']]
            bearing(out,c,cid,ident,[(b['x'],b['y']) for b in bolts],[(b['qx'],b['qy']) for b in bolts],
                    (-g['web_length_mm']/2,g['web_length_mm']/2,-c.web_height/2,c.web_height/2),c.web_t,ws.fu)
        for gr in web['groups']:
            bounds=(None,-c.gap/2,None,None) if gr['side']=='left' else (c.gap/2,None,None,None)
            bearing(out,c,cid,'member_web_'+gr['side'],[(b['x'],b['y']) for b in gr['bolts']],
                    [(-2*b['qx'],-2*b['qy']) for b in gr['bolts']],bounds,p.tw,ms.fu)
        web_block_checks(out,c,g,case,ws)
        # Full-section local normal stress including the M-Vx gradients is
        # retained for both axes. It does not dimension the global member.
        for pos in ('top','bottom'):
            A=p.bf*p.tf;W=p.tf*p.bf**2/6
            sigma=max(abs(st['N_'+pos])/A+abs(st['M_weak'])/(2*W) for st in load['member_stations'])
            check(out,cid+':member_'+pos+':normal','Mesa do perfil · tensão normal local', 'member_'+pos,
                  sigma,ms.fy/GAMMA_A1,'MPa','max |Nmesa(x)|/A + |Mfraco(x)/2|/W',NBR+', 5.5.2.3(a)',
                  mechanism='member_local_yield',global_member_check=False)
        if case['M_weak']!=0 or case['V_flange']!=0:
            issue(out,'engineering_pending','Região perfurada das mesas dos perfis sob ações biaxiais: qualificação das rupturas em curso.',
                  NBR+', 5.4.2.6; 6.5.6',code='MEMBER_BIAXIAL_NET_PENDING',case_id=cid)
        else:
            for pos in ('top','bottom'):
                F=max(0.,*(st['N_'+pos] for st in load['member_stations']))
                tension_checks(c,out,cid,'member_'+pos,p.bf,p.tf,c.flange_member_end,c.flange_pitch,
                               c.flange_rows,[-gf/2,gf/2],ms,F,False,True)
        Aw=(p.d-2*p.tf)*p.tw;Anw=Aw-c.web_levels*g['dn']*p.tw
        check(out,cid+':member_web:shear','Alma do perfil · corte bruto/líquido','member_web',abs(case['V_web']),
              min(.6*ms.fy*Aw/GAMMA_A1,.6*ms.fu*Anw/GAMMA_A2),'N',
              'min(0,60fy Aw/γa1; 0,60fu Anw/γa2)',NBR+', 6.5.5',mechanism='member_shear')
    return finish(out)


def web_block_checks(out,c,g,case,steel):
    V=case['V_web'];cid=case['id']
    if V==0:return
    if c.web_rows!=2 or c.web_levels!=3:
        issue(out,'engineering_pending','Rasgamento em bloco da alma: malha diferente de 2×3 por ponta ainda em qualificação.',
              NBR+', 6.5.6',code='WEB_GRID_BLOCK_PENDING',case_id=cid)
        return
    load=old_web_mechanics(c,g,0.,0.,V)
    paths=web_paths(c,g,load)
    a=c.web_pitch/2;e=c.gap/2+c.web_member_end+a;J=6*a*a+4*c.web_gauge**2
    if e*a/J>1/6+TOL or max(p['subset_resultant_N'] for p in paths)>abs(V)/2*(1+TOL):
        issue(out,'engineering_pending','Rasgamento em bloco da alma: forças parciais ultrapassam o domínio da verificação escalar.',
              'Qualificação do modelo V/Ve',code='WEB_BLOCK_FORCE_PENDING',case_id=cid)
    for side in ('negative','positive'):
        for path in paths:
            R=(min(.6*steel.fy*path['Agv_mm2'],.6*steel.fu*path['Anv_mm2'])+.5*steel.fu*path['Ant_mm2'])/GAMMA_A2
            check(out,cid+':web_'+side+':block:'+path['id'],'Rasgamento em bloco da tala da alma','web_'+side,
                  abs(V)/2,R,'N','[min(0,60fy Agv;0,60fu Anv)+0,5fu Ant]/γa2',
                  NBR+', 6.5.6; Fakury pp.315–318',mechanism='block',**path)


def finish(out):
    rows=out.get('checks',[])
    pending=[i for i in out['issues'] if i['severity'] in ('engineering_pending','service_pending','unsupported_scope')]
    bad_geometry=any(i['severity']=='invalid_geometry' for i in out['issues'])
    bad_input=any(i['severity'] in ('invalid_input','numerical_failure') for i in out['issues'])
    detail=any(i['severity']=='detail_fail' for i in out['issues'])
    failed=[r for r in rows if r['status']=='FAIL']
    groups={}
    for row in rows:
        comp=row['component'];rid=row['id']
        family=('Talas externas de mesa' if comp in ('top_outer','bottom_outer') else
                'Talas internas de mesa' if comp.startswith(('top_inner','bottom_inner')) else
                'Talas da alma' if comp.startswith('web_') else
                'Almas dos perfis' if comp.startswith('member_web') else 'Mesas dos perfis')
        mechanism=row['details'].get('mechanism')
        if mechanism is None:
            mechanism='block' if '_block_' in rid else 'tension_net' if rid.endswith('_net_tension') else 'tension_yield' if rid.endswith('_gross_tension') else row['label']
        row['component_family']=family
        row['mechanism']=mechanism
        key=(family,mechanism)
        if key not in groups or row['utilization']>groups[key]['utilization']:groups[key]=row
    out['result_rows']=list(groups.values())
    out['pending']=pending
    out['resistance_evaluated']=bool(rows)
    out['summary']=dict(max_utilization=max((r['utilization'] for r in rows),default=None),
                        failed_count=len(failed),check_count=len(rows),pending_count=len(pending),
                        global_member_checked=False)
    # During development do not accidentally expose a complete approval even
    # for a uniaxial case before all legacy local member checks are ported.
    out['development_stage']='component_checks_integration'
    out['complete_local_checks']=False
    out['status']='INVALID_INPUT' if bad_input else 'INVALID_GEOMETRY' if bad_geometry else 'RESISTANCE_FAIL' if failed else 'DETAIL_FAIL' if detail else 'LOCAL_CHECKS_PENDING'
    return out


def evaluate(c):
    errors=input_errors(c)
    if errors:
        return finish(dict(issues=[dict(severity='invalid_input',text=e,reference='') for e in errors],checks=[]))
    try:
        out=_evaluate(c)
        def finite(v):
            if isinstance(v,float):return math.isfinite(v)
            if isinstance(v,dict):return all(finite(x) for x in v.values())
            if isinstance(v,(list,tuple)):return all(finite(x) for x in v)
            return True
        if not finite(out):raise ArithmeticError('Resultado numérico não finito.')
        return out
    except (ArithmeticError,ValueError) as exc:
        # Preserve invalid input distinctly; never silently substitute zero.
        return finish(dict(issues=[dict(severity='numerical_failure',text=str(exc),reference='Faixa numérica do modelo')],checks=[]))
