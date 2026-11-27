"""Compact form, current-geometry drawing, two native editable Word outputs."""
import hashlib
import json
from dataclasses import asdict,fields
from .w_brace_gusset import Case,FAMILY,REVISION,HOLES,demo,evaluate,geometry,input_errors,END_AXIS_CRITERION,stability_data,stability_geometry,project_json,read_project,GUSSET_LE_NOTE,AUTO_GUSSET_REFERENCE
from .w_brace_gusset_report import fmt,report_docx,input_rows,result_rows,status_text
from .models import profiles,STEELS

def signature(c):return hashlib.sha256(json.dumps(asdict(c),sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def seed_project(c,state):
    values=asdict(c)
    for key,value in values.items():state['wwg_'+key]=value
    # Keep exact saved N values while the displayed kN fields are unchanged.
    raw={}
    for field in ('tension_N','compression_N'):
        value=values[field];display=value/1000
        state['wwg_display_'+field]=display
        raw[field]=(display,value)
    state['_wwg_raw_loads']=raw
    state['wwg_draft']=values
    state.pop('wwg_calculated',None)
    state.pop('wwg_import_error',None)

def import_project(state,uploaded=None):
    try:
        if uploaded is None:uploaded=state.get('wwg_upload')
        if uploaded is None:raise ValueError('Selecione um arquivo JSON.')
        c=read_project(uploaded.getvalue())
        seed_project(c,state)
        state['wwg_import_success']='Entradas importadas. Confira os dados e clique em Calcular verificações.'
    except (ValueError,TypeError,KeyError,OverflowError) as exc:
        state.pop('wwg_import_success',None)
        state['wwg_import_error']='Não foi possível abrir: '+str(exc)+' As entradas atuais foram preservadas.'

def render():
    import streamlit as st
    import pandas as pd
    from .w_brace_gusset_drawing import figure,image_bytes
    import matplotlib.pyplot as plt
    state=st.session_state
    initial=state.get('wwg_draft',asdict(Case()))
    for f in fields(Case):
        key='wwg_'+f.name
        # Promote surviving widget values to durable state before re-registering
        # conditional controls or returning from the catalogue. A key may still
        # exist in widget state even when its previous widget was not rendered.
        state[key]=state.get(key,initial.get(f.name,getattr(Case(),f.name)))
    # Display force fields in kN; the engine and saved draft remain N.
    for field in ('tension_N','compression_N'):
        key='wwg_display_'+field
        state[key]=state.get(key,initial.get(field,0.)/1000)
    def example():
        seed_project(demo(),state)
        state.pop('wwg_import_success',None)
    with st.sidebar:
        st.subheader('Projeto W–gusset–W')
        save_slot=st.empty()
        with st.expander('Abrir projeto salvo'):
            uploaded=st.file_uploader('Projeto W–gusset–W (JSON)',type=['json'],key='wwg_upload')
            st.button('Abrir projeto JSON',on_click=import_project,args=(state,),key='wwg_open_project',disabled=uploaded is None,width='stretch')
            if 'wwg_import_error' in state:st.error(state['wwg_import_error'])
        st.caption('O JSON salva todas as entradas, inclusive os ajustes de estabilidade. Pode ser salvo antes de calcular.')
    if 'wwg_import_success' in state:st.success(state.pop('wwg_import_success'))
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
    for field in ('tension_N','compression_N'):
        display=state['wwg_display_'+field]
        raw=state.get('_wwg_raw_loads',{}).get(field)
        state['wwg_'+field]=raw[1] if raw is not None and display==raw[0] else display*1000
    st.subheader('Geometria e parafusos')
    def number(label,field,column=None,minimum=0.,step=5.,help=None):
        target=column or st
        return target.number_input(label,min_value=minimum,step=step,key='wwg_'+field,help=help)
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
        with st.expander('Estabilidade em compressão — comprimentos e vínculos',expanded=True):
            st.markdown('**Le é o comprimento efetivo de flambagem: Le = K × L.** L identifica o trecho livre no seu modelo; K representa os vínculos à rotação e ao deslocamento. K não é um coeficiente de majoração das cargas.')
            st.write('Aqui são verificados o trecho recortado da diagonal e a faixa comprimida do gusset. O comprimento total da diagonal pertence à verificação global no Robot. Informe o maior comprimento efetivo entre as direções de flexão consideradas no método adotado.')
            st.info(GUSSET_LE_NOTE)
            draft=Case(**{f.name:state['wwg_'+f.name] for f in fields(Case)})
            geom=None
            if not input_errors(draft):
                geom=geometry(draft)
                from .w_brace_gusset_drawing import stability_figure
                f=stability_figure(draft);st.pyplot(f,width='stretch');plt.close(f)
                dims=stability_geometry(geom)
                st.caption('Cotas geométricas atuais: D total = '+fmt(dims['D_total'])+' mm; D livre = '+fmt(dims['D_after_last'])+' mm; G eixo = '+fmt(dims['G_axis'])+' mm. O desenho identifica as medidas; não atribui contenções fora do plano.')
            with st.expander('Ajuste avançado — estabilidade do gusset',expanded=False):
                labels={'auto':'Automático — gusset ligado somente à coluna (K = 1,20)',
                        'direct':'Informar Le do gusset diretamente','k_l':'Informar L e K do gusset'}
                mode=st.selectbox('Método de estabilidade do gusset',list(labels),key='wwg_gusset_stability_mode',format_func=labels.get)
                if mode=='direct':
                    number('Le da faixa do gusset (mm)','Le_gusset',step=10.,help=GUSSET_LE_NOTE)
                elif mode=='k_l':
                    options={'manual':'L informado pelo projetista','axis_to_first':'G eixo: coluna → primeira posição de parafusos'}
                    source=st.selectbox('Referência de L — Faixa do gusset',list(options),key='wwg_L_gusset_source',format_func=options.get)
                    a,b=st.columns(2)
                    if source=='manual':number('Comprimento livre L — Faixa do gusset (mm)','L_gusset',a,step=10.)
                    elif geom:a.caption('L medido: '+fmt(stability_geometry(geom)['G_axis'])+' mm')
                    number('Fator K — Faixa do gusset','K_gusset',b,step=.05)
                st.caption('O modo manual exige a referência do método e dos vínculos no campo abaixo. Os valores manuais permanecem guardados ao alternar o modo.')
            if geom:
                current=Case(**{f.name:state['wwg_'+f.name] for f in fields(Case)})
                item=stability_data(current,geom)['gusset']
                a,b,c=st.columns(3)
                a.metric('L do gusset',fmt(item['L'])+' mm' if item['L'] is not None else 'Le direto')
                b.metric('K do gusset',fmt(item['K'],2) if item['K'] is not None else 'Le direto')
                c.metric('Le do gusset',fmt(item['Le'])+' mm' if item['Le']>0 else 'Informe o comprimento')
                if item['mode']=='auto':st.caption(AUTO_GUSSET_REFERENCE)
            st.markdown('**Trecho recortado da diagonal**')
            st.radio('Como informar Le do trecho recortado?', ['direct','k_l'],key='wwg_stability_mode',horizontal=True,
                     format_func=lambda x:'Informar Le diretamente' if x=='direct' else 'Calcular Le = K × L')
            if state['wwg_stability_mode']=='direct':
                number('Le do trecho recortado da diagonal (mm)','Le_brace',step=10.)
            else:
                options={'manual':'L informado pelo projetista','after_last':'D livre: último parafuso → mesas completas','cope':'D total: ponta da diagonal → mesas completas'}
                source=st.selectbox('Referência de L — Diagonal recortada',list(options),key='wwg_L_brace_source',format_func=options.get,
                    help='Selecione uma cota somente se corresponder ao comprimento livre do método de estabilidade adotado.')
                a,b=st.columns(2)
                if source=='manual':number('Comprimento livre L — Diagonal recortada (mm)','L_brace',a,step=10.)
                elif geom:
                    current=Case(**{f.name:state['wwg_'+f.name] for f in fields(Case)})
                    a.caption('L medido automaticamente: '+fmt(stability_data(current,geom)['brace']['L'])+' mm. Atualiza com a geometria.')
                number('Fator K — Diagonal recortada','K_brace',b,step=.05)
                if geom:
                    current=Case(**{f.name:state['wwg_'+f.name] for f in fields(Case)})
                    item=stability_data(current,geom)['brace']
                    st.metric('Le da diagonal',fmt(item['Le'])+' mm' if item['Le']>0 else 'Informe L e K')
            st.caption('O trecho recortado da diagonal é outro componente. Seu Le continua definido pelo método e pelos vínculos informados; não recebe automaticamente o K do gusset.')
            with st.expander('Como preencher — exemplo de uso'):
                st.write('1. Identifique o trecho e as contenções fora do plano no detalhe de montagem. 2. Obtenha L e K no método adotado para esse trecho, ou use Le já calculado. 3. Registre a referência e os vínculos abaixo.')
                st.caption('Exemplo apenas aritmético: se o seu método definiu L = 200 mm e K = 1,20, Le = 240 mm. Esses valores não são adotados para esta ligação. A existência de um parafuso ou de uma solda, sozinha, não determina K.')
                st.caption('D livre é uma medida após o último parafuso. D total abrange todo o recorte. G eixo é a medida no eixo entre a mesa da coluna e a primeira posição de parafusos; não se aplica automaticamente uma regra de comprimento médio de gussets ligados a viga e coluna.')
            st.text_input('Referência e vínculos adotados para Le/K',key='wwg_stability_source',placeholder='Identifique o cálculo ou referência e as contenções de cada trecho')
            st.caption('A referência automática do gusset já está registrada. Este campo documenta a diagonal, a contenção local da coluna e eventual modo manual do gusset. Valor zero mantém somente a verificação correspondente pendente; cálculo e memória continuam disponíveis.')
            st.checkbox('Deslocamento lateral relativo entre as mesas da coluna impedido nesta região',key='wwg_column_restrained',help='Condição local de 5.7.5.1; registre a contenção na referência. O cálculo global no Robot não confirma automaticamente esse vínculo.')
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
    save_slot.download_button('Salvar projeto JSON',project_json(c),'Projeto_LRO_W_Gusset.json','application/json',key='wwg_save_project',on_click='ignore',width='stretch')
    errors=input_errors(c)
    if not errors:
        try:
            f=figure(c);st.pyplot(f,width='stretch');plt.close(f)
            st.download_button('Baixar desenho cotado SVG',image_bytes(c,'svg'),'Ligacao_W_Gusset_Cotada.svg','image/svg+xml',key='wwg_drawing_svg',on_click='ignore')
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
