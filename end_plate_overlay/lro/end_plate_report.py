"""Memória de end plate: figuras, dados, referências, contas e premissas finais."""
from .display_precision import calculated_text
from .display_precision import display_format, display_value
from io import BytesIO
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from .models import STEELS,KGF,VERSION
from .package_identity import PACKAGE_ID as VERSION  # display only; native serializers remain frozen
from .end_plate import NBR,DG,SCI,evaluate,input_digest,method_revision,MOMENT_GROUPS
from .end_plate_drawing import image_bytes
from .end_plate_presentation import summary_lines,SCOPE_NOTICE
from .report import table,number,display,decimal_text,hyperlink,BRAND,LINK,_math,group,sub,frac,power,radical

REFERENCES=[NBR+' — 6.1.2.3, 6.1.5.2, 6.2, 6.3, 6.5 e 5.7; coeficientes γa1=1,10 e γa2=γw2=1,35.',
            DG+' — 3.2, 3.5, 3.7.5 (eq.3-38 a 3-41 e figura 3-17), 3.7.6, 4.2.2 (eq.4-3), 5.1.1 e 5.3; tabelas 5-9 e 5-10; exemplo pp.125–126 e 129. Modelo 4E de chapa espessa, sem nervuras.',
            SCI+' — recomendações de detalhamento para end plate rotulada de altura total; complemento de geometria, sem conversão de capacidades das tabelas.']

DG_4ES_REFERENCE=(DG+' — 3.7.4 (eq.3-36), 3.7.5 (eq.3-38 a 3-41), 3.7.6; '
                  '4.2.5 (eq.4-4 e figura 4-3); 5.1 e 5.3.1; tabelas 5-9 e 5-11; '
                  'tabela A-2 para coluna contínua sem enrijecedores. Modelo 4ES de chapa espessa, '
                  'com duas nervuras externas e juntas CJP compatíveis. Exemplo 5.3-2 usado somente '
                  'para conferência dos componentes aplicáveis, sem crédito aos reforços de coluna do exemplo.')

DG_8ES_REFERENCE=(DG+' — edição 2023; tabela 5-16, p.119 (chapa 8ES); tabela A-5(a), '
                  'p.269 e figura A-5(a), p.270 (coluna contínua sem enrijecedores); '
                  'tabela 5-9, p.112 (domínio ensaiado); eq.3-36, p.43; CJP, p.45; '
                  'eq.4-3, p.51 e eq.4-4/figura 4-3, pp.52–53. Exemplo 5.3-7, '
                  'pp.180–188, usado apenas como referência de componentes: detalhe de 16 '
                  'parafusos p.181, CJP p.185 e transferência local da alma pp.186–187. '
                  'O exemplo não comprova uma ligação completa dentro do domínio: a largura '
                  'da chapa excede a faixa da tabela 5-9 e as verificações da coluna são remetidas a outros exemplos.')


def eight_es_case(doc,c,case,actions):
    """Describe one complete case without borrowing the other case's results."""
    ac=case['actions'];top=ac['M']>0
    end='superior' if top else 'inferior'
    pivot=c.beam.d-c.beam.tf/2 if top else c.beam.tf/2
    indices=(1,2,3,4) if top else (8,7,6,5)
    active=[c.rows[i-1] for i in indices]
    doc.add_paragraph('Estado do caso: '+('calculado' if case['status']=='calculated' else 'não resolvido')+
                      '; V='+number(ac['V'],3)+' N; N='+number(ac['N'],3)+' N; M='+number(ac['M'],3)+' Nmm. '
                      'Extremidade tracionada efetiva: '+end+'; oito parafusos ativos nas linhas '+
                      ', '.join(str(i) for i in indices)+'. Pivô de compressão em y='+number(pivot,3)+' mm.')
    doc.add_paragraph('Quatro braços físicos h1 a h4, na ordem da extremidade ativa para o centro: '+
                      '; '.join('h'+str(i)+'='+number(h,3)+' mm' for i,h in enumerate(c.tension_arms,1))+
                      '. Coordenadas y correspondentes: '+', '.join(number(y,3) for y in active)+' mm; dois parafusos por linha.')
    if not case['checks'] or not actions:return
    doc.add_paragraph('Distribuição deste caso: Ft=Meq/[2(h1+h2+h3+h4)]='+number(actions['bolt_tension'],3)+
                      ' N por parafuso ativo; T=8Ft='+number(actions['T'],3)+' N; C=max(T−N;0)='+
                      number(actions['C'],3)+' N. Fv=|V|/16='+number(actions['bolt_shear'],3)+
                      ' N em cada um dos 16 parafusos físicos. Os oito restantes recebem somente essa parcela de cisalhamento.')
    doc.add_paragraph('Transferência deste caso: Ff='+number(actions['flange_transfer_force'],3)+' N; Fc='+
                      number(actions['flange_compression_force'],3)+' N; Ff/2='+number(actions['local_transfer_force'],3)+
                      ' N. lwt=pfi+pb+152,4='+number(actions['web_tension_length'],3)+' mm; lws=min(hw−lwt;hw/2)='+
                      number(actions['web_shear_weld_length'],3)+' mm, com hw='+number(actions['web_physical_height'],3)+
                      ' mm. A faixa de tração começa na face interna da mesa '+end+
                      '; a faixa de cisalhamento é distinta, sem deduzir uma segunda faixa de tração inativa.')
    doc.add_paragraph('Espessuras requeridas deste caso: tp,req='+number(actions['tp_required'],6)+
                      ' mm; tfc,req='+number(actions['column_tf_required'],6)+
                      ' mm. A qualificação sem alavanca exige ambas as espessuras e todas as condições de fonte, domínio e nervuras CJP; os resultados abaixo conservam a qualificação própria deste caso.')


def equation_lines(doc,expressions):
    """Keep the deliberately split native equation together on one page."""
    for i,expression in enumerate(expressions):
        _math(doc,expression)
        doc.paragraphs[-1].paragraph_format.keep_with_next=i<len(expressions)-1

def compact_outcome(row):
    if not row.numerically_valid:return 'Falha numérica'
    if not row.applicable:return 'N/A'
    if row.passed and not getattr(row,'source_qualified',True):return 'Não qualificado'
    if row.category=='Condição do método':return 'Método: atende' if row.passed else 'Método: falha'
    if not row.passed:return 'Não atende'
    if not getattr(row,'no_prying_qualified',True):return 'Não qualificado'
    return 'Atende'


def equation(doc,row):
    i=row.id
    if i in ('ep_extension_shear_yield','ep_extension_shear_rupture','ep_beam_web_local_tension','ep_weld_cjp_flange_local','ep_weld_cjp_web_local','ep_weld_cjp_web_shear'):
        for part in row.equation.split('; '):_math(doc,group(part))
    elif i in ('ep_plate_rigidity','ep_column_rigidity'):
        _math(doc,group(sub('t','req'),' = ',radical(frac(group('1,10 ',sub('M','eq'),' max(',sub('γ','a1'),'; 1/0,90)'),group(sub('f','y'),' Y')))))
    elif i in ('ep_plate_prying','ep_column_prying'):
        _math(doc,group(sub('t','req'),' = ',radical(frac(group('4(b − ',sub('d','b'),'/2)',sub('F','t,0,Sd'),sub('γ','a1')),group('p ',sub('f','u'))))))
    elif i=='ep_bolt_interaction':
        _math(doc,group('η = ',power(group('(',frac(sub('F','t,Sd'),sub('F','t,Rd')),')')),' + ',power(group('(',frac(sub('F','v,Sd'),sub('F','v,Rd')),')')),' ≤ 1'))
    elif i=='ep_plate_yield':_math(doc,group(sub('M','Rd'),' = ',frac(group(sub('f','y'),power(sub('t','p')),sub('Y','p')),sub('γ','a1'))))
    else:_math(doc,group(row.equation))

def create_report(c,r,detailed=False):
    # Recompute from current inputs; a caller's prior result cannot be exported.
    if c.kind=='pinned':
        from .end_plate_pinned_report import create_pinned_report
        return create_pinned_report(c,detailed)
    from .end_plate_moment_summary import brief_report,complete_report
    return complete_report(c) if detailed else brief_report(c)
