"""Base W Tipo 2 com quatro hastes internas e bloco retangular centrado."""
from io import BytesIO
from math import isfinite
from dataclasses import replace

from .base_plate import ANCHORS, DETAIL, STOCK
from .rotulada_componentes import CURRENT, LEGACY, dimensions, add_components
from .models import Check, Issue
from .base_analitica import w_profiles, fmt
from .pinned_base_plate import PinnedBasePlate, reactions, validate
from .base_plate import evaluate_components
from .concrete_anchorage import anchor_tensions, breakout_group, SOURCE
from .channel_upper_washer import nut_geometry
from .upper_washer import UpperWasher
from .pinned_base_plate_drawing import image_bytes
from .base_analitica_desenho import font
from PIL import Image, ImageDraw


DEFAULTS=dict(detail=CURRENT, project="Base W rotulada", profile="W 250 x 44,8", bolt='1"', plate='3/4"', steel="ASTM A36",
              axial=150., shear=22., path="Arruelas soldadas", fc=30., grout_fc=60., weld=5.,
              block_l=900., block_b=650., block_h=950., hef=300.)
PATHS=("Arruelas soldadas","Atrito placa–graute")
STANDARDS="ABNT NBR 8800:2024, versão corrigida 2025, §§6.2, 6.5, 6.6.5 e 6.7. ACI 318-19, capítulo 17. AISC Design Guide 1, 3ª ed., §§4.3, 4.5 e exemplo 4.7-3."


class AnalyticalPinnedBase(PinnedBasePlate):
    @property
    def detail_washer_side(self):
        return self.anchor_washer_side


def conclusion(r):
    if any(not row.passed for row in r.checks) or any(i.severity in ('interference','noncompliance','model') for i in r.issues):
        return "Não atende à combinação"
    if r.geometry['pendencias_tipo2']:
        return "Conclusão condicionada"
    if not any(row.demand for row in r.checks if row.id in ('bp_contact','bp_plate_tension','p2_union','bp_shear','bp_anchor_shear_native')):
        return "Sem solicitação"
    if 'painel_tipo2' in r.geometry:
        return "Atende à combinação no modelo complementar de N e V"
    return "Atende à combinação no domínio da ligação"


def calculate(data):
    if not isinstance(data,dict) or set(data)!=set(DEFAULTS):
        raise ValueError("As entradas do projeto não correspondem a esta base Tipo 2.")
    for key,default in DEFAULTS.items():
        if isinstance(default,float):
            v=data[key]
            if type(v) not in (float,int) or abs(v)>1e8 or not isfinite(v):
                raise ValueError("Valor numérico inválido em "+key+".")
        elif not isinstance(data[key],str):
            raise ValueError("Campo inválido em "+key+".")
    if (data['profile'] not in w_profiles() or data['bolt'] not in ANCHORS or data['plate'] not in STOCK
            or data['detail'] not in (CURRENT,LEGACY) or data['path'] not in PATHS or data['steel'] not in ('ASTM A36','ASTM A572 Gr.50','USI-CIVIL 300','USI-CIVIL 350')):
        raise ValueError("Perfil, bitola, aço, espessura ou caminho do corte fora do catálogo.")
    if data['weld'] < .1 or min(data[key] for key in ('fc','grout_fc','hef','block_l','block_b','block_h')) < 1.:
        raise ValueError("Confira as dimensões, a resistência do concreto e do graute e a perna de solda.")
    if any(ord(ch) < 32 or 0xD800 <= ord(ch) <= 0xDFFF or ord(ch) in (0xfffe,0xffff) for ch in data['project']):
        raise ValueError("A identificação do projeto contém caracteres incompatíveis com a memória.")
    t=DETAIL[data['bolt']]
    via_hastes=data['path']==PATHS[0]
    pitch,side,thick=dimensions(data)
    weldtype='cjp' if data['detail']==CURRENT else 'unspecified'
    c=AnalyticalPinnedBase(w_profiles()[data['profile']],project=data['project'],db=ANCHORS[data['bolt']],
        a1=t['a1'],a2=pitch,weld_web_type=weldtype,weld_flange_type=weldtype,plate_steel=data['steel'],tp=STOCK[data['plate']],fck=data['fc'],
        grout_fck=data['grout_fc'],grout_t=t['en'],N=1000*data['axial'],V=1000*data['shear'],
        shear_path='anchors' if via_hastes else 'friction',anchor_shear_model='welded_washer',
        anchor_washer_t=thick,anchor_washer_side=side,hef=data['hef'],
        block_xmin=-data['block_l']/2,block_xmax=data['block_l']/2,block_ymin=-data['block_b']/2,
        block_ymax=data['block_b']/2,block_h=data['block_h'],anchor_type='buried_nut')
    if via_hastes:
        c=replace(c,upper_washer=UpperWasher(model='four_edge_elastic',layout='four_edges',
            leg=data['weld'],steel='ASTM A572 Gr.50',process='smaw_e7018_single_pass',base_hole=t['df'],centered=True))
    nut=nut_geometry(c.db,c.db)
    if not 0<c.hef or c.hef+nut['height']+c.db>=c.block_h:
        raise ValueError("O embutimento até a face de apoio da porca mais a porca completa e a ponta de uma bitola devem caber na altura do bloco.")
    if data['block_l']<c.L+2*c.grout_t or data['block_b']<c.B+2*c.grout_t:
        raise ValueError("As dimensões reais do bloco precisam conter a saia de graute a 45°.")
    # A collision affects the adopted shear detail. Keep independent axial checks visible.
    def check_inputs(base):
        issues=validate(base)
        return [Issue('interference',i.text,i.reference) if i.severity=='error'
                and i.text.startswith('Arruelas internas interferem') else i for i in issues]
    r=evaluate_components(c,check_inputs,reactions)
    if c.washer_clearance<0:
        r.checks=[row for row in r.checks if not row.id.startswith(('bp_uw_','bp_anchor_washer_','bp_anchor_shear_'))]
        r.issues.append(Issue('interference','Corrigir a interferência antes de adotar o detalhe. As reações e a flexão da placa são valores nominais. O corte pelas arruelas fica sem verificação.',STANDARDS))
    errors=[i.text for i in r.issues if i.severity=='error']
    if errors or not r.geometry:
        raise ValueError(" ".join(errors or [i.text for i in r.issues if i.severity=='model'] or ["Combinação fora do domínio do Tipo 2."]))
    rods=anchor_tensions(c,r.geometry)
    active=[rod for rod in rods if rod['tension']>0]
    cone=None
    if active and c.fck<=10000*.006894757293168361 and c.hef<=635:
        # N concentrado no centro: quatro trações idênticas em malha quadrada.
        bounds=(c.block_xmin,c.block_ymin,c.block_xmax,c.block_ymax)
        groups=[breakout_group([rod],bounds,c.hef,c.fck) for rod in active]
        if c.a2<3*c.hef:
            group=breakout_group(active,bounds,c.hef,c.fck)
            if group['connected']:
                groups.append(group)
        cone=max(groups,key=lambda g:g['ratio'])
        r.checks.append(Check('p2_cone','Cone de tração · '+', '.join(cone['ids']),cone['demand'],
            cone['resistance'],'N',SOURCE,'ϕNcb = 0,70 Nb (ANc/ANco) ψec ψed',
            f"Nb = {fmt(cone['nb']/1000,3)} kN, ANc = {fmt(cone['area'],1)} mm², ANco = {fmt(cone['area0'],1)} mm², "
            f"ψec = {fmt(cone['psi_ec'],3)}, ψed = {fmt(cone['psi_ed'],3)}, ϕNcb = {fmt(cone['resistance']/1000,3)} kN.",
            'Concreto normal fissurado. Sem contribuição de armadura.'))
        area=nut['area']
        rd=.70*8*area*c.fck
        r.checks.append(Check('p2_pullout','Arrancamento local sob uma porca enterrada',max(rod['tension'] for rod in active),
            rd,'N','ACI 318-19 §17.6.3 e AISC DG1 §4.3.2.3','ϕNp = 0,70 × 8 Abr f′c',
            f"Porca pesada ASTM A563 A, face plana integral em contato. Abr = π(Dface² − Drebaixo²)/4 = "
            f"π({fmt(nut['bearing_face'],3)}² − {fmt(nut['recess'],3)}²)/4 = {fmt(area,2)} mm². "
            f"ϕNp = 0,70 × 8 × {fmt(area,2)} × {fmt(c.fck,1)} = {fmt(rd/1000,3)} kN.",
            "Área anular conservadora para a porca especificada. Engajamento integral conforme detalhe especificado."))
    if c.shear_path=='friction' and c.V and not r.geometry['C']:
        r.checks.append(Check('p2_open_friction','Atrito sem compressão de contato',abs(c.V),0.,'N',
            'NBR 8800 §6.7.2','VRd = 0 se C = 0','Sem área comprimida. Resistência ao deslizamento igual a zero.',''))
    add_components(data,c,r,rods,nut,cone)
    # Do not drop qualifications supplied by the native washer calculations.
    for issue in r.issues:
        if issue.severity=='pending' and issue.origin=='upper_washer':
            r.geometry['pendencias_tipo2'].append(issue.text)
    return c,r,cone


def governing(r):
    # Disposições construtivas também são conferidas e aparecem na tabela completa.
    resistance_ids={'bp_contact','bp_plate_contact','bp_plate_tension','bp_anchor_steel','bp_shear',
                    'bp_anchor_shear_native','bp_anchor_shear_interaction','bp_anchor_shear_special',
                    'bp_uw_weld','bp_uw_hole','p2_cone','p2_pullout','p2_open_friction'}
    physical=[row for row in r.checks if row.id in resistance_ids or (row.id.startswith('p2_')
              and not row.id.startswith('p2_geom_') and row.id!='p2_nut')]
    if not any(row.demand for row in r.checks if row.id in (
            'bp_contact','bp_plate_tension','bp_anchor_shear_native','bp_shear','p2_open_friction')):
        return None
    return max(physical,key=lambda row:row.ratio) if physical else None


def index_text(value):
    return fmt(value,3) if isfinite(value) else "sem resistência"


def picture(c,r):
    img=Image.open(BytesIO(image_bytes(c,r,si=True))).convert("RGB")
    w,h=img.size
    out=Image.new("RGB",(w,h+92),"white")
    out.paste(img)
    g=ImageDraw.Draw(out);gov=governing(r)
    g.rectangle((38,h,w-38,h+83),fill="#edf3f3")
    title=("Maior utilização resistente  "+index_text(gov.ratio)+"   ·   "+gov.name
           if gov else "Combinação sem verificação resistente solicitada")
    g.text((57,h+9),title,font=font(24,True),fill="#8c382a" if gov and gov.ratio>1 else "#234651")
    g.text((57,h+48),conclusion(r)+"  ·  Embutimento "+fmt(c.hef,1)+" mm  ·  Graute "+fmt(c.grout_t,1)+" mm",font=font(18),fill="#344c59")
    buf=BytesIO();out.save(buf,format="PNG",optimize=True);return buf.getvalue()
