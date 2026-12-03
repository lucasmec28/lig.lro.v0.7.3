"""Entradas de projeto e saídas da configuração tabulada Tipo 2."""
import json
import streamlit as st

from .base_analitica import fmt, w_profiles, MATERIALS
from .base_plate import ANCHORS,DETAIL,STOCK
from .rotulada_analitica import DEFAULTS, PATHS, SCOPE, calculate, governing, index_text, picture
from .rotulada_analitica_mc import exports,results

FAMILY="lro_base_w_rotulada_analitica"
STATE="p2a_entradas"


@st.cache_data(max_entries=12, show_spinner=False)
def outputs(data):
    c,r,cone=calculate(data)
    return c,r,cone,picture(c,r)


@st.cache_data(max_entries=12, show_spinner=False)
def reports(data):
    c,r,cone,fig=outputs(data)
    return [exports(data,c,r,cone,fig,short) for short in (True,False)]


def restore():
    file=st.session_state.get('p2a_file')
    if file is None:return
    try:
        obj=json.loads(file.getvalue())
        if not isinstance(obj,dict) or obj.get('family')!=FAMILY or obj.get('version')!=1:
            raise ValueError('Selecione um JSON da base W rotulada analítica. Projetos da interface anterior abrem em Opções avançadas.')
        data=obj.get('inputs')
        calculate(data)
    except (ValueError,TypeError,KeyError) as exc:
        st.session_state['p2a_error']=str(exc)
        return
    st.session_state.pop('p2a_error',None)
    st.session_state[STATE]=data
    for key,val in data.items():
        st.session_state['p2a_'+key]=val


def render():
    st.title("Placa de base W rotulada · cálculo analítico")
    st.caption("Tipo 2 · quatro chumbadores internos · N e V na face superior da placa · ELU estático.")
    data={**DEFAULTS,**st.session_state.get(STATE,{})}
    def num(col,key,label,**args):
        data[key]=col.number_input(label,value=float(data[key]),key='p2a_'+key,**args)
    def select(col,key,label,options):
        opts=list(options)
        data[key]=col.selectbox(label,opts,index=opts.index(data[key]),key='p2a_'+key)
    with st.expander('Abrir projeto JSON'):
        st.file_uploader('Projeto da base W rotulada analítica',type='json',key='p2a_file',on_change=restore)
        if st.session_state.get('p2a_error'):st.error(st.session_state['p2a_error'])
    design,output,mc=st.tabs(['Projeto','Desenho e verificações','Memórias de cálculo'])
    with design:
        data['project']=st.text_input('Identificação',data['project'],key='p2a_project')
        cols=st.columns(2)
        num(cols[0],'axial','Axial N (kN) · positivo comprime')
        num(cols[1],'shear','Cortante V no plano da alma (kN)')
        st.caption('Ações já combinadas e majoradas. Momento aplicado igual a zero.')
        cols=st.columns(2)
        select(cols[0],'profile','Perfil W',w_profiles())
        select(cols[1],'bolt','Bitola comercial das hastes ASTM A36',ANCHORS)
        select(cols[0],'plate','Espessura comercial da placa (pol.)',STOCK)
        select(cols[1],'steel','Aço da placa',MATERIALS)
        select(st,'path','Transferência do corte',PATHS)
        ref=DETAIL[data['bolt']]
        if data['path']==PATHS[0]:
            num(st,'weld','Perna dos quatro filetes de cada arruela (mm)',min_value=.1)
            st.caption('Arruelas superiores A572 Gr.50, centradas e soldadas nas quatro bordas com E7018 em passe único. O detalhe deve mobilizar as quatro hastes.')
        else:
            st.caption('A resistência ao corte provém exclusivamente do atrito sob compressão. Em levantamento, o atrito disponível é zero.')
        st.caption(f"Tabela 18 corrigida · a₁ = {fmt(ref['a1'],0)} mm · passo quadrado a₂ = {fmt(ref['a2'],0)} mm · furo Ø {fmt(ref['df'],0)} mm · arruela {fmt(ref['washer_side'],0)} × {fmt(ref['washer_side'],0)} × {fmt(ref['washer_t'],1)} mm · graute {fmt(ref['en'],0)} mm.")
        with st.expander("Bloco e ancoragem",expanded=True):
            cols=st.columns(3)
            for i,(key,label) in enumerate([('fc','fck do concreto (MPa)'),('grout_fc','Resistência do graute (MPa)'),
                                            ('hef','Embutimento efetivo hef (mm)'),('block_l','Comprimento do bloco na alma (mm)'),
                                            ('block_b','Largura do bloco (mm)'),('block_h','Altura do bloco (mm)')]):
                num(cols[i%3],key,label,min_value=1.)
            st.caption('Bloco centrado e concreto normal fissurado. Haste reta concretada com porca pesada ASTM A563 A, face plana integral contra o concreto. Meça hef do topo do concreto à face superior da porca. A resistência calculada do concreto independe de armadura suplementar.')
    st.session_state[STATE]=data
    try:c,r,cone,fig=outputs(data)
    except ValueError as exc:
        for tab in (design,output,mc):tab.error(str(exc))
        return
    with output:
        st.image(fig,width='stretch')
        row=governing(r)
        if row:
            st.metric('Maior utilização resistente parcial',index_text(row.ratio),help=row.name)
            st.caption(row.name)
        else:st.info('Combinação sem verificação resistente solicitada.')
        for issue in r.issues:
            if issue.severity in ('model','noncompliance','interference'):st.warning(issue.text)
        st.table([dict(zip(['Verificação','Sd','Rd','Unidade','Índice'],row)) for row in results(r)])
        st.caption(SCOPE)
        st.download_button("Baixar desenho cotado",fig,"Base_W_rotulada.png","image/png",on_click="ignore")
    with design:
        st.download_button("Salvar projeto JSON",json.dumps(dict(family=FAMILY,version=1,inputs=data),ensure_ascii=False,indent=2),
                           "Base_W_rotulada_analitica.json","application/json",on_click="ignore")
    with mc:
        st.caption('O resumo reúne duas tabelas e o desenho. A memória completa desenvolve o equilíbrio e as verificações da combinação atual.')
        for i,(doc,pdf) in enumerate(reports(data)):
            slug=('simplificada','completa')[i]
            st.subheader("Memória "+slug)
            for col,b,ext,mime in zip(st.columns(2),(doc,pdf),('docx','pdf'),('application/vnd.openxmlformats-officedocument.wordprocessingml.document','application/pdf')):
                col.download_button("Baixar "+slug+" · "+ext.upper(),b,'Base_W_rotulada_'+slug+'.'+ext,mime,on_click='ignore')
