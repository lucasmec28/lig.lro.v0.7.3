"""Entradas de projeto e saídas da configuração tabulada Tipo 2."""
from hashlib import sha256
from math import ceil, floor
import json
import streamlit as st

from .base_analitica import fmt, w_profiles, MATERIALS
from .base_plate import ANCHORS,DETAIL,STOCK
from .rotulada_analitica import DEFAULTS, PATHS, conclusion, calculate, governing, index_text, picture
from .rotulada_componentes import SPEC, CURRENT, LEGACY, FOUNDATION, dimensions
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
        if file.size>200000:
            raise ValueError('Arquivo acima de 200 kB. Selecione o JSON de um único projeto.')
        obj=json.loads(file.getvalue())
        if not isinstance(obj,dict) or obj.get('family')!=FAMILY or type(obj.get('version')) is not int or obj['version'] not in (1,2):
            raise ValueError('Selecione um JSON da base W rotulada analítica. Projetos da interface anterior abrem em Opções avançadas.')
        data=obj.get('inputs')
        if obj['version']==1 and isinstance(data,dict):
            if 'detail' in data:raise ValueError('Projeto de versão 1 com campos da revisão nova.')
            data={**data,'detail':LEGACY}
        calculate(data)
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError) as exc:
        st.session_state['p2a_error']=str(exc)
        return
    st.session_state.pop('p2a_error',None)
    st.session_state[STATE]=data
    st.session_state['p2a_import_count']=st.session_state.get('p2a_import_count',0)+1


def render():
    st.title("Placa de base W rotulada · cálculo analítico")
    st.caption("Tipo 2 · R03 · quatro chumbadores internos · N e V na face superior da placa · ELU estático.")
    data={**DEFAULTS,**st.session_state.get(STATE,{})}
    revision=st.session_state.get('p2a_import_count',0)
    prefix=f'p2a_import{revision}_' if revision else 'p2a_'
    def num(col,key,label,**args):
        data[key]=col.number_input(label,value=float(data[key]),key=prefix+key,**args)
    def select(col,key,label,options):
        opts=list(options)
        data[key]=col.selectbox(label,opts,index=opts.index(data[key]),key=prefix+key)
    with st.expander('Abrir projeto JSON'):
        st.file_uploader('Projeto da base W rotulada analítica',type='json',key='p2a_file',on_change=restore)
        if st.session_state.get('p2a_error'):st.error(st.session_state['p2a_error'])
    design,output,mc=st.tabs(['Projeto','Desenho e verificações','Memórias de cálculo'])
    with design:
        data['project']=st.text_input('Identificação',data['project'],key=prefix+'project')
        cols=st.columns(2)
        num(cols[0],'axial','Axial N (kN) · positivo comprime')
        num(cols[1],'shear','Cortante V no plano da alma (kN)')
        st.caption('Ações já combinadas e majoradas. Momento aplicado igual a zero.')
        cols=st.columns(2)
        select(cols[0],'profile','Perfil W',w_profiles())
        select(cols[1],'bolt','Bitola comercial das hastes ASTM A36',ANCHORS)
        select(cols[0],'plate','Espessura comercial da placa (pol.)',STOCK)
        select(cols[1],'steel','Aço da placa',MATERIALS)
        select(st,'detail','Detalhe de fabricação',[CURRENT,LEGACY])
        if data['detail']==CURRENT:st.caption(SPEC)
        select(st,'path','Transferência do corte',PATHS)
        ref=DETAIL[data['bolt']]
        if data['path']==PATHS[0]:
            num(st,'weld','Perna dos quatro filetes de cada arruela (mm)',min_value=.1)
            leg_hint=st.empty()
            st.caption('Arruelas superiores A572 Gr.50, centradas e soldadas nas quatro bordas com E7018 em passe único. O detalhe deve mobilizar as quatro hastes.')
        else:
            st.caption('A resistência ao corte provém exclusivamente do atrito sob compressão. Em levantamento, o atrito disponível é zero.')
        pitch,side,thick=dimensions(data)
        st.caption(f"Detalhamento adotado · a₁ = {fmt(ref['a1'],0)} mm · passo quadrado a₂ = {fmt(pitch,0)} mm · furo Ø {fmt(ref['df'],0)} mm · arruela {fmt(side,0)} × {fmt(side,0)} × {fmt(thick,3)} mm · graute {fmt(ref['en'],0)} mm.")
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
    layout=r.geometry['montagem_tipo2']
    with design:
        st.caption(f"Dimensões mínimas de referência do bloco em mm · comprimento {ceil(layout['min_l'])}, "
                   f"largura {ceil(layout['min_b'])}, altura {ceil(layout['min_h'])}. A altura considera o comprimento informado.")
        lo,hi=ceil(layout['min_hef']),floor(layout['max_hef'])
        geometric_hi=hi
        if (c.N<0 or (c.native_anchor_shear and c.V)) and data['detail']==CURRENT:
            hi=min(635,hi)
        if lo <= hi:
            st.caption(f"Considerando tolerâncias da porca, h₁ e cobrimento do fundo, adote hef de {lo} a {hi} mm. "
                       "O cálculo da ancoragem ACI deste módulo abrange hef de até 635 mm.")
        elif lo<=geometric_hi:
            st.warning("O h₁ de referência exige hef acima de 635 mm. A ancoragem requer outra verificação.")
        else:
            st.warning("A altura de bloco informada não comporta simultaneamente h₁ de referência e o cobrimento de fundo adotado.")
        if c.native_anchor_shear:
            washer=r.geometry.get('upper_washer',{})
            if 'weld_leg_min_mm' in washer:
                wmin=max(washer['weld_leg_min_mm'],c.anchor_washer_side/100)
                wmax=min(washer['weld_leg_max_mm'],layout['clearance'],c.anchor_washer_side/4)
                leg_hint.caption(
                    f"Faixa geométrica de {fmt(wmin,2)} a {fmt(floor(wmax*100+1e-8)/100,2)} mm. Confira resistência e acesso de execução."
                    if wmax>=wmin else "Sem faixa de filete compatível. Reveja perfil, chapa ou bitola.")
        st.caption(r.geometry['detalhe_tipo2'])
        if data['detail']==CURRENT:
            with st.expander('Roscas e armadura mínima de referência'):
                st.write(r.geometry['roscas_tipo2'])
                st.write(r.geometry['civil_tipo2'])
        if r.geometry['pendencias_tipo2'] or not conclusion(r).startswith('Atende'):
            st.warning(conclusion(r)+". Consulte Desenho e verificações.")
    export_id=f"p2a_export_{revision}_"+sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()[:16]
    with output:
        st.subheader(conclusion(r))
        st.image(fig,width='stretch')
        row=governing(r)
        if row:
            st.metric('Maior utilização resistente',index_text(row.ratio),help=row.name)
            st.caption(row.name)
        else:st.info('Combinação sem verificação resistente solicitada.')
        for issue in r.issues:
            if issue.severity in ('model','noncompliance','interference'):st.warning(issue.text)
        st.table([dict(zip(['Verificação','Sd','Rd','Unidade','Índice'],row)) for row in results(r)])
        st.caption(r.geometry['detalhe_tipo2'])
        st.caption(r.geometry['ancoragem_aci'])
        if r.geometry.get('corte_local') and 'p2_breakout' in {x.id for x in r.checks}:
            st.caption("O corte verifica as alternativas de quatro hastes, linha dianteira e linha oposta. "
                       "O momento local integra a conferência da haste e a transferência soldada, sem somá-lo ao momento externo.")
        if 'painel_tipo2' in r.geometry:
            st.caption(r.geometry['resumo_painel'])
            with st.expander('Painel local · malhas e distribuição do corte'):
                st.caption('Tensão equivalente máxima em MPa. A envoltória inclui a flexão por N, o corte, o binário local e os furos.')
                st.table([{'Elementos em meia placa':v['nel'],'Quatro hastes':fmt(v['peaks'][0],2),
                           'Linha dianteira':fmt(v['peaks'][1],2),'Linha oposta':fmt(v['peaks'][2],2),
                           'Resíduo de equilíbrio':f"{v['error']:.1e}"} for v in r.geometry['painel_tipo2']['levels']])
        for reason in dict.fromkeys(r.geometry['pendencias_tipo2']):st.warning(reason)
        st.caption(r.geometry['civil_tipo2'])
        st.caption(FOUNDATION)
        st.download_button("Baixar desenho cotado",fig,"Base_W_rotulada.png","image/png",key=export_id+"_png",on_click="ignore")
    with design:
        st.download_button("Salvar projeto JSON",json.dumps(dict(family=FAMILY,version=2,inputs=data),ensure_ascii=False,indent=2),
                           "Base_W_rotulada_analitica.json","application/json",key=export_id+"_json",on_click="ignore")
    with mc:
        st.caption('O resumo reúne duas tabelas e o desenho. A memória completa desenvolve o equilíbrio e as verificações da combinação atual.')
        for i,(doc,pdf) in enumerate(reports(data)):
            slug=('simplificada','completa')[i]
            st.subheader("Memória "+slug)
            for col,b,ext,mime in zip(st.columns(2),(doc,pdf),('docx','pdf'),('application/vnd.openxmlformats-officedocument.wordprocessingml.document','application/pdf')):
                col.download_button("Baixar "+slug+" · "+ext.upper(),b,'Base_W_rotulada_'+slug+'.'+ext,mime,key=export_id+'_'+slug+'_'+ext,on_click='ignore')
