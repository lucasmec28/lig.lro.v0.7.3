"""Three-action splice: paired geometry inputs and a sticky dimensioned view."""
from dataclasses import replace
import hashlib
import json
import pandas as pd
import streamlit as st
from .models import profiles,STEELS,KGF
from .w_splice_bolts import INCHES, BOLTS_BY_DIAMETER, bolt_size_label
from .w_splice_nmv import WConventional,import_project,evaluate,input_digest,COMPONENT_VERSION,DETAIL_CONDITIONS,presets,USER_ACTION_REFERENCE
from .w_splice_nmv_report import report_docx,verification_rows,STATUS
from .w_splice_nmv_drawing import image_bytes, maximum_index, ratio_text

P={name:p for name,p in profiles().items() if p.family=='W'}
PREFIX='wsnmv_'
STICKY_CSS='''<style>
@media (min-width: 1000px) and (min-height: 600px) {
 .st-key-wsnmv_layout [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-wsnmv_drawing) {align-items: flex-start;}
 .st-key-wsnmv_layout [data-testid="stColumn"]:has(.st-key-wsnmv_drawing) {position: sticky; top: 4rem; align-self: flex-start; height: fit-content;}
 .st-key-wsnmv_drawing {max-height: calc(100vh - 5rem); overflow-y: auto; padding-right: .3rem;}
}
</style>'''


def seed(c):
    c.to_dict()
    for key in list(st.session_state):
        if key.startswith(PREFIX):del st.session_state[key]
    st.session_state[PREFIX+'project_object']=c


def load_example(name):
    seed(presets()[name])
    st.session_state['_wsnmv_import_notices']=[]


def render():
    st.title('Emenda W por talas')
    st.caption('N de tração/compressão · M no eixo forte · V no plano da alma · '+COMPONENT_VERSION)
    if PREFIX+'project_object' not in st.session_state:
        saved=st.session_state.get('_w_conventional_project')
        if saved:
            try:
                imported,notes=import_project(saved);seed(imported)
                st.session_state['_wsnmv_import_notices']=notes
            except ValueError as exc:
                st.error('Projeto anterior preservado, mas não convertido: '+str(exc));return
        else:seed(WConventional(P['W 310 x 97,0 (H)']))
    with st.expander('Exemplos e projeto JSON'):
        name=st.selectbox('Exemplo de emenda convencional',list(presets()),key='_wsnmv_example')
        st.button('Carregar exemplo',key='_wsnmv_load_example',on_click=load_example,args=(name,))
        upload=st.file_uploader('Entradas da emenda',type=['json'],key='_wsnmv_upload')
        if upload is not None:
            digest=hashlib.sha256(upload.getvalue()).hexdigest()
            if st.session_state.get('_wsnmv_imported')!=digest:
                try:
                    c,notes=import_project(json.loads(upload.getvalue()))
                    seed(c);st.session_state['_wsnmv_imported']=digest;st.session_state['_wsnmv_import_notices']=notes
                    st.rerun()
                except (ValueError,TypeError,UnicodeDecodeError) as exc:st.error('Projeto não importado: '+str(exc))
        for notice in st.session_state.get('_wsnmv_import_notices',[]):st.warning(notice)
    st.html(STICKY_CSS)
    c=st.session_state[PREFIX+'project_object'];values={}

    def widget_key(field,initial):
        # Explicit session-state updates also reset existing browser widgets.
        # Changing only value/index defaults leaves keyed frontend values stale.
        key=PREFIX+field
        if key not in st.session_state:st.session_state[key]=initial
        return key

    def num(field,label,factor=1.,integer=False,help=None):
        raw=getattr(c,field);display=raw/factor
        key=widget_key(field,int(raw) if integer else float(display))
        val=st.number_input(label,key=key,step=1 if integer else 1.,format='%d' if integer else '%.4f' if field=='hole_diameter' else '%.3f',help=help)
        values[field]=raw if val==display else int(val) if integer else val*factor
        return values[field]

    def select(field,label,options,format_func=str):
        options=list(options);old=getattr(c,field)
        if old not in options:options.insert(0,old)
        key=widget_key(field,old)
        values[field]=st.selectbox(label,options,key=key,format_func=format_func)
        return values[field]

    with st.container(key=PREFIX+'layout'):
        left,right=st.columns([1,1],gap='large')
        with left:
            values['project']=st.text_input('Identificação do projeto',key=widget_key('project',c.project))
            st.subheader('1 · Perfil e esforços')
            names=list(P)
            if c.profile.name not in names:names.insert(0,c.profile.name)
            name=st.selectbox('Perfil W dos dois membros',names,key=widget_key('profile',c.profile.name))
            values['profile']=P[name] if name!=c.profile.name else c.profile
            if values['profile']!=c.profile:
                values['root_radius']=max(0.,(values['profile'].d-2*values['profile'].tf-values['profile'].clear)/2)
                st.session_state[PREFIX+'root_radius']=values['root_radius']
            st.caption('Informe N, M e V da mesma combinação, já majorados. N positivo = tração; negativo = compressão. M atua no eixo de maior inércia; V é perpendicular à barra, no plano da alma.')
            num('N','Força axial N (kgf)',KGF)
            a,b=st.columns(2)
            with a:num('M','Momento M · eixo forte (kgf·m)',KGF*1000)
            with b:num('V','Cortante V · alma (kgf)',KGF)
            with st.expander('Sinais e modelo da ligação'):
                st.write('Na face direita do croqui, N+ traciona, M+ comprime a mesa superior e V+ aponta para cima. Confira os eixos locais do Robot antes de transcrever os valores. Use zero no esforço inexistente; não reúna máximos de combinações diferentes.')
                st.write('N e M são transferidos pelas mesas. Cada tala de alma recebe V/2, com a excentricidade real do grupo de parafusos. A análise global permanece no Robot. Momento no eixo fraco, cortante paralelo às mesas e torção estão fora desta versão.')
            st.subheader('2 · Talas das mesas')
            values['include_inner_flange_plates']=st.toggle('Usar talas internas nas mesas',key=widget_key('include_inner_flange_plates',c.include_inner_flange_plates))
            a,b=st.columns(2)
            with a:num('flange_outer_width','Largura da tala externa (mm)')
            with b:num('flange_t','Espessura das talas de mesa (mm)')
            if values['include_inner_flange_plates']:
                # Balanced topology: one independent width, no contradictory duplicate entry.
                if values['flange_outer_width']!=c.flange_outer_width or not c.include_inner_flange_plates:
                    values['flange_inner_width']=values['flange_outer_width']/2
                st.caption(f'Cada tira interna: {values.get("flange_inner_width",c.flange_inner_width):g} mm de largura; mesma espessura e aço da externa. Detalhe balanceado: externa = 2 × interna.')
                if c.include_inner_flange_plates and c.flange_outer_width!=2*c.flange_inner_width:
                    st.warning('O projeto importado tem larguras não balanceadas. Ajuste a largura externa para atualizar as internas; valores importados ainda preservados.')
            else:
                if c.flange_bolt_gauge is None:c=replace(c,flange_bolt_gauge=c.inner_clear_band+c.flange_inner_width)
                num('flange_bolt_gauge','Distância entre colunas de parafusos (mm)')
            with a:num('flange_rows','Posições de parafusos por ponta',integer=True,help='Duas colunas na largura. Total nas duas mesas e duas pontas = 8 × este número.')
            with b:num('flange_pitch','Passo ao longo da barra (mm)')
            with st.expander('Bordas e folga central das mesas'):
                a,b=st.columns(2)
                with a:num('flange_member_end','Ponta do perfil → primeiro furo (mm)')
                with b:num('flange_cover_end','Último furo → ponta da tala (mm)')
                if values['include_inner_flange_plates']:
                    num('inner_clear_band','Faixa central livre entre tiras internas (mm)',help='Deve acomodar a alma, as concordâncias e as talas de alma. O gabarito dos parafusos é calculado com esta faixa e a largura interna.')
            st.subheader('3 · Talas da alma e parafusos')
            st.caption('Duas talas de alma, atravessadas pelos mesmos parafusos. Quantidades por ponta do perfil:')
            a,b=st.columns(2)
            with a:num('web_rows','Posições longitudinais por ponta',integer=True,help='Quantidade ao longo da barra em cada lado da emenda. Domínio atual: 2 a 20, sujeito às verificações do arranjo.')
            with b:num('web_levels','Linhas na altura da alma',integer=True,help='Quantidade de níveis verticais em cada ponta. Total de parafusos da alma = 2 × posições longitudinais × linhas na altura; não duplicar por haver duas talas.')
            st.caption(f"Alma: {values['web_rows']} × {values['web_levels']} por ponta; {2*values['web_rows']*values['web_levels']} parafusos no total.")
            with a:num('web_height','Altura da tala da alma (mm)')
            with b:num('web_t','Espessura de cada tala da alma (mm)')
            with a:num('web_pitch','Passo longitudinal da alma (mm)')
            with b:num('web_gauge','Passo vertical da alma (mm)')
            with a:select('db','Diâmetro nominal dos parafusos (pol.)',INCHES,bolt_size_label)
            with b:num('gap','Folga entre pontas dos perfis (mm)')
            if values['db']!=c.db:
                values['hole_diameter']=BOLTS_BY_DIAMETER[values['db']][0]
                st.session_state[PREFIX+'hole_diameter']=values['hole_diameter']
            st.caption('Comprimentos das talas e total de parafusos são automáticos. Ao alterar o diâmetro, o furo acompanha o máximo padrão da Tabela 14.')
            with st.expander('Bordas da alma'):
                a,b=st.columns(2)
                with a:num('web_member_end','Ponta do perfil → primeiro furo da alma (mm)')
                with b:num('web_cover_end','Último furo → ponta da tala da alma (mm)')
            with st.expander('Materiais e ajustes de detalhamento'):
                select('member_steel','Aço dos perfis',(k for k,v in STEELS.items() if v.rolled_allowed))
                select('flange_steel','Aço das talas de mesa',(k for k,v in STEELS.items() if v.plate_allowed))
                select('web_steel','Aço das talas de alma',(k for k,v in STEELS.items() if v.plate_allowed))
                select('bolt','Classe dos parafusos',('ASTM F3125 A325','ASTM F3125 A490'))
                num('hole_diameter','Diâmetro físico dos furos (mm)')
                values['threads_excluded_verified']=st.checkbox('Rosca fora dos planos de corte — detalhe verificado',key=widget_key('threads_excluded_verified',c.threads_excluded_verified))
                values['drilled']=st.checkbox('Furos broqueados documentados',key=widget_key('drilled',c.drilled))
                a,b=st.columns(2)
                with a:num('root_radius','Raio de concordância do perfil (mm)')
                with b:num('tool_radius','Raio necessário para ferramenta (mm)')
                num('fabrication_clearance','Folga adicional para montagem (mm)')
                select('exposure','Proteção superficial',('painted','weathering'),{'painted':'Aço protegido / pintado','weathering':'Aço patinável exposto'}.get)
            with st.expander('Condições e combinação adicional'):
                st.caption('O cálculo usa os esforços N/M/V informados pelo usuário. Não exige capacidades globais do membro para definir essas ações.')
                extra=st.checkbox('Conferir também uma combinação adicional informada',key=widget_key('extra_combination',c.minimum_action_policy=='provided_envelope'))
                values['minimum_action_policy']='provided_envelope' if extra else 'actual_actions_engineer_choice'
                values['minimum_reference']=c.minimum_reference.strip() or USER_ACTION_REFERENCE
                st.caption('O piso de 45 kN é tratado em um caso adicional, na direção e no sentido de N/V. O momento independente é preservado. A recomendação de 6.1.5.3 é uma escolha do responsável.')
                if values['minimum_action_policy']=='provided_envelope':
                    values['minimum_reference']=st.text_input('Referência da combinação adicional',key=widget_key('minimum_reference',c.minimum_reference))
                    for field,label,factor in [('minimum_N','N mínimo (kgf)',KGF),('minimum_M','M mínimo (kgf·m)',KGF*1000),('minimum_V','V mínimo (kgf)',KGF)]:num(field,label,factor)
                values['integrity_included']=st.checkbox('As ações incluem os requisitos de integridade aplicáveis',key=widget_key('integrity_included',c.integrity_included))
                supported=st.checkbox('Montagem completa e contato firme nas sobreposições',key=widget_key('supported',c.assembly_detail=='complete_row_supported_detail_v1'))
                values['assembly_detail']='complete_row_supported_detail_v1' if supported else 'unsupported_detail'
                st.caption(' '.join(DETAIL_CONDITIONS))
            with st.expander('Deslizamento em serviço · quando exigido'):
                values['no_slip_required']=st.checkbox('Exigir verificação contra deslizamento',key=widget_key('no_slip_required',c.no_slip_required))
                if values['no_slip_required']:
                    select('slip_action_basis','Base de ações',('pending','rare_service','normal_uls_70'),{'pending':'Selecionar','rare_service':'Combinação rara de serviço','normal_uls_70':'70% da combinação última normal'}.get)
                    select('slip_surface_class','Classe de superfície',('pending','A','B','C','galvanized'),{'pending':'Selecionar','A':'A','B':'B','C':'C','galvanized':'Galvanizada'}.get)
                    if values['slip_action_basis']=='rare_service':
                        for field,label,factor in [('slip_service_N','N de serviço (kgf)',KGF),('slip_service_M','M de serviço (kgf·m)',KGF*1000),('slip_service_V','V de serviço (kgf)',KGF)]:num(field,label,factor)
        current=replace(c,**values);st.session_state[PREFIX+'project_object']=current
        r=evaluate(current);st.session_state[PREFIX+'result']=r
        with right:
            with st.container(key=PREFIX+'drawing'):
                st.subheader('Geometria atual')
                view=st.segmented_control('Vista',('conjunto','corte','alma','mesa'),format_func={'conjunto':'Conjunto','corte':'Corte','alma':'Alma','mesa':'Mesa'}.get,default='conjunto',key='_wsnmv_view') or 'conjunto'
                try:
                    if r['geometry']:st.image(image_bytes(current,view=view,result=r),width='stretch')
                except (ValueError,ArithmeticError,TypeError) as exc:st.warning('Desenho indisponível: '+str(exc))
                text=STATUS.get(r['status'],r['status'])
                (st.success if r['status']=='LOCAL_CHECKS_PASS_WITHIN_SCOPE' else st.error if r['status'] in ('VERIFIED_SUBCHECK_FAIL','DETAIL_FAIL','SERVICE_SLIP_FAILURE','INVALID_GEOMETRY','INVALID_INPUT','NUMERICAL_FAILURE') else st.warning)(text)
                a,b=st.columns(2)
                a.metric('Talas de mesa · comprimento',f'{r.get("geometry",{}).get("flange_length_mm",0):g} mm')
                b.metric('Talas de alma · comprimento',f'{r.get("geometry",{}).get("web_length_mm",0):g} mm')
                st.caption('Vista ampliável. O painel acompanha a rolagem em telas largas; no celular segue o fluxo normal.')
    st.subheader('Resultados por componente')
    m,_=maximum_index(r)
    st.caption(('Maior índice calculado: '+ratio_text(m) if m is not None else 'Sem índice calculado')+' · índice ≤ 1 indica atendimento daquela verificação; confira também os avisos e o escopo.')
    st.dataframe(pd.DataFrame(verification_rows(r),columns=['Verificação','Solicitação','Resistência','Un.','Índice','Resultado','Caso / referência']),hide_index=True,width='stretch')
    with st.expander('Detalhamento e condições do cálculo'):
        for item in r['issues']:
            (st.error if item['severity'] in ('invalid_input','invalid_geometry','detail_fail','numerical_failure') else st.warning if 'pending' in item['severity'] or item['severity']=='warning' else st.caption)(item['text'])
    st.subheader('Salvar entradas e memória')
    try:payload=json.dumps(current.to_dict(),ensure_ascii=False,indent=2,allow_nan=False)
    except ValueError as exc:st.error('Corrija as entradas para salvar o JSON: '+str(exc));return
    st.download_button('Salvar entradas JSON',payload,file_name='emenda_w_nmv.json',mime='application/json')
    a,b=st.columns(2)
    for container,kind,label in [(a,'summary','resumido'),(b,'full','completo')]:
        if container.button('Preparar Word '+label,key='_wsnmv_'+kind):
            st.session_state['_wsnmv_doc_'+kind]=(input_digest(current),report_docx(current,summary=kind=='summary'))
        saved=st.session_state.get('_wsnmv_doc_'+kind)
        if saved and saved[0]==input_digest(current):
            container.download_button('Baixar Word '+label,saved[1],file_name='emenda_w_'+label+'.docx',mime='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
        elif saved:container.caption('Entradas alteradas. Prepare novamente o Word para exportar o resultado atual.')
