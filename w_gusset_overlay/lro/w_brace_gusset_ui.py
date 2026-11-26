"""Compact form, current-geometry drawing, two native editable Word outputs."""
import hashlib
import json
from dataclasses import asdict,fields
from .w_brace_gusset import Case,FAMILY,REVISION,HOLES,demo,evaluate,geometry,input_errors,END_AXIS_CRITERION
from .w_brace_gusset_report import fmt,report_docx,input_rows,result_rows,status_text
from .models import profiles,STEELS

def signature(c):return hashlib.sha256(json.dumps(asdict(c),sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def render():
    import streamlit as st
    import pandas as pd
    from .w_brace_gusset_drawing import figure
    import matplotlib.pyplot as plt
    state=st.session_state
    initial=state.get('wwg_draft',asdict(Case()))
    for f in fields(Case):
        key='wwg_'+f.name
        if key not in state:state[key]=initial.get(f.name,getattr(Case(),f.name))
    # Display force fields in kN; the engine and saved draft remain N.
    for field in ('tension_N','compression_N'):
        key='wwg_display_'+field
        if key not in state:state[key]=initial.get(field,0.)/1000
    def example():
        for k,v in asdict(demo()).items():state['wwg_'+k]=v
        state['wwg_display_tension_N']=demo().tension_N/1000
        state['wwg_display_compression_N']=demo().compression_N/1000
        state.pop('wwg_calculated',None)
    st.title(FAMILY)
    st.caption('Alma parafusada ao gusset · filetes nos dois lados da chapa na mesa da coluna · '+REVISION)
    st.write('Informe os esforços de cálculo já combinados e majorados. A verificação global da diagonal e da coluna permanece no Robot.')
    st.button('Carregar exemplo ilustrativo',on_click=example,key='wwg_example',help='Preenche um exemplo hipotético identificado. Substitua os valores para calcular seu projeto.')
    st.text_input('Identificação da ligação',key='wwg_project',placeholder='Ex.: Contraventamento do eixo A')
    if state['wwg_project'].startswith('EXEMPLO'):st.info('Exemplo ilustrativo. Estes valores não foram extraídos de um projeto seu.')
    options=['']+[k for k,v in profiles().items() if v.family=='W']
    left,right=st.columns(2)
    with left:st.selectbox('Perfil W da diagonal',options,key='wwg_brace',format_func=lambda x:x or 'Selecione o perfil')
    with right:st.selectbox('Perfil W da coluna',options,key='wwg_column',format_func=lambda x:x or 'Selecione o perfil')
    left,right=st.columns(2)
    with left:st.number_input('Tração de cálculo (kN)',min_value=0.,key='wwg_display_tension_N',step=10.)
    with right:st.number_input('Compressão de cálculo (kN)',min_value=0.,key='wwg_display_compression_N',step=10.)
    state['wwg_tension_N']=state['wwg_display_tension_N']*1000
    state['wwg_compression_N']=state['wwg_display_compression_N']*1000
    st.subheader('Geometria e parafusos')
    def number(label,field,column=None,minimum=0.,step=5.):
        target=column or st
        return target.number_input(label,min_value=minimum,step=step,key='wwg_'+field)
    a,b,c=st.columns(3)
    number('Inclinação da diagonal (°)','theta',a,step=1.)
    number('Espessura do gusset (mm)','plate_t',b,step=1.)
    c.selectbox('Diâmetro dos parafusos (mm)',[0.,*HOLES],key='wwg_db',format_func=lambda x:fmt(x,3) if x else 'Selecione')
    a,b,c=st.columns(3)
    a.number_input('Posições ao longo da diagonal',min_value=0,max_value=100,step=1,key='wwg_rows',help='Número de estações longitudinais do grupo.')
    b.number_input('Linhas na altura da alma',min_value=0,max_value=100,step=1,key='wwg_columns',help='Permite adicionar parafusos entre as bordas superior e inferior da diagonal.')
    number('Passo longitudinal (mm)','pitch',c)
    a,b,c=st.columns(3)
    if state['wwg_columns']>1:number('Espaçamento transversal (mm)','gauge',a)
    else:a.caption('Uma linha na altura: furação centrada na alma.')
    number('Ponta da diagonal → 1º parafuso (mm)','brace_end',b)
    number('Último parafuso → ponta do gusset (mm)','gusset_end',c)
    a,b=st.columns(2)
    number('Margem superior do gusset na ponta (mm)','top_margin',a,step=1.)
    number('Perna dos dois filetes (mm)','weld_leg',b,step=1.)
    st.caption('Fixos do detalhe: 10 mm na horizontal junto à coluna; 10 mm até o retorno das mesas; borda inferior paralela a 20 mm; borda superior a 35° da diagonal. O comprimento do recorte é calculado pelo arranjo.')
    if state['wwg_compression_N']>0:
        with st.expander('Estabilidade em compressão — dados necessários',expanded=True):
            st.caption('Le deve representar os vínculos reais; as folgas de 10 mm não definem esse comprimento. Informe o maior comprimento efetivo entre as direções de flexão. Zero deixa a verificação correspondente pendente, mantendo os demais resultados.')
            a,b=st.columns(2)
            number('Le do trecho recortado da diagonal (mm)','Le_brace',a,step=10.)
            number('Le da faixa do gusset (mm)','Le_gusset',b,step=10.)
            st.text_input('Referência dos vínculos e do método de estabilidade',key='wwg_stability_source',placeholder='Desenho, cálculo ou critério que fundamenta os comprimentos')
            st.checkbox('Deslocamento lateral relativo entre as mesas da coluna impedido nesta região',key='wwg_column_restrained',help='Condição local de 5.7.5.1; deve constar da referência acima. A verificação global no Robot não confirma automaticamente esse vínculo.')
    with st.expander('Materiais e ajustes de detalhamento',expanded=False):
        a,b,c=st.columns(3)
        steels=[k for k,s in STEELS.items() if s.rolled_allowed]
        a.selectbox('Aço da diagonal',steels,key='wwg_brace_steel')
        b.selectbox('Aço da coluna',steels,key='wwg_column_steel')
        c.selectbox('Aço do gusset',[k for k,s in STEELS.items() if s.plate_allowed],key='wwg_plate_steel')
        a,b=st.columns(2)
        a.selectbox('Classe dos parafusos',['ASTM F3125 A325','ASTM F3125 A490'],key='wwg_bolt')
        b.selectbox('Eletrodo',[485.,415.],key='wwg_fw',format_func=lambda x:'E70 · fw 485 MPa' if x==485 else 'E60 · fw 415 MPa')
        st.checkbox('Rosca no plano de corte',key='wwg_threads',help='Padrão ativado. Desative somente quando o comprimento liso do parafuso garantir o plano de corte fora da rosca.')
        st.checkbox('Furos executados com broca',key='wwg_drilled',help='Desativado: desconto líquido inclui 2 mm adicionais, conforme 5.2.4.')
        st.checkbox('Parafusos de alta resistência com protensão inicial',key='wwg_pretensioned',help='A ligação continua por contato, sem crédito por atrito. Observar 6.1.11 quando houver reversão de esforços.')
        number('Distância da ligação à extremidade mais próxima da coluna (mm)','column_end',step=50.)
        st.caption('Zero adota os ramos conservadores de ligação na extremidade da coluna. Materiais e propriedades devem corresponder ao fornecimento real.')
        if state['wwg_compression_N']==0:
            st.text_input('Referência da contenção local da coluna, se aplicável',key='wwg_stability_source')
            st.checkbox('Deslocamento lateral relativo entre as mesas impedido',key='wwg_column_restrained')
        st.caption(END_AXIS_CRITERION)
    c=Case(**{f.name:state['wwg_'+f.name] for f in fields(Case)})
    state['wwg_draft']=asdict(c)
    errors=input_errors(c)
    if not errors:
        try:
            f=figure(c);st.pyplot(f,width='stretch');plt.close(f)
        except ValueError as exc:st.warning(str(exc))
    if st.button('Calcular verificações',type='primary',key='wwg_calculate'):
        state['wwg_calculated']=signature(c)
    if state.get('wwg_calculated')!=signature(c):
        st.info('Preencha os dados e clique em Calcular verificações.' if 'wwg_calculated' not in state else 'Os dados foram alterados. Recalcule para atualizar resultados e documentos.')
        return
    result=evaluate(c)
    if result['errors']:
        for err in result['errors']:st.error(err)
        return
    if result['status']=='NO_LOAD':st.info(result['warnings'][0]);return
    st.subheader('Resultados')
    if result['status']=='FAIL':st.error(status_text(result))
    elif result['pending'] or result['warnings']:st.warning(status_text(result))
    else:st.success(status_text(result))
    cols=st.columns(5)
    for col,group in zip(cols,['Parafusos','Diagonal recortada','Gusset','Soldas','Coluna']):
        rs=[q for q in result['checks'] if q['group']==group]
        maxratio=max((q['utilization'] for q in rs if q['utilization'] is not None),default=None)
        status='Não atende' if any(q['status']=='NÃO ATENDE' for q in rs) else 'Pendente' if any(q['status']=='NÃO VERIFICADO' for q in rs) else 'Atende'
        col.metric(group,fmt(maxratio,3));col.caption(status)
    if result['warnings']:
        with st.expander('Avisos de detalhamento',expanded=True):
            for warning in result['warnings']:st.warning(warning)
    if result['pending']:
        for message in result['pending']:st.info(message)
    headers=['Verificação','Caso governante','Solicitação','Resistência','Índice','Situação']
    st.dataframe(pd.DataFrame(result_rows(result,True),columns=headers),hide_index=True,width='stretch')
    st.subheader('Memória de cálculo em Word')
    st.caption('Resumida: exatamente duas tabelas editáveis, prontas para copiar. Completa: inclui desenho, critérios, fórmulas e os resultados de cada sentido.')
    a,b=st.columns(2)
    a.download_button('Baixar Word resumido',report_docx(c,summary=True),'MC_W_Gusset_Resumida.docx','application/vnd.openxmlformats-officedocument.wordprocessingml.document',key='wwg_download_summary',on_click='ignore',width='stretch')
    b.download_button('Baixar Word completo',report_docx(c,summary=False),'MC_W_Gusset_Completa.docx','application/vnd.openxmlformats-officedocument.wordprocessingml.document',key='wwg_download_full',on_click='ignore',width='stretch')
    with st.expander('Entradas e propriedades usadas'):
        st.dataframe(pd.DataFrame(input_rows(c,result),columns=['Item','Valor']),hide_index=True,width='stretch')
