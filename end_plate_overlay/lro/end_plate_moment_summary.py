"""Compact presentation over all calculated cases; no resistance equations here."""
from collections import OrderedDict
from dataclasses import replace
from math import isfinite

REVISION = 'EP-M-R01 · 27/11/2026'
ERRATA = ('DG39: errata oficial de 25/11/2024 conferida. Correções da Tabela 5-18 '
          'e dos reforços de coluna dos exemplos não são usadas nas rotas 4E, 4ES, '
          '8ES e MRE1/2 com coluna sem reforço. Paginação dos exemplos pode variar.')
ERRATA_URL = 'https://www.aisc.org/globalassets/aisc/publications/revisions-and-errata/dg-39_revisions-and-errata-list-printed-copy_compiled-nov-2024.pdf'
GROUPS = OrderedDict([
    ('Parafusos', ('ep_bolt_shear', 'ep_bolt_tension', 'ep_bolt_interaction')),
    ('Chapa de topo', ('ep_plate_yield', 'ep_extension_shear_yield', 'ep_extension_shear_rupture', 'ep_bearing_plate', 'ep_block_plate')),
    ('Alma da viga', ('ep_beam_web_local_tension', 'ep_beam_web')),
    ('Soldas viga–chapa', ('ep_weld_cjp_flange_local', 'ep_weld_cjp_web_local', 'ep_weld_cjp_web_shear', 'ep_weld_cjp')),
    ('Coluna e contato', ('ep_bearing_column', 'ep_column_web_yield', 'ep_column_crippling', 'ep_contact', 'ep_panel')),
    ('Método: espessura da chapa', ('ep_plate_rigidity',)),
    ('Método: espessura da mesa da coluna', ('ep_column_rigidity',)),
    ('Método: compacidade da viga', ('ep_compact_flange', 'ep_compact_web')),
    ('Método: nervuras e suas juntas', ('ep_stiffener_thickness', 'ep_stiffener_length', 'ep_stiffener_receiver', 'ep_stiffener_cjp_plate', 'ep_stiffener_cjp_flange')),
])


def priority(row):
    """An unresolved/failed branch must not disappear behind a passing maximum."""
    if not row.numerically_valid: return (5, 0.)
    if not row.applicable: return (0, 0.)
    if not row.passed: return (4, row.ratio)
    if not getattr(row, 'source_qualified', True) or not getattr(row, 'no_prying_qualified', True):
        return (3, row.ratio)
    return (1, row.ratio)


def component_summary(result):
    # Read all cases, because an envelope can retain a finite case while another
    # required case is unresolved. Do not mutate the original numeric records.
    source = result.all_case_checks or result.checks
    covered = set()
    out = []
    for title, ids in GROUPS.items():
        members = [r for r in source if r.id in ids]
        if not members: continue
        covered.update(ids)
        q = max(members, key=priority)
        out.append(replace(q, name=title+' — '+q.name))
    out.extend(r for r in result.checks if r.id not in covered)
    return out


def brief_report(c):
    from io import BytesIO
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from .models import STEELS, KGF
    from .end_plate import evaluate, input_digest, method_revision, NBR, DG
    from .end_plate_report import compact_outcome
    from .report import table, number, display, BRAND
    from .end_plate_presentation import SCOPE_NOTICE
    from .end_plate_detail import detail_description, DETAIL_SCOPE
    r = evaluate(c)
    if not r.checks or any(i.severity == 'error' and i.origin not in ('numeric', 'method') for i in r.issues):
        raise ValueError('Corrija os dados ou a geometria antes de exportar a memória.')
    d = Document(); sec = d.sections[0]
    sec.page_width=Inches(8.27); sec.page_height=Inches(11.69)
    sec.top_margin=sec.bottom_margin=Inches(.55)
    sec.left_margin=sec.right_margin=Inches(.6)
    for name,size in [('Normal',9),('Title',18),('Heading 1',11)]:
        s=d.styles[name]; s.font.name='Arial'; s.font.size=Pt(size)
        s.font.color.rgb=RGBColor.from_string('18384B')
        s.paragraph_format.space_after=Pt(4)
    d.core_properties.title='End plate de momento — '+c.variant
    d.core_properties.author=BRAND
    d.add_paragraph('End plate de momento · '+c.variant, 'Title')
    d.add_paragraph(c.project)
    d.add_paragraph(r.status).runs[0].bold=True
    d.add_paragraph('Viga perpendicular à mesa da coluna; CJP na alma e nas mesas. '
                    'Ações estáticas já combinadas e majoradas. N positivo: tração; '
                    'M positivo: tração na mesa superior; V positivo: para baixo.')
    def steel(k):
        m=STEELS[k];return k+'; fy='+number(m.fy)+'; fu='+number(m.fu)+' MPa'
    b,s=c.beam,c.support
    inputs=[
        ('Entrada',f'V={number(c.V/KGF)} kgf; N={number(c.N/KGF)} kgf; M={number(c.M/(1000*KGF))} kgf·m'),
        ('Viga',b.name+f'; d={number(b.d)}; bf={number(b.bf)}; tw={number(b.tw)}; tf={number(b.tf)} mm; '+steel(c.beam_steel)),
        ('Coluna',s.name+f'; d={number(s.d)}; bf={number(s.bf)}; tw={number(s.tw)}; tf={number(s.tf)} mm; '+steel(c.support_steel)),
        ('Chapa',f'{number(c.bp)} × {number(c.hp)} × {number(c.tp)} mm; '+steel(c.plate_steel)),
        ('Arranjo',c.variant+'; extensão '+('acima e abaixo' if c.layout=='both' else 'somente acima')+f'; {c.count} parafusos físicos; {c.calculation_count} no grupo resistente'),
        ('Parafusos e furos',f'{c.bolt}; Ø{number(c.db)}; furo Ø{number(c.dh)}; dedução líquida {number(c.dn)} mm; rosca '+('no corte' if c.threads else 'fora do corte')),
        ('Posição dos parafusos',f'g={number(c.gauge)}; pfi={number(c.pfi)}; pfo={number(c.pfo)}; e={number(c.edge)} mm'+(f'; pb={number(c.pb)} mm' if c.is_8es or c.is_mre12 else '')),
        ('Coordenadas das linhas','y='+', '.join(number(y) for y in c.rows)+' mm, desde a face superior da viga'),
        ('Soldas e montagem',f'CJP na alma e nas mesas; fw={number(c.fw)} MPa; raio de ferramenta={number(c.tool_radius)} mm'),
        ('Conferência mínima','NBR 6.1.5.2; fator em N/V='+number(r.minimum_factor,4)+'; M mantido' if c.norm_minimum else 'Desativada; esforços informados'),
    ]
    for record in r.case_records:
        a=record['actions']
        inputs.append(('Caso: '+record['label'],f'V={number(a["V"]/KGF)} kgf; N={number(a["N"]/KGF)} kgf; M={number(a["M"]/(1000*KGF))} kgf·m; '+('calculado' if record['status']=='calculated' else record.get('reason','não resolvido'))))
    if c.is_stiffened:
        inputs.extend([
            ('Duas nervuras',f'ts={number(c.stiffener_t)}; hst={number(c.ext_top)}; Lst={number(c.stiffener_length)}; recorte={number(c.stiffener_clip)}; patamar={number(c.stiffener_landing)} mm; '+steel(c.stiffener_steel)),
            ('Juntas das nervuras',f'{c.stiffener_weld}; {c.stiffener_electrode}; compatibilidade '+('declarada' if c.stiffener_compatible else 'pendente')+'; acesso e sequência '+('confirmados' if c.stiffener_clearance else 'pendentes')),
        ])
    if c.is_mre12:inputs.append(('CJP declarada',c.cjp_electrode+'; procedimento compatível: '+('sim' if c.cjp_compatible else 'não')))
    if c.has_detail_ribs:inputs.append(('Nervuras de detalhamento',detail_description(c)+' '+DETAIL_SCOPE))
    d.add_paragraph('Entradas e propriedades geométricas','Heading 1')
    table(d,['Parâmetro','Valor adotado'],inputs,[1.35,5.7])
    d.add_paragraph('Resultados das verificações','Heading 1').paragraph_format.page_break_before=True
    results=[]
    for q in component_summary(r):
        valid=q.numerically_valid and q.applicable
        sd,u=display(q.demand,q.unit) if valid else ('—',q.unit)
        rd,_=display(q.resistance,q.unit) if valid else ('—',q.unit)
        results.append((q.name+' ['+q.case+']',sd,rd,u,number(q.ratio,3) if valid else '—',compact_outcome(q)))
    table(d,['Componente / verificação governante','Sd / valor','Rd / limite','Unid.','Índice','Resultado'],results,[2.65,.8,.8,.4,.5,1.9])
    d.add_paragraph('Cada componente mostra o ramo crítico e seu caso, conservando Sd, Rd e unidade juntos. '
                    'Falhas e pendências têm prioridade no resumo. As linhas “Método” são condições de aplicação; '
                    'seus índices não representam utilização resistente. Todos os mecanismos constam da memória completa.')
    if r.coverage_note:d.add_paragraph(r.coverage_note)
    # Every limitation stays in the brief report; brevity never certifies a pending model.
    for issue in r.issues:d.add_paragraph('Aviso: '+issue.text+' ['+issue.reference+']')
    d.add_paragraph('Referências: '+NBR+'; '+DG+'. γa1=1,10; γa2=γw2=1,35. '+ERRATA)
    d.add_paragraph(SCOPE_NOTICE)
    if c.notes:d.add_paragraph('Observações: '+c.notes)
    d.add_paragraph('Entradas SHA-256: '+input_digest(c)+' · método '+method_revision(c)+' · apresentação '+REVISION).runs[0].font.size=Pt(7)
    sec.footer.paragraphs[0].add_run(BRAND).font.size=Pt(7)
    out=BytesIO();d.save(out);return out.getvalue()


def complete_report(c):
    """Two summary tables, then one trace per case; no repeated envelopes."""
    from io import BytesIO
    from docx import Document
    from docx.shared import Inches
    from .end_plate import evaluate
    from .end_plate_drawing import image_bytes
    from .end_plate_report import equation
    from .report import number,display
    from .display_precision import calculated_text
    r=evaluate(c)
    d=Document(BytesIO(brief_report(c)))
    d.add_paragraph('Geometria da ligação','Heading 1').paragraph_format.page_break_before=True
    d.add_picture(BytesIO(image_bytes(c)),width=Inches(7.))
    d.add_paragraph('Desenho proporcional às entradas. Complementar as informações de fabricação e montagem.')
    d.add_paragraph('Método e premissas','Heading 1')
    for note in c.assumptions:d.add_paragraph(note)
    for record in r.case_records:
        d.add_paragraph('Desenvolvimento · '+record['label'],'Heading 1').paragraph_format.page_break_before=True
        ac=record['actions']
        d.add_paragraph('Ações internas em N e N·mm: N='+number(ac['N'],3)+'; V='+number(ac['V'],3)+'; M='+number(ac['M'],3)+'.')
        if record.get('reason'):d.add_paragraph(record['reason'])
        if not record['checks']:continue
        a=r.geometry['actual_actions' if record['label']=='Entrada' else 'minimum_actions']
        labels={'Ff':'flange_transfer_force','Fc':'flange_compression_force','T':'T','C':'C','Ft por parafuso':'bolt_tension','Fv por parafuso':'bolt_shear'}
        d.add_paragraph('Distribuição em N: '+'; '.join(label+'='+number(a[key],3) for label,key in labels.items() if key in a)+'.')
        d.add_paragraph('Geometria de transferência em mm: '+'; '.join(label+'='+number(a[key],3) for label,key in [('Yp','Yp'),('Yc','Yc'),('lwt','web_tension_length'),('lws','web_shear_weld_length'),('hw','web_physical_height'),('tp necessário','tp_required'),('tfc necessário','column_tf_required')] if key in a)+'.')
        if c.is_mre12:
            d.add_paragraph('Linhas ativas à tração: '+', '.join(str(i+1) for i in a['active_indices'])+'; linhas que recebem cisalhamento: '+', '.join(str(i+1) for i in a['shear_indices'])+'.')
            d.add_paragraph('Braços ativos em mm: '+', '.join(number(h,3) for h in a['active_arms'])+'; pivô y='+number(a['compression_pivot'],3)+' mm. Meq='+number(a['Meq'],3)+' N·mm.')
        for q in record['checks']:
            d.add_paragraph(q.name,'Heading 2')
            equation(d,q)
            d.add_paragraph(calculated_text(q.substitution))
            sd,u=display(q.demand,q.unit);rd,_=display(q.resistance,q.unit)
            d.add_paragraph('Sd / valor='+sd+' '+u+'; Rd / limite='+rd+' '+u+'; índice='+number(q.ratio,3)+'. '+q.outcome+'.')
            if q.variables:d.add_paragraph(calculated_text(q.variables))
            d.add_paragraph('Fonte: '+q.reference+'.')
    out=BytesIO();d.save(out);return out.getvalue()
