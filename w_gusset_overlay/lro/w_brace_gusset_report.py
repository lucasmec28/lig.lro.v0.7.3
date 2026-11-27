"""Fresh Word export. Summary has EXACTLY two editable native Word tables."""
from io import BytesIO
from .w_brace_gusset import evaluate,NBR,REVISION,GA1,GA2,GW2,END_AXIS_CRITERION,stability_data,stability_geometry,GUSSET_LE_NOTE,AUTO_GUSSET_REFERENCE,BRACE_LE_NOTE,AUTO_BRACE_REFERENCE

def status_text(r):
    if r['status']=='FAIL':return 'Há verificações que não atendem'+(' e verificações pendentes' if r['pending'] else '')
    if r['pending']:return 'Verificação parcial — existem estados-limite pendentes'
    if r['warnings']:return 'Resistências calculadas atendidas — conferir os avisos de detalhamento'
    return 'Verificações principais atendidas no domínio adotado'


def fmt(x,d=2):
    return '—' if x is None else f'{x:,.{d}f}'.replace(',','_').replace('.',',').replace('_','.')

def input_rows(c,r):
    from .models import STEELS,BOLTS
    g=r['geometry'];b=g['brace'];co=g['column']
    rows=[('Identificação',c.project or 'Não informada'),
      ('Esforços de cálculo',f'Tração {fmt(c.tension_N/1000)} kN; compressão {fmt(c.compression_N/1000)} kN'),
      ('Esforços usados nas verificações','; '.join(x['name']+' '+fmt(x['N']/1000)+' kN' for x in r.get('cases',[]))+'; mínimo de 45 kN conforme 6.1.5.2'),
      ('Diagonal',c.brace+f'; d / bf / tw / tf = {fmt(b["d"])} / {fmt(b["bf"])} / {fmt(b["tw"])} / {fmt(b["tf"])} mm'),
      ('Coluna',c.column+f'; d / bf / tw / tf = {fmt(co["d"])} / {fmt(co["bf"])} / {fmt(co["tw"])} / {fmt(co["tf"])} mm'),
      ('Aços',f'Diagonal: {c.brace_steel}; coluna: {c.column_steel}; gusset: {c.plate_steel}'),
      ('Resistências dos materiais','; '.join(label+' fy/fu = '+fmt(STEELS[name].fy,0)+'/'+fmt(STEELS[name].fu,0)+' MPa' for label,name in [('Diagonal',c.brace_steel),('coluna',c.column_steel),('gusset',c.plate_steel)])),
      ('Material dos parafusos',f'fub = {fmt(BOLTS[c.bolt],0)} MPa'),
      ('Inclinação e gusset',f'Inclinação {fmt(c.theta)}°; espessura {fmt(c.plate_t)} mm; margem superior na ponta {fmt(c.top_margin)} mm'),
      ('Contorno confirmado','Borda superior a 35° da diagonal; borda inferior paralela, afastada 20 mm'),
      ('Folgas confirmadas','Coluna–ponta: 10 mm na horizontal; gusset–mesas completas: 10 mm no eixo da diagonal'),
      ('Parafusos',f'{g["n"]} × Ø {fmt(c.db)} mm; {c.bolt}; um plano de corte; '+('rosca no plano' if c.threads else 'rosca fora do plano')),
      ('Arranjo',f'{c.rows} posições ao longo da diagonal × {c.columns} linhas na altura; passos {fmt(c.pitch)} × {fmt(c.gauge)} mm'),
      ('Distâncias longitudinais',f'Ponta da diagonal–1º parafuso {fmt(c.brace_end)} mm; último parafuso–ponta do gusset {fmt(c.gusset_end)} mm'),
      ('Furos',f'Padrão Ø {fmt(g["dh"])} mm; desconto líquido {fmt(g["dh_net"])} mm; '+('broqueados' if c.drilled else 'processo não declarado; acréscimo de 2 mm')),
      ('Comprimentos derivados',f'Gusset no eixo até a ponta {fmt(g["tip"])} mm; recorte {fmt(g["cope"])} mm; raiz soldada {fmt(g["root_length"])} mm'),
      ('Seção recortada',f'Ag = {fmt(g["Ag_rec"])} mm²; An = {fmt(g["An_rec"])} mm²; núcleo d × tw, sem crédito dos raios'),
      ('Faixa nominal do gusset',f'b = {fmt(g["width_gusset"])} mm; Ag = {fmt(g["Ag_gusset"])} mm²; An = {fmt(g["An_gusset"])} mm²; faixa equivalente'),
      ('Soldas',f'Dois filetes; perna {fmt(c.weld_leg)} mm; fw = {fmt(c.fw,0)} MPa'),
      ('Posição na coluna',f'Distância à extremidade mais próxima {fmt(c.column_end)} mm; zero = hipótese conservadora de extremidade'),
      ('Montagem dos parafusos','Protensão inicial declarada' if c.pretensioned else 'Protensão inicial não declarada'),
      ('Coeficientes de resistência',f'γa1 = {fmt(GA1)}; γa2 = {fmt(GA2)}; γw2 = {fmt(GW2)}; sem fator adicional nos esforços'),
      ('Excentricidade física',f'e = (tw + tg)/2 = {fmt(g["lap_e"])} mm; efeito idealizado por critério do responsável técnico')]
    if c.compression_N>0:
        rows.append(('O que é Le do trecho recortado?',BRACE_LE_NOTE))
        rows.append(('O que é Le da faixa do gusset?',GUSSET_LE_NOTE))
        lengths=stability_data(c,g);dims=stability_geometry(g)
        for part,title in [('brace','Diagonal recortada'),('gusset','Faixa do gusset')]:
            item=lengths[part]
            value=('Le = '+fmt(item['Le'])+' mm; informado diretamente' if item['mode']=='direct' else
                   'L = '+fmt(item['L'])+' mm; K = '+fmt(item['K'],3)+'; Le = K × L = '+fmt(item['Le'])+' mm; '+item['source'])
            rows.append(('Estabilidade — '+title,value+('; pendente: valor não informado' if item['Le']<=0 else '')))
        rows.append(('Medidas geométricas de referência',f'D total = {fmt(dims["D_total"])}; D livre = {fmt(dims["D_after_last"])}; G eixo = {fmt(dims["G_axis"])} mm. Automático: Le do recorte = 2 × D total; Le do gusset = 1,20 × G eixo.'))
        rows.append(('Referência adicional de vínculos/método',c.stability_source or 'Não informada para modos manuais ou contenção local da coluna. Critérios automáticos registrados acima.'))
    rows.append(('Critério de extremidade','Idealização estática adotada pelo responsável técnico por analogia a 6.1.8.2; efeito da excentricidade unilateral desprezado.'))
    rows.append(('Contenção local da coluna','Deslocamento relativo entre mesas impedido — declaração do projetista' if c.column_restrained else 'Não declarada'))
    if r['warnings']:rows.append(('Avisos de detalhamento','\n'.join(r['warnings'])))
    return rows

def result_rows(r,summary=True):
    checked=[q for q in r['checks'] if q['demand'] is not None]
    if summary:
        by={}
        for q in checked:
            key=(q['group'],q['name'])
            if key not in by or (q['utilization'] is None or q['utilization']>(by[key]['utilization'] if by[key]['utilization'] is not None else -1)):
                by[key]=q
        checked=list(by.values())
    order={v:i for i,v in enumerate(['Parafusos','Diagonal recortada','Gusset','Soldas','Coluna'])}
    checked.sort(key=lambda q:order.get(q['group'],99))
    result=[]
    for q in checked:
        divisor=1000 if q['unit']=='N' else 1
        unit='kN' if q['unit']=='N' else q['unit']
        label=q['group']+' — '+q['name']
        if not summary:label+='\n'+q['reference']+(' · '+q['note'] if q['note'] else '')
        result.append((label,q['case'],fmt(q['demand']/divisor)+' '+unit,
                       (fmt(q['capacity']/divisor)+' '+unit) if q['capacity'] is not None else '—',
                       fmt(q['utilization'],3),q['status']))
    seen=set()
    for q in r['checks']:
        if q['demand'] is None and q['name'] not in seen:
            seen.add(q['name']);result.append((q['group']+' — '+q['name'],'—','—','—','—','NÃO VERIFICADO'))
    return result

def report_docx(c,summary=False):
    from docx import Document
    from docx.shared import Inches,Pt,RGBColor
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    r=evaluate(c)
    if r['errors'] or r['status']=='NO_LOAD':raise ValueError('Informe geometria e esforços válidos antes de emitir a memória.')
    doc=Document();sec=doc.sections[0];sec.page_width=Inches(8.5);sec.page_height=Inches(11)
    sec.left_margin=sec.right_margin=Inches(.65);sec.top_margin=sec.bottom_margin=Inches(.6)
    for name in ('Normal','Title','Heading 1','Heading 2'):
        st=doc.styles[name];st.font.name='Calibri';st.font.color.rgb=RGBColor(0,0,0)
    doc.styles['Normal'].font.size=Pt(10)
    doc.styles['Normal'].paragraph_format.space_after=Pt(4)
    doc.styles['Title'].font.size=Pt(18)
    doc.styles['Title'].paragraph_format.space_after=Pt(6)
    doc.styles['Heading 1'].paragraph_format.space_before=Pt(10)
    doc.styles['Heading 1'].paragraph_format.space_after=Pt(5)
    for style in doc.styles:
        for border in list(style.element.iter(qn('w:pBdr'))):border.getparent().remove(border)
    doc.add_paragraph('Ligação de contraventamento W com gusset','Title')
    doc.add_paragraph(('Memória resumida' if summary else 'Memória completa')+' · '+REVISION+' · '+NBR)
    doc.add_paragraph(status_text(r)+'. Esforços já combinados e majorados; verificação global no Robot. Aplicam-se o domínio e os critérios de projeto registrados nas tabelas.')
    def table(headers,rows,widths):
        t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
        for col,w in zip(t.columns,widths):col.width=Inches(w)
        for cell,txt in zip(t.rows[0].cells,headers):cell.text=txt
        repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
        for values in rows:
            for cell,value in zip(t.add_row().cells,values):cell.text=str(value)
        for i,row in enumerate(t.rows):
            no_split=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(no_split)
            for j,(cell,w) in enumerate(zip(row.cells,widths)):
                cell.width=Inches(w);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                pr=cell._tc.get_or_add_tcPr();bs=OxmlElement('w:tcBorders')
                for side in ('top','left','bottom','right'):
                    tag=OxmlElement('w:'+side);tag.set(qn('w:val'),'single');tag.set(qn('w:sz'),'4');tag.set(qn('w:color'),'D9D9D9');bs.append(tag)
                pr.append(bs);shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'DFE9F1' if i==0 else ('F5F7F9' if i%2==0 else 'FFFFFF'));pr.append(shade)
                margins=OxmlElement('w:tcMar')
                for side in ('top','bottom','left','right'):
                    v=OxmlElement('w:'+side);v.set(qn('w:w'),'65');v.set(qn('w:type'),'dxa');margins.append(v)
                pr.append(margins)
                for p in cell.paragraphs:
                    p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0)
                    p.paragraph_format.line_spacing=1.03
                    p.alignment=WD_ALIGN_PARAGRAPH.LEFT if j==0 or len(headers)==2 else WD_ALIGN_PARAGRAPH.CENTER
                    for run in p.runs:run.font.size=Pt(9);run.bold=i==0
        return t
    doc.add_paragraph('Entradas e propriedades geométricas','Heading 1')
    table(['Item','Valor'],input_rows(c,r),[1.65,5.55])
    doc.add_paragraph('Resultados das verificações','Heading 1')
    if summary:doc.add_paragraph('Cada linha apresenta o caso governante entre tração e compressão. Índice = solicitação / resistência. Resultados nominais no plano; pendências incluídas na mesma tabela.')
    table(['Verificação','Caso','Solicitação','Resistência','Índice','Situação'],result_rows(r,summary),[2.65,.85,1.,1.,.5,1.2])
    if not summary:
        doc.add_paragraph('Geometria da ligação','Heading 1')
        from .w_brace_gusset_drawing import image_bytes
        doc.add_picture(BytesIO(image_bytes(c)),width=Inches(7.1))
        if c.compression_N>0:
            doc.add_paragraph('Comprimentos locais para a estabilidade em compressão','Heading 1')
            doc.add_picture(BytesIO(image_bytes(c,stability=True)),width=Inches(7.1))
            doc.add_paragraph(BRACE_LE_NOTE)
            if c.stability_mode=='auto':doc.add_paragraph(AUTO_BRACE_REFERENCE)
            doc.add_paragraph(GUSSET_LE_NOTE)
            if c.gusset_stability_mode=='auto':doc.add_paragraph(AUTO_GUSSET_REFERENCE)
        doc.add_paragraph('Critérios e limites do modelo','Heading 1')
        for text in [
            'Parafusos por contato, um plano de corte. Fv,Rd = α Ab fub / γa2, com α = 0,45 para rosca no plano e 0,56 fora da rosca em parafusos de alta resistência. A307 mantém 0,45. Pressão de contato: mínimo entre 1,2 lc t fu e 2,4 db t fu, dividido por γa2. Considerada limitação de deformação do furo em serviço.',
            'A seção remanescente da diagonal é representada pelo núcleo retangular d × tw, sem crédito dos raios remanescentes. As mesas completas não são mantidas como área resistente do trecho recortado. Furação deduzida conforme 5.2.4. Caminhos U e L explicitamente associados às parcelas do grupo nominal; Cts = 0,5.',
            'Gusset: faixa nominal de dispersão de 30°, simétrica em relação ao eixo da diagonal e limitada pelo contorno físico. Este parâmetro é distinto dos 35° da borda superior. A faixa é limitada também pela projeção sobre a raiz soldada e recebe a força total. Método de largura efetiva complementar à NBR: Whitmore, conforme Dowswell, Engineering Journal, 2006, p. 92; resistências e coeficientes da NBR 8800.',
            'Soldas: grupo elástico de dois filetes verticais contínuos. Resultantes H = N cos θ e V = N sen θ. Momento real no plano relativo ao centro da raiz. A solicitação máxima por unidade de comprimento é comparada a 2 a × 0,6 fw / γw2; sem aumento direcional de resistência.',
            'Coluna: efeitos locais avaliados com envelope da intensidade normal na raiz. Escoamento local e enrugamento da alma; flexão da mesa quando aplicável. A distância à extremidade controla os ramos normativos. A dispensa de flambagem lateral da alma depende da declaração de contenção relativa entre mesas, com referência identificada; caso contrário, o estado-limite fica pendente. As ações globais concorrentes na coluna devem ser tratadas no Robot.',
            'Compressão: faixa retangular equivalente e menor Ne entre flexão e limite torsional sem contribuição de empenamento. χ conforme 5.3; correção Le/r > 25 de 6.5.4(b), Errata 1:2025. No automático, o recorte usa K = 2,0 e L igual ao comprimento total recortado, por hipótese de balanço adotada pelo responsável técnico; o gusset usa K = 1,20 e L no eixo para uma única borda apoiada. Os modos manuais usam Le direto ou K × L explícitos, com referência de vínculos/método. Le não é igual às folgas de 10 mm. O comprimento global da barra e os demais vínculos permanecem no Robot. Dados manuais ausentes mantêm somente a verificação correspondente pendente.',
            'Os esforços de entrada são preservados. Em cada sentido presente, adota-se para verificação no mínimo 45 kN conforme 6.1.5.2; o valor original continua registrado. Esforço zero não cria um caso fictício de 45 kN. A recomendação de resistência da ligação em função da resistência global da barra de 6.1.5.3 depende da avaliação do responsável técnico no modelo global.'
        ]:doc.add_paragraph(text)
        doc.add_paragraph(END_AXIS_CRITERION)
        doc.add_paragraph('Propriedades e origem dos materiais','Heading 1')
        from .models import STEELS
        for name,label in [(c.brace_steel,'Diagonal'),(c.column_steel,'Coluna'),(c.plate_steel,'Gusset')]:
            s=STEELS[name];doc.add_paragraph(f'{label}: {name}; fy = {fmt(s.fy,0)} MPa; fu = {fmt(s.fu,0)} MPa. Fonte: {s.source}.')
        doc.add_paragraph('Perfil da diagonal: '+r['geometry']['brace']['source'])
        doc.add_paragraph('Perfil da coluna: '+r['geometry']['column']['source'])
        doc.add_paragraph('Equilíbrio na raiz','Heading 1')
        for key,val in r['details'].items():
            if key.endswith('_root'):
                doc.add_paragraph(f'{key[:-5]}: H = {fmt(val["H"]/1000)} kN; V = {fmt(val["V"]/1000)} kN; M = {fmt(val["M"]/1e6)} kN m; L = {fmt(val["L"])} mm.')
    buf=BytesIO();doc.save(buf);return buf.getvalue()
