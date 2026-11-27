"""Unified input workflow; review route, not a production qualification."""
from dataclasses import fields, replace
import hashlib
import json
import pandas as pd
import streamlit as st
from .models import profiles, STEELS, KGF
from .w_splice_biaxial import WBiaxial, import_project, input_digest
from .w_splice_biaxial_checks import evaluate
from .w_splice_biaxial_drawing import image_bytes
from .w_splice_biaxial_report import report_docx, STATUS, verification_rows

P={k:p for k,p in profiles().items() if p.family=='W'}
PREFIX='wsbi_'


def seed(c):
    c.to_dict() # atomic validation before state mutation
    for key in list(st.session_state):
        if key.startswith(PREFIX):del st.session_state[key]
    st.session_state[PREFIX+'project_object']=c


def render():
    st.title('Emenda W por talas')
    st.caption('Tração e compressão · momentos nos dois eixos · cortantes nas duas direções')
    st.info('Versão de revisão. Distribuição elástica e verificações de componentes disponíveis; a qualificação das rupturas biaxiais está em andamento.')
    if PREFIX+'project_object' not in st.session_state:
        seed(WBiaxial(P['W 310 x 97,0 (H)']))
    with st.expander('Abrir projeto JSON'):
        upload=st.file_uploader('Entradas da emenda',type=['json'],key='wsbi_upload')
        if upload is not None:
            digest=hashlib.sha256(upload.getvalue()).hexdigest()
            if st.session_state.get('_wsbi_imported')!=digest:
                try:
                    c,notices=import_project(json.loads(upload.getvalue()))
                    seed(c)
                    st.session_state['_wsbi_imported']=digest
                    st.session_state['_wsbi_import_notices']=notices
                    st.rerun()
                except (ValueError,TypeError,UnicodeDecodeError) as exc:
                    st.error('Projeto não importado: '+str(exc))
        for notice in st.session_state.get('_wsbi_import_notices',[]):st.warning(notice)
    c=st.session_state[PREFIX+'project_object'];values={}

    def num(field,label,factor=1.,integer=False,help=None):
        raw=getattr(c,field);display=raw/factor
        key=PREFIX+field
        if key not in st.session_state:st.session_state[key]=int(raw) if integer else float(display)
        val=st.number_input(label,key=key,step=1 if integer else 1.,format='%d' if integer else '%.3f',help=help)
        # Repeated reruns or exports cannot round the canonical imported load.
        values[field]=raw if val==display else int(val) if integer else val*factor

    def select(field,label,options,format_func=str):
        options=list(options);current=getattr(c,field)
        if current not in options:options.insert(0,current)
        key=PREFIX+field
        if key not in st.session_state:st.session_state[key]=current
        values[field]=st.selectbox(label,options,key=key,format_func=format_func)

    values['project']=st.text_input('Identificação do projeto',value=c.project,key=PREFIX+'project')
    left,right=st.columns([.43,.57],gap='large')
    with left:
        st.subheader('Perfis e esforços')
        names=list(P)
        if c.profile.name not in names:names.insert(0,c.profile.name)
        current=st.selectbox('Perfil W dos dois membros',names,index=names.index(c.profile.name),key=PREFIX+'profile')
        values['profile']=P[current] if current!=c.profile.name else c.profile
        if values['profile']!=c.profile:
            values['root_radius']=max(0.,(values['profile'].d-2*values['profile'].tf-values['profile'].clear)/2)
        num('N','Força axial N (kgf) · tração + / compressão −',KGF)
        a,b=st.columns(2)
        with a:num('M','M eixo forte (kgf·m)',KGF*1000)
        with b:num('M_weak','M eixo fraco (kgf·m)',KGF*1000)
        with a:num('V','V no plano da alma (kgf)',KGF)
        with b:num('V_flange','V paralelo às mesas (kgf)',KGF)
        with st.expander('Como informar os cinco esforços'):
            st.write('Use os cinco valores simultâneos da mesma combinação já majorada. Não combine máximos de casos diferentes. x acompanha a barra; y fica no plano da alma; z percorre a largura das mesas. Confira a orientação local no Robot: o app não presume a correspondência entre nomes de eixos dos dois programas.')
            st.write('Na face direita da emenda: N positivo traciona; V alma positivo aponta para +y; V mesas positivo aponta para +z. M forte positivo comprime a mesa superior (+y); M fraco positivo comprime a borda +z. Os sinais podem ser invertidos. Torção não faz parte deste modelo.')
        st.subheader('Chapas e parafusos')
        values['include_inner_flange_plates']=st.checkbox('Usar talas internas nas mesas',value=c.include_inner_flange_plates,key=PREFIX+'include_inner_flange_plates')
        a,b=st.columns(2)
        with a:num('flange_outer_width','Largura da tala externa (mm)')
        with b:num('flange_t','Espessura das talas de mesa (mm)')
        if values['include_inner_flange_plates']:
            with a:num('flange_inner_width','Largura de cada tira interna (mm)')
            with b:num('inner_clear_band','Faixa livre central (mm)')
        else:
            if c.flange_bolt_gauge is None:
                c=replace(c,flange_bolt_gauge=c.inner_clear_band+c.flange_inner_width)
            num('flange_bolt_gauge','Gabarito dos parafusos de mesa (mm)')
        with a:num('web_height','Altura da tala da alma (mm)')
        with b:num('web_t','Espessura da tala da alma (mm)')
        with a:select('db','Diâmetro do parafuso (mm)',(16.,20.,24.,30.))
        with b:num('gap','Folga entre pontas dos perfis (mm)')
        if values['db']!=c.db:
            values['hole_diameter']={16.:18.,20.:22.,24.:27.,30.:33.}[values['db']]
            st.session_state[PREFIX+'hole_diameter']=values['hole_diameter']
        with st.expander('Arranjo dos parafusos',expanded=True):
            st.caption('Quantidade por ponta. Os comprimentos das talas são calculados automaticamente.')
            a,b=st.columns(2)
            with a:num('flange_rows','Mesa · posições ao longo da barra',integer=True)
            with b:num('flange_pitch','Mesa · passo longitudinal (mm)')
            with a:num('flange_member_end','Mesa · borda da ponta do perfil (mm)')
            with b:num('flange_cover_end','Mesa · borda da ponta da tala (mm)')
            with a:num('web_rows','Alma · posições ao longo da barra',integer=True)
            with b:num('web_levels','Alma · níveis na altura',integer=True)
            with a:num('web_pitch','Alma · passo longitudinal (mm)')
            with b:num('web_gauge','Alma · passo vertical (mm)')
            with a:num('web_member_end','Alma · borda da ponta do perfil (mm)')
            with b:num('web_cover_end','Alma · borda da ponta da tala (mm)')
        with st.expander('Materiais e detalhamento'):
            select('member_steel','Aço dos perfis',(k for k,v in STEELS.items() if v.rolled_allowed))
            select('flange_steel','Aço das talas de mesa',(k for k,v in STEELS.items() if v.plate_allowed))
            select('web_steel','Aço das talas da alma',(k for k,v in STEELS.items() if v.plate_allowed))
            select('bolt','Classe dos parafusos',('ASTM F3125 A325','ASTM F3125 A490'))
            num('hole_diameter','Diâmetro físico dos furos (mm)')
            values['threads_excluded_verified']=st.checkbox('Rosca fora de todos os planos de corte — detalhe verificado',value=c.threads_excluded_verified,key=PREFIX+'threads_excluded_verified')
            values['drilled']=st.checkbox('Furos broqueados, documentados no projeto',value=c.drilled,key=PREFIX+'drilled')
        with st.expander('Critério de esforços mínimos'):
            labels={'pending':'Selecionar o critério','actual_actions_engineer_choice':'Usar as ações de projeto, por decisão do responsável','provided_envelope':'Acrescentar combinação mínima informada'}
            select('minimum_action_policy','Recomendação da NBR 8800, 6.1.5.3',labels,format_func=labels.get)
            st.caption('A recomendação de resistência do membro é distinta do piso de 45 kN. O piso é aplicado em caso adicional, preservando a direção da resultante N/V alma/V mesas e os momentos independentes.')
            values['minimum_reference']=st.text_input('Referência ou registro da decisão',value=c.minimum_reference,key=PREFIX+'minimum_reference')
            if values['minimum_action_policy']=='provided_envelope':
                for field,label,factor in [('minimum_N','N mínimo (kgf)',KGF),('minimum_M','M forte mínimo (kgf·m)',KGF*1000),
                                           ('minimum_M_weak','M fraco mínimo (kgf·m)',KGF*1000),('minimum_V','V alma mínimo (kgf)',KGF),
                                           ('minimum_V_flange','V mesas mínimo (kgf)',KGF)]:num(field,label,factor)
    current=replace(c,**values)
    st.session_state[PREFIX+'project_object']=current
    r=evaluate(current);st.session_state[PREFIX+'result']=r
    with right:
        st.subheader('Geometria e resultados')
        if r['status']=='INVALID_INPUT':
            for i in r['issues']:st.error(i['text'])
            return
        try:st.image(image_bytes(current),width='stretch')
        except ValueError as exc:st.warning('Desenho indisponível: '+str(exc))
        st.warning(STATUS.get(r['status'],r['status']))
        top=st.columns(3)
        top[0].metric('Maior índice calculado','—' if r['summary']['max_utilization'] is None else f'{r["summary"]["max_utilization"]:.2f}')
        top[1].metric('L talas de mesa',f'{r.get("geometry",{}).get("flange_length_mm",0):g} mm')
        top[2].metric('L talas da alma',f'{r.get("geometry",{}).get("web_length_mm",0):g} mm')
        st.dataframe(pd.DataFrame(verification_rows(r),columns=['Verificação','Solicitação','Resistência','Un.','Índice','Resultado','Referência']),hide_index=True,width='stretch')
        with st.expander('Avisos de geometria e montagem'):
            for item in r['issues']:
                (st.error if item['severity'] in ('detail_fail','invalid_geometry') else st.warning)(item['text'])
        st.subheader('Salvar projeto e memória')
        st.download_button('Salvar entradas JSON',json.dumps(current.to_dict(),ensure_ascii=False,indent=2,allow_nan=False),file_name='emenda_w_entradas.json',mime='application/json')
        # Word generation is on demand; warnings never disable export.
        a,b=st.columns(2)
        if a.button('Preparar Word resumido',key=PREFIX+'summary'):
            st.session_state['_wsbi_doc_summary']=(input_digest(current),report_docx(current,summary=True))
        if b.button('Preparar Word completo',key=PREFIX+'full'):
            st.session_state['_wsbi_doc_full']=(input_digest(current),report_docx(current))
        for kind,label in [('summary','Baixar Word resumido'),('full','Baixar Word completo')]:
            saved=st.session_state.get('_wsbi_doc_'+kind)
            if saved and saved[0]==input_digest(current):
                st.download_button(label,saved[1],file_name='emenda_w_'+kind+'.docx',mime='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
            elif saved:st.caption('As entradas mudaram. Prepare novamente a memória para exportar o cálculo atual.')
