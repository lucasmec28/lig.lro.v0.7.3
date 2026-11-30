"""Word full/summary: editable tables and fresh canonical-input evaluation."""
from io import BytesIO
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from .models import KGF
from .w_splice_biaxial import input_digest, COMPONENT_VERSION
from .w_splice_biaxial_checks import evaluate
from .w_splice_biaxial_drawing import image_bytes

STATUS={'INVALID_INPUT':'ENTRADAS INVÁLIDAS','INVALID_GEOMETRY':'INTERFERÊNCIA OU GEOMETRIA INVÁLIDA',
        'RESISTANCE_FAIL':'NÃO ATENDE ÀS VERIFICAÇÕES CALCULADAS','DETAIL_FAIL':'NÃO ATENDE AO DETALHAMENTO',
        'LOCAL_CHECKS_PENDING':'VERIFICAÇÕES PARCIAIS · REVISÃO EM ANDAMENTO'}


def number(v):
    if v is None:return '—'
    return f'{v:.4g}'.replace('.',',')


def input_rows(c,r):
    g=r.get('geometry',{});p=c.profile
    rows=[('Projeto',c.project,'—'),('Perfil dos dois membros',p.name,'—'),
          ('Seção d / bf / tw / tf',f'{p.d:g} / {p.bf:g} / {p.tw:g} / {p.tf:g}','mm'),
          ('Área do perfil',number(p.area),'mm²')]
    for field,label,factor,unit in [('N','N · tração + / compressão −',KGF,'kgf'),('M','Momento no eixo forte',KGF*1000,'kgf·m'),
                                   ('M_weak','Momento no eixo fraco',KGF*1000,'kgf·m'),('V','V no plano da alma',KGF,'kgf'),
                                   ('V_flange','V paralelo às mesas',KGF,'kgf')]:
        rows.append((label,number(getattr(c,field)/factor),unit))
    rows += [('Tala externa · L × b × t',f'{g.get("flange_length_mm",0):g} × {c.flange_outer_width:g} × {c.flange_t:g}','mm'),
             ('Talas internas','Sim' if c.include_inner_flange_plates else 'Não','—')]
    if c.include_inner_flange_plates:
        rows.extend([('Tira interna · L × b × t',f'{g.get("flange_length_mm",0):g} × {c.flange_inner_width:g} × {c.flange_t:g}','mm'),
                     ('Faixa livre central',number(c.inner_clear_band),'mm')])
    rows += [('Tala da alma · L × h × t',f'{g.get("web_length_mm",0):g} × {c.web_height:g} × {c.web_t:g}','mm'),
             ('Folga entre pontas',number(c.gap),'mm'),
             ('Mesa · posições × colunas por ponta',f'{c.flange_rows} × 2','un'),
             ('Mesa · passo / gabarito / borda perfil / borda tala',f'{c.flange_pitch:g} / {g.get("flange_gauge_mm",0):g} / {c.flange_member_end:g} / {c.flange_cover_end:g}','mm'),
             ('Alma · posições × níveis por ponta',f'{c.web_rows} × {c.web_levels}','un'),
             ('Alma · passo / gabarito / borda perfil / borda tala',f'{c.web_pitch:g} / {c.web_gauge:g} / {c.web_member_end:g} / {c.web_cover_end:g}','mm'),
             ('Parafuso / furo / dedução líquida',f'{c.db:g} / {c.hole_diameter:g} / {g.get("dn",0):g}','mm'),
             ('Classe do parafuso',c.bolt,'—'),('Rosca nos planos de corte','Não, exclusão verificada' if c.threads_excluded_verified else 'Sim','—')]
    for key,label in [('member','Perfis'),('flange','Talas de mesa'),('web','Talas de alma')]:
        s=r.get('materials',{}).get(key,{})
        rows.append((label+' · aço / fy / fu',f'{s.get("name","—")} / {s.get("fy","—")} / {s.get("fu","—")}','MPa'))
    rows += [('Comprimento local entre filas · mesa / alma',f'{max(c.gap+2*c.flange_member_end,c.flange_pitch):g} / {max(c.gap+2*c.web_member_end,c.web_pitch):g}','mm'),
             ('Modelo local','Talas independentes; K=1 entre filas completas; sem contato entre pontas','—'),
             ('Distribuição','Elástica por rigidez das talas; extremidades locais rígidas comuns','—'),
             ('Política mínima',c.minimum_action_policy+' · '+c.minimum_reference,'—')]
    return rows


def verification_rows(r):
    rows=[]
    for q in r.get('result_rows',[]):
        if q['demand']==0:continue
        unit=q['units'];factor=KGF if unit=='N' else KGF*1000 if unit=='N mm' else 1.
        unit='kgf' if unit=='N' else 'kgf·m' if unit=='N mm' else unit
        rows.append((q['component_family']+' · '+q['label'],
                     number(q['demand']/factor),number(q['capacity']/factor),unit,
                     number(q['utilization']), 'Atende' if q['status']=='PASS' else 'Não atende',
                     q['id'].split(':')[0]+' · '+q['component']+'\n'+q['reference']))
    seen=set()
    for item in r.get('issues',[]):
        if item['severity'] not in ('engineering_pending','service_pending','unsupported_scope','invalid_input','invalid_geometry','detail_fail'):continue
        code=item.get('code',item['text'])
        if code in seen:continue
        seen.add(code)
        rows.append((item['text'],'—','—','—','—','Pendente' if 'pending' in item['severity'] else 'Conferir',item.get('reference','')))
    rows.append(('Conclusão da ligação','—','—','—','—',STATUS.get(r['status'],r['status']),
                 'Resultados parciais. Qualificação das rupturas biaxiais e integração das verificações locais ainda em curso.'))
    return rows


def table(doc,headers,rows):
    t=doc.add_table(rows=1,cols=len(headers));t.style='Light Shading Accent 1'
    for cell,text in zip(t.rows[0].cells,headers):cell.text=str(text)
    repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in rows:
        for cell,value in zip(t.add_row().cells,row):cell.text=str(value)
    for row in t.rows:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.space_after=Pt(2)
                for run in paragraph.runs:run.font.size=Pt(8)
    return t


def report_docx(c,summary=False):
    r=evaluate(c) # never trust a cached or caller-supplied report result
    d=Document();s=d.sections[0]
    s.top_margin=s.bottom_margin=Cm(1.6);s.left_margin=s.right_margin=Cm(1.5)
    style=d.styles['Normal'];style.font.name='Calibri';style.font.size=Pt(10)
    d.add_heading('Emenda W por talas',0)
    d.add_paragraph(c.project)
    d.add_paragraph('Memória resumida' if summary else 'Memória completa',style='Subtitle')
    d.add_paragraph(STATUS.get(r['status'],r['status']))
    d.add_paragraph('Uma combinação estática simultânea, já majorada. N positivo representa tração; N negativo, compressão. M forte atua no plano da alma; M fraco, no plano das mesas. Não há majoração adicional das ações informadas. A análise global dos membros permanece no Robot.')
    d.add_heading('1. Entradas e propriedades geométricas',1)
    table(d,('Parâmetro','Valor / descrição','Unidade'),input_rows(c,r))
    d.add_heading('2. Resultados das verificações',1)
    table(d,('Componente e verificação','Solicitação','Resistência','Un.','Índice','Resultado','Caso / peça / referência'),verification_rows(r))
    if not summary:
        d.add_heading('3. Geometria da ligação',1)
        if not input_errors_for_drawing(r):
            d.add_picture(BytesIO(image_bytes(c)),width=Cm(17.7))
        d.add_heading('4. Modelo e distribuição dos esforços',1)
        d.add_paragraph('N e M forte são transferidos pelas mesas no braço nominal d−tf. M fraco e V paralelo às mesas são divididos entre os dois conjuntos de talas de mesa. Dentro de cada conjunto, áreas, inércias próprias e braços das peças determinam a distribuição. Os grupos de parafusos são elásticos e analisados separadamente em cada ponta. As pontas estão em série: suas resistências não se somam.')
        d.add_paragraph('A hipótese de extremidades locais rígidas comuns às talas foi adotada pelo projetista. Isso não representa engaste global da barra. Não se atribui às talas uma seção composta para aumentar a resistência à flambagem.')
        dist=[]
        for load in r.get('cases',[]):
            for pos,flange in load['flanges'].items():
                for piece in flange['distribution']['pieces']:
                    dist.append((load['case']['id'],pos+' / '+piece['name'],number(piece['N']/KGF),
                                 number(piece['V']/KGF),number(piece['moment_mid']/(KGF*1000))))
        table(d,('Caso','Tala','N (kgf)','V (kgf)','M no centro (kgf·m)'),dist)
        d.add_heading('5. Detalhamento, condições e limites',1)
        for item in r.get('issues',[]):d.add_paragraph(item['text']+' '+item.get('reference',''))
        d.add_paragraph('Base normativa: ABNT NBR 8800:2024, versão corrigida 2025, arquivo fornecido. Distribuição convencional: Fakury, §10.14.7. Flexão no plano das talas e grupos elásticos: SCNZ CON3102, pp.4–5; SCI P358, §6.6. Coeficientes de resistência estrangeiros não substituem os da NBR.')
    d.add_paragraph('Identificação do cálculo: '+COMPONENT_VERSION+' · SHA256 '+input_digest(c))
    stream=BytesIO();d.save(stream);return stream.getvalue()


def input_errors_for_drawing(r):
    return r.get('status')=='INVALID_INPUT'
