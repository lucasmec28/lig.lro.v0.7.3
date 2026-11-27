"""Full-depth nominal V/N report. Brief version always has exactly two tables."""
from io import BytesIO
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from .models import STEELS, KGF
from .end_plate_pinned_nv import CRITERION, SCOPE, REVISION
from .end_plate_inclined import LOAD_NOTE, ANGLE_NOTE, PROCESSES, POSITIONS, AWS


def fmt(x, digits=2):
    return f'{x:,.{digits}f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def create_pinned_report(c,detailed=False):
    from .end_plate import evaluate, input_digest
    from .end_plate_drawing import image_bytes
    from .report import table
    r=evaluate(c)
    if not r.checks or any(i.severity=='error' for i in r.issues):
        raise ValueError('Corrija os dados ou a geometria antes de exportar a memória.')
    d=Document();sec=d.sections[0]
    sec.page_width=Inches(8.27);sec.page_height=Inches(11.69)
    sec.top_margin=sec.bottom_margin=Inches(.55)
    sec.left_margin=sec.right_margin=Inches(.6)
    for name in ('Normal','Title','Subtitle','Heading 1','Heading 2'):
        sty=d.styles[name];sty.font.name='Arial';sty.font.color.rgb=RGBColor.from_string('18384B')
    d.styles['Normal'].font.size=Pt(9)
    d.styles['Normal'].paragraph_format.space_after=Pt(3)
    d.styles['Title'].font.size=Pt(18)
    d.styles['Heading 1'].font.size=Pt(12)
    d.styles['Heading 1'].paragraph_format.space_before=Pt(10)
    d.styles['Heading 1'].paragraph_format.space_after=Pt(4)
    d.styles['Heading 2'].font.size=Pt(10)
    d.core_properties.title='End plate rotulada — V e N'
    d.core_properties.author='LRO Soluções de Engenharia LTDA.'
    d.add_paragraph('End plate rotulada',style='Title')
    d.add_paragraph(c.project)
    p=d.add_paragraph();p.add_run(r.status).bold=True
    d.add_paragraph('Chapa de altura total soldada à alma e às duas mesas; parafusada à mesa da coluna. '+
                    'Esforços estáticos de cálculo. N positivo: tração; N negativo: compressão.')
    d.add_paragraph('Critério: V na alma e em suas soldas; N na seção completa. '+
                    'O esforço axial nas soldas é proporcional à área de cada parte da seção.')
    d.add_paragraph('Convenção das entradas: N paralelo à barra (tração +; compressão −); V perpendicular à barra, no plano da alma. '+
                    'V+ é o sentido obtido ao girar o eixo que se afasta da coluna 90° no sentido horário no croqui. Esforços já combinados e majorados; o app faz a decomposição.')
    a=r.geometry['actions'];share=a['section_shares'];b=c.beam;s=c.support
    def steel(k):
        m=STEELS[k];return f'{k}; fy={fmt(m.fy,0)}; fu={fmt(m.fu,0)} MPa'
    inputs=[
        ('Esforços locais informados',f'V={fmt(c.V/KGF)} kgf; N={fmt(c.N/KGF)} kgf; M=0'),
        ('Conferência mínima',f'Fator={fmt(r.minimum_factor,4)}; V={fmt(a["V"]/KGF)} kgf; N={fmt(a["N"]/KGF)} kgf; NBR 6.1.5.2' if c.norm_minimum else 'Desativada; dimensionamento com os esforços informados'),
        ('Viga',f'{b.name}; d={fmt(b.d)}; bf={fmt(b.bf)}; tw={fmt(b.tw)}; tf={fmt(b.tf)} mm; A={fmt(b.area)} mm²'),
        ('Aço da viga',steel(c.beam_steel)),
        ('Coluna',f'{s.name}; d={fmt(s.d)}; bf={fmt(s.bf)}; tw={fmt(s.tw)}; tf={fmt(s.tf)} mm'),
        ('Aço da coluna',steel(c.support_steel)),
        ('Chapa',f'{fmt(c.bp)} × {fmt(c.hp)} × {fmt(c.tp)} mm; '+steel(c.plate_steel)),
        ('Parafusos',f'{c.n} linhas × 2 = {c.count}; Ø{fmt(c.db)} mm; {c.bolt}; rosca '+('no plano de corte' if c.threads else 'fora do plano de corte')),
        ('Furação',f'Furo padrão Ø{fmt(c.dh)} mm; dedução líquida={fmt(c.dn)} mm; passo={fmt(c.pitch)} mm; gabarito={fmt(c.gauge)} mm'),
        ('Bordas da chapa',f'Horizontal={fmt((c.bp-c.gauge)/2)} mm; vertical={fmt(c.rows[0]+c.ext_top)} mm; extensão em cada mesa={fmt(c.overhang)} mm'),
        ('Soldas contínuas',f'Alma: w={fmt(c.weld)} mm; mesas: w={fmt(c.flange_weld_size)} mm; fw={fmt(c.fw,0)} MPa; filetes internos/externos nas mesas'),
        ('Áreas para N',f'Amesa={fmt(share["flange_area"])} mm² por mesa; Aalma+concordâncias={fmt(share["web_area"])} mm²; A={fmt(b.area)} mm²'),
        ('Distribuição de N',f'Nalma={fmt(share["N_web"]/KGF)} kgf; Nmesa={fmt(share["N_flange"]/KGF)} kgf em cada mesa, no caso de dimensionamento'),
        ('Tração por linha', '; '.join(f'{i+1}: {fmt(F/KGF)} kgf' for i,F in enumerate(a['normal_rows']))+'; dois parafusos por linha'),
    ]
    if c.inclination:
        inputs.insert(1,('Inclinação e corte',f'α={fmt(c.inclination)}°; positivo sobe ao se afastar da coluna. dc=d/cosα={fmt(c.plate_depth)} mm; tfc={fmt(c.plate_tf)} mm; passo e sobras na vertical'))
        inputs.insert(3,('Esforços na chapa',f'Nch={fmt(a["N_plate"]/KGF)} kgf; Vch={fmt(a["V_plate"]/KGF)} kgf, no caso de dimensionamento. Nch+ afasta da coluna; Vch+ desce'))
        inputs.extend([
            ('Decomposição', 'Nch=N cosα+V senα; Vch=V cosα−N senα. N e V locais preservados para viga e soldas'),
            ('Cortes da chapa',f'Vcorte=|Vch,alma|+2|Vch,mesa|={fmt(a["plate_shear_path"]/KGF)} kgf; mantém o fluxo interno quando há cancelamento de componentes'),
            ('Contato por linha','; '.join(f'{i+1}: {fmt(F/KGF)} kgf' for i,F in enumerate(a['compressive_rows']))+'; área total do corte='+fmt(a['contact_area'])+' mm²'),
        ])
        if abs(c.inclination)>30:
            inputs.append(('Execução das soldas',PROCESSES[c.weld_process]+'; '+POSITIONS[c.weld_position]))
        wg=a['weld_geometry'];gargantas=[]
        for side,label in [('top','superior'),('bottom','inferior')]:
            ext,inner=wg[side]
            def throat(seg):return fmt(seg['throat'])+' mm' if seg['qualified'] else 'pendente'
            gargantas.append(label+': externa '+throat(ext)+', internas '+throat(inner))
        inputs.append(('Gargantas efetivas','Mesa '+'; mesa '.join(gargantas)+'. a=wcalc cos(ψ/2)−Z, ψ=90°±α'))
    d.add_paragraph('Entradas e propriedades geométricas',style='Heading 1')
    table(d,['Parâmetro','Valor adotado'],inputs,[1.35,5.7])
    d.add_paragraph('Resultados das verificações',style='Heading 1')
    result_rows=[]
    for row in r.summary_checks:
        unit=row.unit;scale=KGF if unit=='N' else 1.
        if unit=='N':unit='kgf'
        sd=fmt(row.demand/scale,3) if row.applicable else '—'
        rd=fmt(row.resistance/scale,3) if row.applicable else '—'
        result_rows.append((row.name,sd,rd,unit,fmt(row.ratio,3) if row.applicable else '—',row.outcome))
    table(d,['Verificação / componente','Solicitação','Resistência / limite','Unid.','Índice','Resultado'],result_rows,[2.35,.85,.95,.45,.5,1.95])
    d.add_paragraph('Quadro por componente: mostra a verificação de maior índice de cada grupo. '+
                    'Índices de espessura representam tnecessária/tinformada; não são frações da capacidade global da ligação.')
    if any(not getattr(row,'source_qualified',True) for row in r.checks):
        d.add_paragraph('Soldas das mesas: a resistência e o índice parciais consideram somente trechos com garganta definida. A conclusão permanece pendente; conferir os dados de execução e o detalhe do lado agudo.')
    d.add_paragraph(SCOPE)
    if a['C']>0:
        d.add_paragraph('Compressão: especificar faces da chapa e da coluna usinadas e ajustadas para contato, conforme NBR 6.6.2. A área resistente adotada é limitada à projeção da seção da viga.')
    for issue in r.issues:
        d.add_paragraph('Aviso: '+issue.text+' ['+issue.reference+']')
    if detailed:
        d.add_paragraph('Geometria da ligação',style='Heading 1').paragraph_format.page_break_before=True
        d.add_picture(BytesIO(image_bytes(c)),width=Inches(7.))
        d.add_paragraph('Desenho ilustrativo proporcional às entradas; complementar as informações de fabricação.')
        d.add_paragraph('Como informar os esforços',style='Heading 1')
        d.add_paragraph(LOAD_NOTE)
        d.add_paragraph(ANGLE_NOTE)
        if c.inclination:
            d.add_paragraph('Transformação para a chapa',style='Heading 2')
            d.add_paragraph(f'α={fmt(c.inclination)}°; cosα={fmt(c.angle_cos,6)}. Nch=N cosα+V senα={fmt(a["N_plate"])} N; Vch=V cosα−N senα={fmt(a["V_plate"])} N, no caso de dimensionamento.')
            d.add_paragraph(f'Altura do corte dc=d/cosα={fmt(c.plate_depth)} mm; hp=dc+2×sobra={fmt(c.hp)} mm. Soldas oblíquas: '+AWS+'.')
            for side,label in [('top','Mesa superior'),('bottom','Mesa inferior')]:
                for seg,location in zip(a['weld_geometry'][side],['externa','internas (cada uma)']):
                    d.add_paragraph(f'{label}, solda {location}: ψ={fmt(seg["angle"])}°; wcalc={fmt(seg["leg"])} mm; Lútil={fmt(seg["length"])} mm; Z='+('não definido' if seg['z_loss'] is None else fmt(seg['z_loss'])+' mm')+f'; aef={fmt(seg["throat"])} mm; Aef={fmt(seg["area"])} mm².'+(' Parcela sem crédito; conclusão pendente.' if not seg['qualified'] else ''))
        d.add_paragraph('Premissas e referências',style='Heading 1')
        for note in c.assumptions:d.add_paragraph(note)
        d.add_paragraph('Resistências: ABNT NBR 8800:2024, versão corrigida 2025. γa1=1,10; γa2=γw2=1,35. '+
                        'Complemento explícito para flexão/estabilidade das faixas da chapa: AISC 360-16 F11, resistência nominal dividida por γa1; interação V/M do Manual AISC, Eq.10-5. '+
                        'Distribuição nominal V/N conforme critério de projeto definido em 27/11/2026.')
        d.add_paragraph('Verificações detalhadas',style='Heading 1')
        for row in r.checks:
            d.add_paragraph(row.name,style='Heading 2')
            d.add_paragraph(row.reference)
            d.add_paragraph(row.equation)
            d.add_paragraph(row.substitution)
            if row.variables:d.add_paragraph(row.variables)
            p=d.add_paragraph();p.add_run('Resultado: '+row.outcome+'; índice='+fmt(row.ratio,4)+'. Caso: '+row.case+'.').bold=True
        d.add_paragraph('Distribuição e alavanca por linha',style='Heading 1')
        for key,label in [('plate','Chapa'),('column','Mesa da coluna')]:
            for i,x in enumerate(a['prying'][key],1):
                d.add_paragraph(f'{label}, linha {i}: Ft,0,Sd={fmt(x["demand"])} N; Ft,Rd disponível={fmt(x["available_bolt_tension"])} N; '+
                    f'b={fmt(x["b"])} mm; aef={fmt(x["a_effective"])} mm; p={fmt(x["p"])} mm; delta={fmt(x["delta"],4)}; '+
                    'beta='+('—' if x['beta'] is None else fmt(x['beta'],4))+'; alpha='+('—' if x['alpha'] is None else fmt(x['alpha'],4))+'; tnecessária='+('não determinada: parafuso insuficiente' if x['flexible_minimum'] is None else fmt(x['flexible_minimum'],3)+' mm')+'.')
    if c.notes:d.add_paragraph('Observações do projeto: '+c.notes)
    d.add_paragraph('Revisão '+REVISION+' · Entradas SHA-256: '+input_digest(c)).runs[0].font.size=Pt(6)
    for t in d.tables:
        for row in t.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    for run in p.runs:run.font.size=Pt(8)
    out=BytesIO();d.save(out);return out.getvalue()
