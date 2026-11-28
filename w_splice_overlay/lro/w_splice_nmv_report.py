"""N/M/V reports: exactly two editable tables in the short version."""
from io import BytesIO
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from .models import KGF
from .w_splice_nmv import evaluate,input_digest,COMPONENT_VERSION,SCOPE,DETAIL_CONDITIONS,EXCLUSIONS
from .w_splice_nmv_drawing import image_bytes

STATUS={'INVALID_INPUT':'ENTRADAS INVÁLIDAS','INVALID_GEOMETRY':'GEOMETRIA INVÁLIDA',
        'OUTSIDE_CONVENTIONAL_SCOPE':'FORA DO DOMÍNIO DO MODELO',
        'VERIFIED_SUBCHECK_FAIL':'NÃO ATENDE ÀS VERIFICAÇÕES CALCULADAS',
        'DETAIL_FAIL':'NÃO ATENDE AO DETALHAMENTO',
        'LOCAL_CHECKS_PENDING':'VERIFICAÇÕES LOCAIS COM PENDÊNCIAS',
        'LOCAL_CHECKS_PASS_WITHIN_SCOPE':'ATENDE ÀS VERIFICAÇÕES LOCAIS DO MODELO',
        'NUMERICAL_FAILURE':'CÁLCULO PARCIAL · FALHA NUMÉRICA',
        'NOT_EVALUATED':'CASO SEM ESFORÇOS · NÃO AVALIADO',
        'SERVICE_SLIP_FAILURE':'NÃO ATENDE AO DESLIZAMENTO'}

def number(v):
    if v is None:return '—'
    if v!=0 and abs(v)<.005:return f'{v:.3g}'.replace('.',',')
    return f'{v:,.2f}'.replace(',','X').replace('.',',').replace('X','.')


def short_reference(q):
    ref=q['reference'].replace('ABNT NBR 8800:2024, versão corrigida 2025','NBR 8800')
    case=q['id'].split(':',1)[0]
    case={'actual':'Projeto','minimum':'Mínimo','actual_force_floor':'Piso 45 kN','minimum_force_floor':'Mínimo e piso'}.get(case,case)
    piece=q['component'].replace('outer_top','F1').replace('outer_bottom','F4').replace('inner_top_negative','F2').replace('inner_top_positive','F3').replace('inner_bottom_negative','F5').replace('inner_bottom_positive','F6').replace('web_cover_negative','W1').replace('web_cover_positive','W2')
    piece=piece.replace('member_flange_','Mesa do W · ').replace('member_web_','Alma do W · ').replace('member_web','Alma do W').replace('bolt_flange_','Paraf. mesa · ').replace('bolt_web_','Paraf. alma · ')
    piece=piece.replace('top','sup.').replace('bottom','inf.').replace('left','esq.').replace('right','dir.').replace('_',' ')
    return case+' · '+piece+'\n'+ref


def input_rows(c,r):
    g=r.get('geometry',{});p=c.profile
    rows=[('Projeto',c.project,'—'),('Perfil dos dois membros',p.name,'—'),
          ('Perfil · d / bf / tw / tf',f'{p.d:g} / {p.bf:g} / {p.tw:g} / {p.tf:g}','mm'),
          ('Área do perfil',number(p.area),'mm²'),
          ('N · tração + / compressão −',number(c.N/KGF),'kgf'),
          ('M · eixo forte',number(c.M/(KGF*1000)),'kgf·m'),
          ('V · plano da alma',number(c.V/KGF),'kgf'),
          ('Talas internas','Sim · quatro tiras internas' if c.include_inner_flange_plates else 'Não','—'),
          ('Tala externa · 2 peças · L × b × t',f'{g.get("flange_length_mm",0):g} × {c.flange_outer_width:g} × {c.flange_t:g}','mm')]
    if c.include_inner_flange_plates:
        rows += [('Tira interna · 4 peças · L × b × t',f'{g.get("flange_length_mm",0):g} × {c.flange_inner_width:g} × {c.flange_t:g}','mm'),('Faixa livre central',number(c.inner_clear_band),'mm')]
    rows += [('Tala de alma · 2 peças · L × h × t',f'{g.get("web_length_mm",0):g} × {c.web_height:g} × {c.web_t:g}','mm'),
             ('Mesa · posições × colunas por ponta',f'{c.flange_rows} × 2','un'),
             ('Mesa · passo / gabarito / borda perfil / borda tala',f'{c.flange_pitch:g} / {g.get("flange_gauge_mm",0):g} / {c.flange_member_end:g} / {c.flange_cover_end:g}','mm'),
             ('Alma · posições × níveis por ponta',f'{c.web_rows} × {c.web_levels}','un'),
             ('Alma · passo / vertical / borda perfil / borda tala',f'{c.web_pitch:g} / {c.web_gauge:g} / {c.web_member_end:g} / {c.web_cover_end:g}','mm'),
             ('Folga entre pontas',number(c.gap),'mm'),('Parafuso / furo / dedução líquida',f'{c.db:g} / {c.hole_diameter:g} / {g.get("dn",0):g}','mm'),
             ('Classe / rosca no plano de corte',c.bolt+' / '+('fora, detalhe verificado' if c.threads_excluded_verified else 'incluída'),'—'),
             ('Planos de corte · mesas / alma',('2 / 2' if c.include_inner_flange_plates else '1 / 2'),'un')]
    for key,label in [('member','Perfis'),('flange','Talas de mesa'),('web','Talas de alma')]:
        s=r.get('materials',{}).get(key,{})
        rows.append((label+' · aço / fy / fu',f'{s.get("name",getattr(c,key+"_steel", "—"))} / {s.get("fy","—")} / {s.get("fu","—")}','MPa'))
    rows += [('Vãos locais · mesa / alma',f'{max(c.gap+2*c.flange_member_end,c.flange_pitch):g} / {max(c.gap+2*c.web_member_end,c.web_pitch):g}','mm'),
             ('Modelo','N/M nas mesas; V/2 em cada tala de alma, incluindo excentricidade. Sem contato de topo.','—'),
             ('Compressão local','K=1 entre filas completas; talas independentes; detalhe de apoio conforme condições declaradas.','—'),
             ('Esforços mínimos',{'pending':'Selecionar o critério','actual_actions_engineer_choice':'Ações de projeto, por decisão registrada','provided_envelope':'Combinação mínima adicional'}[c.minimum_action_policy]+' · '+c.minimum_reference,'—')]
    if c.minimum_action_policy=='provided_envelope':
        rows.append(('Combinação mínima adicional · N / M / V',f'{number(c.minimum_N/KGF)} / {number(c.minimum_M/(KGF*1000))} / {number(c.minimum_V/KGF)}','kgf / kgf·m / kgf'))
    rows.append(('Montagem','Dois W idênticos, completos e coaxiais; talas em contato firme, sem calços; filas completas de parafusos/porcas/arruelas; contenções dos membros definidas no projeto.','—'))
    if c.no_slip_required:
        rows.append(('Deslizamento · base / superfície',c.slip_action_basis+' / '+c.slip_surface_class,'—'))
        rows.append(('Ações ELS · N / M / V',f'{number(c.slip_service_N/KGF)} / {number(c.slip_service_M/(KGF*1000))} / {number(c.slip_service_V/KGF)}','kgf / kgf·m / kgf'))
    return rows

def verification_rows(r):
    rows=[]
    for env in r.get('mechanism_envelopes',[]):
        q=env['governing_check']
        if q['demand']==0:continue
        unit=q['units'];factor=KGF if unit=='N' else KGF*1000 if unit=='N mm' else 1.
        unit='kgf' if unit=='N' else 'kgf·m' if unit=='N mm' else '—' if unit=='ratio' else unit
        rows.append((env['component_group']+' · '+env['mechanism'],number(q['demand']/factor),number(q['capacity']/factor),unit,
                     f"{q['utilization']:.3f}".replace('.',','),'Atende' if q['status']=='PASS' else 'Não atende',short_reference(q)))
    # Include every unresolved condition and assembly warning, not only the governing numerical index.
    for i in r.get('issues',[]):
        if i['severity'] in ('info','external_scope'):continue
        rows.append((i['text'],'—','—','—','—',
                     'Pendente' if 'pending' in i['severity'] or i['severity']=='unsupported_scope' else 'Aviso' if i['severity']=='warning' else 'Conferir',i.get('reference','')))
    if 'slip' in r:
        rows.append(('Deslizamento em serviço','—','—','—','—',r['slip']['status'],'NBR 8800, 6.3.4.4'))
    rows.append(('Conclusão local','—','—','—','—',{'LOCAL_CHECKS_PASS_WITHIN_SCOPE':'Atende no escopo','LOCAL_CHECKS_PENDING':'Com pendências','VERIFIED_SUBCHECK_FAIL':'Não atende','DETAIL_FAIL':'Não atende','INVALID_GEOMETRY':'Inválida'}.get(r['status'],STATUS.get(r['status'],r['status'])),
                 'Escopo de N/M/V e condições declaradas. Estabilidade global dos membros e do sistema no Robot.'))
    return rows

def table(doc,headers,rows):
    t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
    widths=[5.4,11.5,1.6] if len(headers)==3 else [6.,1.9,1.9,1.3,1.4,1.9,4.1]
    if headers[0]=='Verificação governante':widths=[5.4,9.,4.1]
    for col,width in zip(t.columns,widths):col.width=Cm(width)
    for cell,text in zip(t.rows[0].cells,headers):cell.text=str(text)
    repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in rows:
        for cell,text in zip(t.add_row().cells,row):cell.text=str(text)
    for ri,row in enumerate(t.rows):
        no_split=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(no_split)
        for ci,cell in enumerate(row.cells):
            cell.width=Cm(widths[ci]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            props=cell._tc.get_or_add_tcPr()
            borders=OxmlElement('w:tcBorders')
            for side in ('top','left','bottom','right'):
                edge=OxmlElement('w:'+side);edge.set(qn('w:val'),'single');edge.set(qn('w:sz'),'4');edge.set(qn('w:color'),'D9D9D9');borders.append(edge)
            props.append(borders)
            shading=OxmlElement('w:shd');shading.set(qn('w:fill'),'E6EDF3' if ri==0 else 'FFFFFF');props.append(shading)
            for p in cell.paragraphs:
                p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3)
                p.paragraph_format.line_spacing=1.0
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT if ci in (0,len(headers)-1) or len(headers)==3 else WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.size=Pt(9);run.font.color.rgb=RGBColor(0,0,0);run.bold=ri==0
    return t

def report_docx(c,summary=False):
    r=evaluate(c);d=Document();s=d.sections[0]
    s.top_margin=s.bottom_margin=Cm(1.6);s.left_margin=s.right_margin=Cm(1.5)
    d.styles['Normal'].font.name='Calibri';d.styles['Normal'].font.size=Pt(10)
    for name in ('Title','Subtitle','Heading 1','Heading 2'):
        style=d.styles[name];style.font.color.rgb=RGBColor(0,0,0)
        for elem in list(style.element.xpath('.//w:pBdr')):elem.getparent().remove(elem)
    # Remove template paragraph borders, including inherited title rules.
    for elem in list(d.styles.element.xpath('.//w:pBdr')):elem.getparent().remove(elem)
    d.add_heading('Emenda W por talas para esforços N M V',0);d.add_paragraph(c.project)
    d.add_paragraph('Memória resumida' if summary else 'Memória completa',style='Subtitle')
    d.add_paragraph(STATUS.get(r['status'],r['status']))
    d.add_paragraph('Uma combinação estática já majorada: N axial (tração positiva), M no eixo forte e V no plano da alma. Na face direita, M positivo comprime a mesa superior e V positivo aponta para cima. Não há nova majoração das entradas.')
    d.add_paragraph('Critérios: ABNT NBR 8800:2024, versão corrigida 2025; modelo convencional de Fakury, §10.14.7. Conclusão restrita às verificações locais e às condições declaradas.')
    d.add_heading('1 Entradas e propriedades geométricas',1)
    table(d,('Parâmetro','Valor / descrição','Unidade'),input_rows(c,r))
    d.add_heading('2 Resultados das verificações',1)
    table(d,('Componente / verificação','Solicitação','Resistência','Un.','Índice','Resultado','Caso / referência'),verification_rows(r))
    if not summary:
        d.add_heading('3 Geometria atual',1)
        if r.get('geometry',{}).get('valid'):d.add_picture(BytesIO(image_bytes(c)),width=Cm(17.7))
        d.add_heading('4 Distribuição e desenvolvimento',1)
        d.add_paragraph('Fsup = N/2 − M/(d−tf); Finf = N/2 + M/(d−tf). Com talas internas balanceadas: 50% na externa e 25% em cada interna. Sem internas: 100% na externa. Duas pontas em série, sem somar resistências. V/2 por tala de alma; grupos elásticos com a excentricidade física. Talas comprimidas independentes, sem seção composta fictícia.')
        for load in r.get('load_cases',[]):
            label={'actual':'de projeto','minimum':'mínimo adicional','actual_force_floor':'de projeto com piso de 45 kN','minimum_force_floor':'mínimo adicional com piso de 45 kN'}.get(load['case_id'],load['case_id'])
            d.add_paragraph(f"Caso {label}: N={number(load['N_N']/KGF)} kgf; M={number(load['M_Nmm']/(KGF*1000))} kgf·m; V={number(load['V_N']/KGF)} kgf. Fsup={number(load['top_force_N']/KGF)} kgf; Finf={number(load['bottom_force_N']/KGF)} kgf.")
        rows=[]
        for env in r.get('mechanism_envelopes',[]):
            q=env['governing_check']
            if q['demand']:
                labels={'Ag_mm2':'Ag (mm²)','An_mm2':'An (mm²)','Ae_mm2':'Ae (mm²)','Aeff_mm2':'Aef (mm²)',
                        'Agv_mm2':'Agv (mm²)','Anv_mm2':'Anv (mm²)','Ant_mm2':'Ant (mm²)',
                        'Cts':'Cts','Le_mm':'Le (mm)','K':'K','Le_over_r':'Le/r','chi':'χ',
                        'Ne_min_N':'Ne (N)','lambda0':'λ0','clear_distance_mm':'lc (mm)',
                        'thickness_mm':'t (mm)','fu_MPa':'fu (MPa)','Wg_mm3':'Wg (mm³)',
                        'Znet_mm3':'Zlíq (mm³)','Cb':'Cb','Lb_mm':'Lb (mm)',
                        'sigma_MPa':'σ (MPa)','tau_MPa':'τ (MPa)','Cv':'Cv'}
                detail='; '.join(label+' = '+number(q['details'][key]) for key,label in labels.items() if isinstance(q['details'].get(key),(int,float)) and not isinstance(q['details'].get(key),bool))
                rows.append((env['component_group']+' · '+env['mechanism']+'\n'+short_reference(q).split('\n')[0],q['formula']+('\n'+detail if detail else ''),q['reference']))
        table(d,('Verificação governante','Expressão / critério','Fonte'),rows)
        d.add_heading('5 Condições e referências',1)
        for note in r.get('scope',{}).get('detail_conditions',DETAIL_CONDITIONS):d.add_paragraph(note)
        for note in EXCLUSIONS:d.add_paragraph(note)
        d.add_paragraph('ABNT NBR 8800:2024, versão corrigida 2025, fornecida pelo usuário. Modelo convencional e componentes: Fakury, §10.14.7, pp.310–320; resistências e coeficientes da NBR atual. Modelo sem talas internas: referências registradas no método. O campo de validade da ruptura em bloco da alma permanece explícito; não é extrapolado para flexão biaxial.')
    d.add_paragraph('Revisão '+COMPONENT_VERSION+' · entradas SHA256 '+input_digest(c))
    b=BytesIO();d.save(b);return b.getvalue()
