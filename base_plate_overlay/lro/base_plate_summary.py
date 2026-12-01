"""Two-table Word excerpt; current engine results, never stale approval."""
from io import BytesIO
import hashlib,json,math
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from .models import KGF,STEELS
from .report import number,display,table,BRAND

def input_rows(c,r):
    from .base_plate_details import weld_description,ANCHOR_TYPES
    from .base_stiffeners import input_rows as rib_rows,LAYOUTS
    p=c.column;s=STEELS[c.plate_steel]
    rows=[
      ('Perfil',f'{p.name}; d={number(p.d)}; bf={number(p.bf)}; tw={number(p.tw)}; tf={number(p.tf)} mm'),
      ('Ações de cálculo',f'N={number(c.N/KGF)} kgf; V={number(c.V/KGF)} kgf; M={number(c.M/(KGF*1000))} kgf·m'),
      ('Placa L × B × t',f'{number(c.L)} × {number(c.B)} × {number(c.tp)} mm'),
      ('Aço da placa',f'{c.plate_steel}; fy={number(s.fy)}; fu={number(s.fu)} MPa'),
      ('Chumbadores',f'{c.count} barras Ø{number(c.db)} mm; {c.anchor_material_name}; {c.count//2} por linha externa'),
      ('Espaçamentos',f'a₁={number(c.a1)} mm; a₂={number(c.a2)} mm entre barras consecutivas'),
      ('Concreto e graute',f'fck={number(c.fck)} MPa; graute={number(c.grout_fck)} MPa; espessura={number(c.grout_t)} mm'),
      ('Caminho do cortante',{'friction':'Atrito','anchors':'Chumbadores','plate':'Chave de chapa retangular',
           'cross_active_plate':'Chave cruciforme','w_flange_plates':'Chave em perfil W','external':'Dispositivo com resistência documentada'}.get(c.shear_path,c.shear_path)),
      ('Regime de equilíbrio',r.geometry.get('case','Sem solução')),
      ('Enrijecedores',LAYOUTS.get(c.stiffener_detail,'Detalhe anterior preservado')),
    ]
    rows.extend((a,b+'; '+note) for a,b,note in rib_rows(c))
    if c.native_anchor_shear or c.direct_anchor_shear:
        rows.append(('Arruelas superiores',f'{number(c.anchor_washer_side)} × {number(c.anchor_washer_side)} × {number(c.anchor_washer_t)} mm'))
    for key,label in (('web','Solda da alma'),('flange','Solda das mesas')):
        rows.append((label,weld_description(c,key)))
    if c.shear_path=='plate':
        rows.append(('Chave de chapa',f'bh={number(c.lug_bh)}; bv={number(c.lug_bv)}; t={number(c.lug_t)} mm; {c.lug_steel}'))
    elif c.shear_path in ('cross_active_plate','w_flange_plates'):
        u=c.active_key
        rows.append(('Chave: material e altura',f'{u.steel}; H={number(u.H)} mm'))
        if c.shear_path=='cross_active_plate':
            rows.extend([
                ('Chave cruciforme: chapa ativa',f'b={number(u.b)}; t={number(u.t)} mm'),
                ('Chave cruciforme: chapa secundária',f'Comprimento={number(u.secondary_length)}; t={number(u.secondary_t)} mm'),
                ('Exclusões de contato da chave',f'+V: {number(u.cross_exclusion_positive)}; −V: {number(u.cross_exclusion_negative)} mm'),
            ])
        else:
            rows.extend([
                ('Perfil W da chave',f'd={number(u.d)}; bf={number(u.bf)}; tw={number(u.tw)}; tf={number(u.tf)} mm; '+u.product),
                ('Faixa excluída de contato',f'{number(u.junction_exclusion)} mm; '+u.geometry_ref),
                ('Partilha entre mesas da chave',f'{u.sharing}; α={number(u.alpha_min)} a {number(u.alpha_max)}; '+u.share_ref),
            ])
        rows.append(('Contato e continuidade da chave',f'Contínua: {"sim" if u.continuous else "não"}; preenchida: {"sim" if u.concrete_filled else "não"}; contato em toda a altura: {"sim" if u.contact_full_depth else "não"}'))
    if c.anchor_type!='unspecified' or c.cone_model!='off':
        rows.extend([
          ('Ancoragem enterrada',ANCHOR_TYPES[c.anchor_type]+f'; hef={number(c.hef)} mm'),
          ('Bloco informado',f'x: {number(c.block_xmin)} a {number(c.block_xmax)}; y: {number(c.block_ymin)} a {number(c.block_ymax)}; h={number(c.block_h)} mm'),
          ('Apoio enterrado',f'{number(c.anchor_head_length)} × {number(c.anchor_head_width)} mm; altura={number(c.anchor_head_t)} mm; '+c.anchor_detail_ref),
        ])
    if c.shear_path=='external' or c.shear_path=='anchors' and not c.native_anchor_shear and not c.direct_anchor_shear:
        rd,ref=(c.external_shear_rd,c.external_shear_ref) if c.shear_path=='external' else (c.anchor_shear_rd,c.anchor_shear_ref)
        rows.append(('Resistência externa informada',f'{number(rd/KGF)} kgf; {ref or "referência pendente"}'))
    return rows

def create_report(c):
    from .base_plate import evaluate,NBR
    r=evaluate(c)
    if not r.geometry or any(i.severity=='error' for i in r.issues):
        raise ValueError('Corrija os dados e obtenha equilíbrio antes de gerar a memória.')
    doc=Document();sec=doc.sections[0]
    sec.page_width=Cm(21);sec.page_height=Cm(29.7)
    sec.top_margin=sec.bottom_margin=Cm(1.4);sec.left_margin=sec.right_margin=Cm(1.5)
    for name,size in (('Normal',9),('Title',16),('Heading 1',11)):
        style=doc.styles[name];style.font.name='Arial';style.font.size=Pt(size);style.font.color.rgb=RGBColor(0,0,0)
        style.paragraph_format.space_after=Pt(4)
    for style in doc.styles:
        for border in style.element.xpath('.//w:pBdr'):border.getparent().remove(border)
    doc.core_properties.title='Base W engastada';doc.core_properties.author=BRAND
    doc.add_paragraph('Base W engastada','Title');doc.add_paragraph(c.project)
    doc.add_paragraph(r.component_status).runs[0].bold=True
    doc.add_paragraph('Ações estáticas já combinadas e majoradas, na face superior da placa. '
                      'N positivo comprime; N negativo traciona. M atua no eixo de maior inércia; V no plano da alma.')
    doc.add_paragraph('Entradas e propriedades geométricas','Heading 1')
    table(doc,('Parâmetro','Valor'),input_rows(c,r),(1.75,5.3))
    doc.add_page_break()
    doc.add_paragraph('Resultados das verificações','Heading 1')
    if caption := r.governing_caption(c):
        doc.add_paragraph(caption)
    rows=[]
    for q in r.checks:
        sd,unit=display(q.demand,q.unit);rd,_=display(q.resistance,q.unit)
        rows.append((q.name,sd,rd,unit,number(q.ratio) if math.isfinite(q.ratio) else '—','Atende' if q.passed else 'Não atende'))
    if c.stiffener_detail in ('web','flange','both','web_pair','web_pair_visual'):
        rows.append(('Nervuras e suas soldas','—','—','—','—','Não dimensionadas'))
    table(doc,('Verificação','Sd','Rd','Unid.','Índice','Resultado'),rows,(3.1,.85,.85,.65,.55,1.05))
    notes=list(dict.fromkeys([i.text for i in r.issues if i.severity in ('error','model','noncompliance','interference','pending')]+[r.calculation_note]))
    if notes:
        doc.add_paragraph('Condições e limites','Heading 1')
        for note in notes:doc.add_paragraph(note)
    if c.notes.strip():doc.add_paragraph(c.notes)
    doc.add_paragraph('Referência principal: '+NBR+'. Métodos complementares permanecem identificados nas verificações da versão completa.')
    digest=hashlib.sha256(json.dumps(c.to_dict(),sort_keys=True,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    doc.add_paragraph('Entradas SHA-256: '+digest).runs[0].font.size=Pt(7)
    out=BytesIO();doc.save(out);return out.getvalue()
