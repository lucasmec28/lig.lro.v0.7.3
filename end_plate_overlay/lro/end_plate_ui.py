"""Entradas em kgf, kgf·m e mm; motor independente da interface."""
from .display_precision import calculated_text
from .display_precision import display_format, display_frame, display_value, number_input
from dataclasses import fields,asdict,replace
import json,hashlib,math
import pandas as pd
import streamlit as st
from .load_conventions import render as render_load_convention
from .models import profiles,STEELS,BOLTS,DIAMETERS,KGF,VERSION
from .package_identity import PACKAGE_ID as VERSION  # display only; native serializers remain frozen
from .end_plate import EndPlate,STOCK,presets,evaluate,fillet_minimum,fillet_edge_maximum
from .end_plate_drawing import image_bytes
from .end_plate_detail import DETAIL_FIELDS,DETAIL_SCOPE,next_stock_thickness,validate_detail_inputs
from .end_plate_presentation import result_indices,ratio_text,summary_lines,SCOPE_NOTICE
from .report import BRAND,LINK,number,display

P=profiles();EXAMPLES=presets()
# Full 8ES verification snapshots exceed the former 200 kB upload guard.
# Keep a finite bound that accepts the application's own readable JSON export.
MAX_PROJECT_BYTES=1_000_000

# Imports must fit their family's actual controls before session replacement.
# Inactive dimensions retain their stored values instead of being clamped.
_PINNED_UI_RANGES={
    'tp':(.1,100.),'bp':(1.,None),'gauge':(1.,None),'n':(2,10),
    'pitch':(1.,None),'overhang':(.1,None),'weld':(.1,None),'flange_weld_size':(.1,None),
    'fw':(1.,None),'tool_radius':(1.,None),'inclination':(-89.9,89.9),
}
_PINNED_M_ZERO=1e-9  # N·mm; same numerical-zero tolerance as the engine.
_MOMENT_UI_RANGES={
    'tp':(.1,100.),'bp':(1.,None),'gauge':(1.,None),
    'pfi':(1.,None),'pfo':(1.,None),'edge':(1.,None),
    'fw':(1.,None),'tool_radius':(1.,None),'intermediate_n':(0,10),
}
_STIFFENER_FIELDS=('stiffener_steel','stiffener_t','stiffener_length',
                   'stiffener_clip','stiffener_landing','stiffener_weld','stiffener_electrode','stiffener_compatible','stiffener_clearance')
_STIFFENER_UI_RANGES={'stiffener_t':(.1,100.),'stiffener_length':(.1,None),
                      'stiffener_clip':(0.,None),'stiffener_landing':(.1,None)}

def moment_import(c):
    """Reject malformed/unrepresentable inputs before touching the live draft.

    These are widget limits, not added engineering restrictions. In particular,
    inactive pinned fields and the both-end bottom overhang are not normalized.
    """
    if c.kind!='moment':return c
    validate_detail_inputs(c)
    def reject(key,value,reason):
        raise ValueError(f'{display_value(key)}={value!r}: {display_value(reason)} O projeto atual foi preservado.')
    for key in ('kind','layout','variant','project','beam_steel','support_steel','plate_steel','bolt','notes','stiffener_steel','stiffener_weld','stiffener_electrode'):
        value=getattr(c,key)
        if not isinstance(value,str):reject(key,value,'Este campo requer texto.')
    for key in ('reinforced_edge','threads','drilled','norm_minimum','stiffener_compatible','stiffener_clearance'):
        value=getattr(c,key)
        if type(value) is not bool:reject(key,value,'Este campo requer um valor booleano.')
    for key in ('n','intermediate_n'):
        value=getattr(c,key)
        if type(value) is not int:reject(key,value,'Este campo requer um número inteiro, sem valores booleanos.')
    for key in ('db','tp','bp','gauge','pitch','overhang','pfi','pfo','pb','edge','weld','fw','tool_radius','V','N','M','stiffener_t','stiffener_length','stiffener_clip','stiffener_landing'):
        value=getattr(c,key)
        if type(value) not in (int,float):reject(key,value,'Este campo requer um número, sem valores booleanos.')
        try:finite=math.isfinite(value)
        except OverflowError:finite=False
        if not finite:reject(key,value,'Este campo requer um número finito representável.')
    if c.variant not in ('4E','4ES','8ES','MRE12_U'):reject('variant',c.variant,'Selecione 4E, 4ES, 8ES ou MRE1/2.')
    ranges=dict(_MOMENT_UI_RANGES)
    if c.is_stiffened:
        ranges.update(_STIFFENER_UI_RANGES)
        if c.stiffener_weld!='CJP':reject('stiffener_weld',c.stiffener_weld,f'A variante inicial {display_value(c.variant)} admite somente CJP.')
        if c.stiffener_electrode!='E7018':reject('stiffener_electrode',c.stiffener_electrode,f'A rota inicial {display_value(c.variant)} admite somente E7018.')
        if c.stiffener_steel not in STEELS or not STEELS[c.stiffener_steel].plate_allowed:
            reject('stiffener_steel',c.stiffener_steel,'Selecione um aço de chapa do catálogo.')
    if c.is_8es or c.is_mre12:ranges['pb']=(1.,None)
    if c.layout=='top':ranges['overhang']=(0.,None)
    for key,(lo,hi) in ranges.items():
        value=getattr(c,key)
        if value<lo or (hi is not None and value>hi):
            bound=f"{display_format(lo, 'g')} a {display_format(hi, 'g')}" if hi is not None else f"no mínimo {display_format(lo, 'g')}"
            reject(key,value,f'A interface aceita {display_value(bound)}.')
    if c.db not in DIAMETERS.values():reject('db',c.db,'A interface aceita somente os diâmetros exatos do catálogo.')
    return c

def pinned_import(c):
    if c.kind!='pinned':return c
    for key,(lo,hi) in _PINNED_UI_RANGES.items():
        value=getattr(c,key)
        if isinstance(value,bool) or not isinstance(value,(int,float)):
            raise ValueError(f'{display_value(key)}={value!r}: este campo requer um número representável pela interface.')
        if not math.isfinite(value) or value<lo or (hi is not None and value>hi):
            bound=f"{display_format(lo, 'g')} a {display_format(hi, 'g')}" if hi is not None else f"no mínimo {display_format(lo, 'g')}"
            raise ValueError(f'{display_value(key)}={value!r}: a interface aceita {display_value(bound)}. O projeto atual foi preservado.')
    from .end_plate_inclined import PROCESSES,POSITIONS
    if c.weld_process not in PROCESSES or c.weld_position not in POSITIONS:
        raise ValueError('Processo ou posição de soldagem inválido. Projeto atual preservado.')
    if c.db not in DIAMETERS.values():
        raise ValueError(f'db={c.db!r}: a interface aceita somente os diâmetros exatos do catálogo. O projeto atual foi preservado.')
    # The pinned controls have no moment input. Make this normalization explicit,
    # rather than accepting a tiny M only to lose it during widget reconstruction.
    return replace(c,M=0.) if abs(c.M)<=_PINNED_M_ZERO else c

def seed(c,restore_draft=False):
    s=st.session_state
    projects=dict(s.get('_end_plate_projects',{}));projects[c.kind]=c.to_dict()
    s['_end_plate_projects']=projects
    s.ep_model=asdict(c);s.ep_screen_kind=c.kind
    if c.kind=='moment':
        drafts=dict(s.get('_ep_variant_drafts',{}));drafts[c.variant]=asdict(c)
        s['_ep_variant_drafts']=drafts
    for f in fields(c):
        if f.name not in ('beam','support','V','N','M'):s['ep_'+f.name]=getattr(c,f.name)
    if c.kind=='pinned':s['ep_flange_weld']=float(c.flange_weld_size)
    for k in ('beam','support'):s['ep_'+k+'_name']=getattr(c,k).name
    s.ep_V_kgf=c.V/KGF;s.ep_N_kgf=c.N/KGF;s.ep_M_kgfm=c.M/(1000*KGF)
    s.ep_db_label=next(k for k,v in DIAMETERS.items() if v==c.db)
    s.ep_t_label=next((k for k,v in STOCK.items() if v==c.tp),'Personalizada')
    if c.kind=='moment':s['_ep_moment_overhang']=c.overhang
    if c.kind in ('pinned','moment'):
        custom_key=f'_ep_{display_value(c.kind)}_custom_tp';label_key=f'_ep_{display_value(c.kind)}_t_label'
        if not restore_draft or custom_key not in s:
            s[custom_key]=c.tp
            s[label_key]=s.ep_t_label
        else:
            s.ep_t_label=s.get(label_key,s.ep_t_label)
        if s.ep_t_label=='Personalizada':s.ep_tp=s[custom_key]
    s.pop('ep_report',None)

def preserve_variant_draft():
    """Save a complete moment draft separately from conditional widget keys."""
    s=st.session_state
    if s.ep_model['kind']!='moment':return
    variant=s.ep_model['variant']
    drafts=dict(s.get('_ep_variant_drafts',{}));drafts[variant]=dict(s.ep_model)
    s['_ep_variant_drafts']=drafts
    controls=dict(s.get('_ep_variant_controls',{}))
    controls[variant]={'custom_tp':s.get('_ep_moment_custom_tp',s.ep_model['tp']),
                       't_label':s.get('_ep_moment_t_label',s.ep_t_label),
                       'overhang':s.get('_ep_moment_overhang',s.ep_model['overhang'])}
    s['_ep_variant_controls']=controls

def load_example():
    c=EXAMPLES[st.session_state.ep_example];seed(c)
    st.session_state.connection_family='End plate · '+('rotulada' if c.kind=='pinned' else 'engastada')

def load_json():
    try:
        up=st.session_state.ep_upload
        if up is None:raise ValueError('Selecione um projeto JSON.')
        if len(up.getvalue())>MAX_PROJECT_BYTES:raise ValueError('Projeto maior que 1 MB.')
        c=EndPlate.from_dict(json.loads(up.getvalue()))
        if c.beam.name not in P or c.support.name not in P:raise ValueError('Esta interface utiliza seções do catálogo.')
        if c.beam!=P[c.beam.name] or c.support!=P[c.support.name]:raise ValueError('Dimensões dos perfis diferem do catálogo. O arquivo não será alterado silenciosamente.')
        c=moment_import(pinned_import(c))
        r=evaluate(c)
        if any(i.severity=='error' for i in r.issues):raise ValueError('; '.join(i.text for i in r.issues if i.severity=='error'))
        if getattr(r,'numeric_failures',[]):raise ValueError('Falha numérica: '+', '.join(row.name for row in r.numeric_failures)+'. O projeto atual foi preservado.')
        if any(i.origin=='numeric' for i in r.issues):raise ValueError('Falha numérica: '+ '; '.join(i.text for i in r.issues if i.origin=='numeric')+' O projeto atual foi preservado.')
        seed(c);st.session_state.connection_family='End plate · '+('rotulada' if c.kind=='pinned' else 'engastada');st.session_state.pop('ep_import_error',None)
    except (ValueError,TypeError,KeyError,OverflowError,AttributeError) as exc:st.session_state.ep_import_error=str(exc)

def stock_change():
    if st.session_state.ep_kind in ('pinned','moment'):
        kind=st.session_state.ep_kind
        st.session_state[f'_ep_{display_value(kind)}_t_label']=st.session_state.ep_t_label
        if st.session_state.ep_t_label=='Personalizada':
            st.session_state.ep_tp=st.session_state[f'_ep_{display_value(kind)}_custom_tp']
            return
    if st.session_state.ep_t_label in STOCK:st.session_state.ep_tp=STOCK[st.session_state.ep_t_label]

def custom_thickness_change():
    # This key is never attached to a widget, so Streamlit does not discard it
    # when stock thickness is selected or another connection family is shown.
    if st.session_state.ep_kind in ('pinned','moment'):
        st.session_state[f'_ep_{display_value(st.session_state.ep_kind)}_custom_tp']=st.session_state.ep_tp

def detail_auto_change():
    if not st.session_state.ep_detail_rib_auto_t:
        suggested=next_stock_thickness(P[st.session_state.ep_beam_name].tw)
        if suggested is not None:st.session_state.ep_detail_rib_t=suggested

def bottom_overhang_change():
    st.session_state['_ep_moment_overhang']=st.session_state.ep_overhang

def preserve_option(options,key):
    """Show a dormant imported choice verbatim when a variant activates it.

    An unsupported choice must reach validation, never become the first item.
    """
    value=st.session_state[key]
    return options if value in options else options+[value]

def variant_change():
    # First activation inherits unchanged inputs. Revisiting a variant restores
    # its own complete draft, including custom values hidden by stock widgets.
    s=st.session_state
    target=s.ep_variant
    preserve_variant_draft()
    data=dict(s.get('_ep_variant_drafts',{}).get(target,s.ep_model))
    data['variant']=target
    if target=='MRE12_U' and target not in s.get('_ep_variant_drafts',{}):
        # Explicit choice of this fixed six-row family; previous variant draft remains intact.
        data['layout']='both';data['intermediate_n']=0
    if target!='MRE12_U':
        data.pop('cjp_electrode',None);data.pop('cjp_compatible',None)
    controls=s.get('_ep_variant_controls',{}).get(target)
    if controls:
        s['_ep_moment_custom_tp']=controls['custom_tp']
        s['_ep_moment_t_label']=controls['t_label']
        s['_ep_moment_overhang']=controls['overhang']
    c=EndPlate.from_dict({'schema_version':1,'connection_type':'end_plate','connection':data})
    seed(c,restore_draft=True)

def profile_change(key):
    p=P[st.session_state['ep_'+key+'_name']]
    st.session_state['ep_'+key+'_steel']='ASTM A36' if p.family in ('CS','CVS','VS','Soldado') else 'ASTM A572 Gr.50'

def verification_table(checks,with_case=False):
    rows=[]
    for row in checks:
        valid=getattr(row,'applicable',True) and getattr(row,'numerically_valid',True)
        sd,u=display(row.demand,row.unit) if valid else ('—',row.unit)
        rd,_=display(row.resistance,row.unit) if valid else ('—',row.unit)
        entry={'Verificação':row.name,'Tipo':row.category,'Sd / valor':sd,'Rd / limite':rd,'Unidade':u,'Índice':row.ratio if valid else None,'Resultado':getattr(row,'outcome','Atende' if row.passed else 'Não atende')}
        if with_case:entry['Caso governante']=row.case
        rows.append(entry)
    st.dataframe(display_frame(pd.DataFrame(rows)),hide_index=True,width='stretch')

def render(kind):
    if kind=='pinned':
        if st.session_state.get('ep_pinned_method','').startswith('NBR'):
            st.session_state['ep_pinned_method']='NBR · V na alma e N na seção completa'
        method=st.radio('Método da end plate rotulada', ['NBR · V na alma e N na seção completa', 'SCI/Eurocode · somente V na alma da coluna'],key='ep_pinned_method')
        if method.startswith('SCI/'):
            from .end_plate_sci_ui import render as render_sci
            render_sci()
            return
        st.caption('EP-NV-R03 · Chapa de altura total, soldada à alma e às mesas, com pernas independentes. V na alma; N na seção completa. Tração e compressão simultâneas ao cortante, em casos separados.')
    from .end_plate_report import create_report
    if st.session_state.get('ep_screen_kind')!=kind or 'ep_project' not in st.session_state:
        saved=st.session_state.get('_end_plate_projects',{}).get(kind)
        seed(EndPlate.from_dict(saved) if saved else next(c for c in EXAMPLES.values() if c.kind==kind),restore_draft=bool(saved))
    with st.sidebar:
        st.caption('LRO Ligações '+VERSION)
        st.selectbox('Exemplos de end plate',list(EXAMPLES),key='ep_example')
        st.button('Carregar exemplo',on_click=load_example,use_container_width=True)
        st.file_uploader('Projeto de end plate',type=['json'],key='ep_upload')
        st.button('Abrir projeto de end plate',on_click=load_json,use_container_width=True)
        if 'ep_import_error' in st.session_state:st.error(st.session_state.ep_import_error)
        st.divider();st.caption(BRAND);st.link_button('LinkedIn · Lucas Oliveira',LINK)
    # A loaded example can change the connection kind; the header tracks the object.
    k=st.session_state.ep_kind
    for key,default in [('inclination',0.),('weld_process',''),('weld_position','')]:
        st.session_state.ep_model.setdefault(key,default)
        if 'ep_'+key not in st.session_state:st.session_state['ep_'+key]=st.session_state.ep_model[key]
    if 'flange_weld' not in st.session_state.ep_model:
        st.session_state.ep_model['flange_weld']=None
    if k=='pinned' and st.session_state.get('ep_flange_weld') is None:
        value=st.session_state.ep_model.get('flange_weld')
        st.session_state.ep_flange_weld=float(st.session_state.ep_model['weld'] if value is None else value)
    if k=='moment':
        for key in _STIFFENER_FIELDS+tuple(DETAIL_FIELDS)+('pb','cjp_electrode','cjp_compatible'):
            if 'ep_'+key not in st.session_state:
                st.session_state['ep_'+key]=st.session_state.ep_model[key]
        # A conditional widget can leave a stale keyed value when it disappears.
        # Keep the inactive bottom dimension outside the widget lifecycle.
        st.session_state.ep_overhang=st.session_state.get('_ep_moment_overhang',st.session_state.ep_model['overhang'])
    st.title('End plate '+('rotulada' if k=='pinned' else 'de momento'))
    if k=='moment':st.caption('EP-M-R01 · Esforços N, V e M no plano · resultados por componente')
    st.caption('Viga na mesa de coluna · perfis I · análise plana · uma combinação de cálculo')
    st.text_input('Identificação do projeto',key='ep_project')
    left,right=st.columns([.95,1.5],gap='large')
    with left:
        st.subheader('1. Perfis e esforços' if k=='moment' else 'Perfis e esforços')
        st.selectbox('Viga',list(P),key='ep_beam_name',on_change=profile_change,args=('beam',))
        st.selectbox('Coluna',list(P),key='ep_support_name',on_change=profile_change,args=('support',))
        b=P[st.session_state.ep_beam_name];s=P[st.session_state.ep_support_name]
        if k=='pinned':
            from .end_plate_inclined import ANGLE_NOTE
            number_input('Inclinação da barra α (°)',min_value=-89.9,max_value=89.9,step=1.,format='%.2f',key='ep_inclination',help=ANGLE_NOTE)
            st.caption(ANGLE_NOTE)
        x,y=st.columns(2)
        with x:V=number_input('V perpendicular à barra (kgf)' if k=='pinned' else 'V vertical (kgf)',key='ep_V_kgf',format='%.2f')*KGF
        with y:N=number_input('N axial (kgf)',key='ep_N_kgf',format='%.2f')*KGF
        M=number_input('M maior inércia (kgf·m)',key='ep_M_kgfm',format='%.2f')*1000*KGF if k=='moment' else 0.
        load_convention_slot = st.empty()
        st.caption('Esforços já majorados. N positivo: tração; N negativo: compressão.'+(' M positivo: tração na mesa superior; negativo: mesa inferior.' if k=='moment' else ' Sem momento externo.'))

        st.subheader('2. Chapa e parafusos' if k=='moment' else 'Chapa e parafusos')
        if k=='moment':
            st.selectbox('Variante de end plate',['4E','4ES','8ES','MRE12_U'],key='ep_variant',on_change=variant_change,
                         format_func=lambda v:dict([('4E','4E · 8 parafusos, sem nervuras (6 se extensão só acima)'),('4ES','4ES · 8 parafusos e duas nervuras'),('8ES','8ES · 16 parafusos e duas nervuras'),('MRE12_U','12 parafusos sem nervuras · MRE1/2')])[v])
            if st.session_state.ep_variant=='MRE12_U':
                st.caption('12 parafusos: seis recebem tração e os seis do lado comprimido recebem o cortante. Extensões simétricas.')
            elif st.session_state.ep_variant=='4ES':
                st.caption('Oito parafusos e duas nervuras externas, alinhadas à alma; extensões simétricas.')
            elif st.session_state.ep_variant=='8ES':
                st.caption('16 parafusos: oito recebem tração e todos recebem cortante. Duas nervuras externas; extensões simétricas.')
        if k=='moment':st.selectbox('Extensão da chapa',['both','top'],key='ep_layout',format_func=lambda v:'Acima e abaixo' if v=='both' else 'Somente acima',help='As variantes 4ES, 8ES e MRE1/2 usam extensões simétricas. Um projeto importado incompatível permanece sinalizado no resultado.')
        x,y=st.columns(2)
        with x:
            st.selectbox('Espessura da chapa (pol.)',list(STOCK)+['Personalizada'],key='ep_t_label',on_change=stock_change)
            if st.session_state.ep_t_label=='Personalizada':
                tp=number_input('Espessura tp (mm)',min_value=.1,max_value=100.,key='ep_tp',on_change=custom_thickness_change)
                st.session_state[f'_ep_{display_value(k)}_custom_tp']=tp
            else:tp=STOCK[st.session_state.ep_t_label];st.caption(number(tp,4)+' mm')
            number_input('Largura bp (mm)',min_value=1.,key='ep_bp')
        with y:
            st.selectbox('Parafusos Ø (pol.)',list(DIAMETERS),key='ep_db_label')
            number_input('Gabarito g (mm)',min_value=1.,key='ep_gauge')
        if k=='pinned':
            x,y=st.columns(2)
            with x:number_input('Linhas de parafusos',min_value=2,max_value=10,key='ep_n')
            with y:number_input('Passo p (mm)',min_value=1.,key='ep_pitch')
            number_input('Sobra acima e abaixo (mm)',min_value=.1,key='ep_overhang')
            st.caption('Grupo centrado no corte, duas colunas entre as mesas. Passo e sobras medidos na vertical da chapa; altura calculada a partir de d/cosα.')
        else:
            x,y=st.columns(2)
            with x:number_input('Mesa → linha externa pfo (mm)',min_value=1.,key='ep_pfo')
            with y:number_input('Mesa → linha interna pfi (mm)',min_value=1.,key='ep_pfi')
            if st.session_state.ep_variant in ('8ES','MRE12_U'):
                x,y=st.columns(2)
                with x:number_input('Passo adicional pb (mm)',min_value=min(1.,float(st.session_state.ep_pb)),key='ep_pb',help='MRE1/2: separação das duas linhas internas junto a cada mesa, sem passo externo adicional. 8ES: separação das linhas internas e externas.')
                with y:number_input('Linha externa → borda e (mm)',min_value=1.,key='ep_edge')
            else:number_input('Linha externa → borda e (mm)',min_value=1.,key='ep_edge')
            if st.session_state.ep_layout=='top':
                number_input('Sobra abaixo da mesa inferior (mm)',min_value=0.,key='ep_overhang',on_change=bottom_overhang_change,help='Distância da face inferior da viga até a borda inferior da chapa. Afeta a altura e as distâncias à borda no arranjo com extensão somente acima.')
            with st.expander('Linhas intermediárias · detalhamento',expanded=bool(st.session_state.ep_intermediate_n)):
                number_input('Linhas intermediárias entre as mesas',min_value=0,max_value=10,step=1,key='ep_intermediate_n',disabled=st.session_state.ep_variant in ('MRE12_U','8ES') and not st.session_state.ep_intermediate_n,help='MRE1/2 e 8ES exigem zero linhas intermediárias. Nas variantes 4E/4ES, linhas adicionais não têm crédito resistente e sinalizam extrapolação.')
            st.caption(('MRE1/2: seis parafusos em tração sem cisalhamento e seis do lado comprimido recebendo V/6; 12 físicos, sem linhas adicionais.' if st.session_state.ep_variant=='MRE12_U' else '8ES: oito parafusos com tração e cisalhamento e oito apenas com cisalhamento; oito linhas primárias, sem linhas adicionais.' if st.session_state.ep_variant=='8ES' else st.session_state.ep_variant+': quatro parafusos na região tracionada, mais os parafusos do lado comprimido.')+' A altura da chapa é calculada automaticamente.')
        if k=='moment' and st.session_state.ep_variant in ('4ES','8ES'):
            with st.expander('Nervuras '+st.session_state.ep_variant+' · acima e abaixo',expanded=True):
                st.selectbox('Aço das duas nervuras',preserve_option([name for name,steel in STEELS.items() if steel.plate_allowed],'ep_stiffener_steel'),key='ep_stiffener_steel')
                x,y=st.columns(2)
                with x:
                    number_input('Espessura ts (mm)',min_value=min(.1,float(st.session_state.ep_stiffener_t)),max_value=max(100.,float(st.session_state.ep_stiffener_t)),key='ep_stiffener_t')
                    number_input('Recorte em cada face (mm)',min_value=min(0.,float(st.session_state.ep_stiffener_clip)),key='ep_stiffener_clip')
                with y:
                    number_input('Comprimento Lst (mm)',min_value=min(.1,float(st.session_state.ep_stiffener_length)),key='ep_stiffener_length')
                    number_input('Patamares de terminação (mm)',min_value=min(.1,float(st.session_state.ep_stiffener_landing)),key='ep_stiffener_landing')
                eight=st.session_state.ep_variant=='8ES'
                hst=st.session_state.ep_pfo+st.session_state.ep_edge+(st.session_state.ep_pb if eight else 0.)
                st.caption(f'hst = pfo + '+('pb + ' if eight else '')+f"e = {display_format(hst, 'g')} mm. Trechos conectados: chapa {display_format(hst - st.session_state.ep_stiffener_clip, 'g')} mm; mesa {display_format(st.session_state.ep_stiffener_length - st.session_state.ep_stiffener_clip, 'g')} mm. O recorte não recebe solda.")
                st.selectbox('Juntas nervura–chapa e nervura–mesa',preserve_option(['CJP'],'ep_stiffener_weld'),key='ep_stiffener_weld')
                st.selectbox('Consumível da rota CJP '+st.session_state.ep_variant,preserve_option(['E7018'],'ep_stiffener_electrode'),key='ep_stiffener_electrode')
                st.caption('As condições abaixo são premissas do detalhe adotado no cálculo; não constituem atestado de inspeção ou execução da solda.')
                st.checkbox('CJP contínua, E7018 e procedimento compatíveis nas duas interfaces (NBR Tabela 8)',key='ep_stiffener_compatible')
                st.checkbox('Recorte libera a CJP da mesa e sua preparação; viga soldada antes das nervuras',key='ep_stiffener_clearance')
                st.caption('Aços independentes da viga, chapa e nervuras: A36/A572 Gr.42/Gr.50. Cada CJP usa o menor fy e a menor espessura conectada; ambas devem desenvolver a nervura. E7018, fw=485 MPa, baixo hidrogênio e preaquecimento pelo grupo de maior resistência (Tabela 8, nota a). A declaração inclui o procedimento qualificado. Soldar a viga à chapa antes das nervuras; sem reforço da coluna.')
        if k=='moment' and st.session_state.ep_variant in ('4E','MRE12_U'):
            with st.expander('Nervuras opcionais · detalhamento'):
                st.checkbox('Incluir nervuras de detalhamento',key='ep_detail_ribs')
                if st.session_state.ep_detail_ribs:
                    st.caption(DETAIL_SCOPE)
                    st.checkbox('Espessura automática: próxima comercial acima da alma',key='ep_detail_rib_auto_t',on_change=detail_auto_change)
                    if st.session_state.ep_detail_rib_auto_t:
                        suggested=next_stock_thickness(b.tw)
                        st.caption('t = '+(display_format(suggested,'g')+' mm' if suggested is not None else 'fora do catálogo; selecione espessura manual'))
                    else:number_input('Espessura da nervura de detalhe (mm)',min_value=.1,max_value=100.,key='ep_detail_rib_t')
                    number_input('Comprimento da nervura de detalhe (mm)',min_value=20.,max_value=10000.,key='ep_detail_rib_length')
                    st.caption('Alinhadas à alma, nas extensões selecionadas; aço da chapa. Terminações e recorte de 20 mm, limitados à metade da extensão quando necessário.')
        with st.expander('Soldas e montagem',expanded=k=='pinned'):
            if k=='pinned':
                web_col,flange_col=st.columns(2)
                with web_col:
                    number_input('Filete da alma (mm)',min_value=.1,key='ep_weld',step=.5,format='%.2f')
                    st.caption('Detalhamento: '+display_format(fillet_minimum(min(b.tw,tp)),'g')+' a '+display_format(fillet_edge_maximum(b.tw,st.session_state.ep_reinforced_edge),'g')+' mm.')
                with flange_col:
                    number_input('Filete das mesas (mm)',min_value=.1,key='ep_flange_weld',step=.5,format='%.2f')
                    st.caption('Detalhamento: '+display_format(fillet_minimum(min(b.tf,tp)),'g')+' a '+display_format(fillet_edge_maximum(b.tf,st.session_state.ep_reinforced_edge),'g')+' mm.')
                st.caption('Alma: filetes nas duas faces. Mesas: mesma perna nos filetes internos e externos das duas mesas. Resistências verificadas com cada valor informado.')
                st.checkbox('Bordas com reforço de solda',key='ep_reinforced_edge')
                if abs(st.session_state.ep_inclination)>30:
                    from .end_plate_inclined import PROCESSES,POSITIONS
                    st.caption('O lado agudo exige conferir a perda de garganta Z. Informe a execução real das soldas das mesas; não é a posição da barra em serviço.')
                    st.selectbox('Processo de soldagem das mesas',list(PROCESSES),format_func=PROCESSES.get,key='ep_weld_process')
                    st.selectbox('Posição de soldagem das mesas',list(POSITIONS),format_func=POSITIONS.get,key='ep_weld_position')
            else:st.write('Mesas e alma da viga soldadas à chapa por juntas de penetração total, com metal de adição compatível.')
            if k=='moment' and st.session_state.ep_variant=='MRE12_U':
                st.selectbox('Consumível CJP das mesas e alma',preserve_option(['E7018'],'ep_cjp_electrode'),key='ep_cjp_electrode')
                st.checkbox('CJP das mesas e alma: procedimento, preparação e consumível compatíveis (NBR Tabela 8)',key='ep_cjp_compatible')
                st.caption('Confirmar largura total conectada, baixo hidrogênio, preaquecimento e qualificação real do procedimento. Cálculo base sem filetes ou crédito às nervuras opcionais.')
            number_input('Resistência do eletrodo fw (MPa)',min_value=1.,key='ep_fw')
            number_input('Raio de ferramenta/porca (mm)',min_value=1.,key='ep_tool_radius')
        with st.expander('Materiais e critérios'):
            st.caption('Cada componente conserva seu próprio aço. Mudar a chapa não altera a viga, a coluna ou as nervuras.')
            for key,label,p in [('beam_steel','Aço da viga',b),('support_steel','Aço da coluna',s),('plate_steel','Aço da chapa',None)]:
                welded=p is None or p.family in ('CS','CVS','VS','Soldado')
                options=[x for x,v in STEELS.items() if v.plate_allowed] if welded else [x for x,v in STEELS.items() if v.rolled_allowed]
                st.selectbox(label,options,key='ep_'+key)
            st.selectbox('Classe dos parafusos',[x for x in BOLTS if x!='ASTM A307'],key='ep_bolt')
            st.checkbox('Rosca no plano de corte',key='ep_threads')
            st.checkbox('Furos com broca, sem acréscimo de 2 mm na área líquida',key='ep_drilled')
            st.checkbox('Conferir resistência mínima de 45 kN',key='ep_norm_minimum')
        with st.expander('Observações'):st.text_area('Observações do projeto',key='ep_notes')
    if k=='moment':
        converted_actions=[('V','ep_V_kgf','kgf','N',V),('N','ep_N_kgf','kgf','N',N),('M','ep_M_kgfm','kgf·m','N·mm',M)]
        overflow=[(name,key,unit,target) for name,key,unit,target,value in converted_actions if not math.isfinite(value)]
        if overflow:
            st.error('FALHA NUMÉRICA · REVISAR ENTRADA')
            for name,key,unit,target in overflow:
                st.error(f'{display_value(name)}={st.session_state[key]!r} {display_value(unit)}: a conversão para {display_value(target)} não é finita. Reduza o valor para um número representável.')
            st.caption('O último projeto e a memória válida foram preservados. As exportações ficam ocultas enquanto esta entrada numérica não for corrigida.')
            # Do not replace either canonical snapshot, invalidate a valid stored
            # report or offer downloads for the still-invalid visible controls.
            st.stop()
    excluded=('beam','support','V','N','M','db','tp')
    values={f.name:st.session_state.get('ep_'+f.name,st.session_state.ep_model[f.name]) for f in fields(EndPlate) if f.name not in excluded}
    c=EndPlate(b,s,V=V,N=N,M=M,db=DIAMETERS[st.session_state.ep_db_label],tp=tp,**values)
    invalid_numbers=[f.name for f in fields(c) if isinstance(getattr(c,f.name),(int,float)) and not isinstance(getattr(c,f.name),bool) and not math.isfinite(getattr(c,f.name))]
    if invalid_numbers:
        st.error('FALHA NUMÉRICA · REVISAR ENTRADA')
        st.caption('Informe valores finitos em: '+', '.join(invalid_numbers)+'. O último projeto foi preservado; as exportações ficam ocultas até corrigir a entrada.')
        st.stop()
    st.session_state.ep_model=asdict(c)
    projects=dict(st.session_state.get('_end_plate_projects',{}));projects[c.kind]=c.to_dict()
    st.session_state['_end_plate_projects']=projects
    if k=='moment':preserve_variant_draft()
    with load_convention_slot.container():
        if k=='pinned':
            from .end_plate_inclined import LOAD_NOTE,plate_actions
            from .end_plate_drawing import inclination_convention
            st.info(LOAD_NOTE)
            with st.expander('Sentidos positivos de N, V e α',expanded=c.inclination!=0):
                st.image(inclination_convention(c.inclination).decode('utf-8'),width='stretch')
            if abs(c.inclination)<90:
                pa=plate_actions(c.inclination,c.N/KGF,c.V/KGF)
                st.caption('Componentes da entrada na chapa: Nch='+number(pa['N_plate'],2)+' kgf; Vch='+number(pa['V_plate'],2)+' kgf. Nch positivo afasta da coluna; Vch positivo desce.')
        else:
            st.info('Informe os esforços locais já combinados e majorados: N paralelo à viga (tração +; compressão −), V perpendicular à viga no plano da alma e M em torno do eixo de maior inércia. M positivo traciona a mesa superior; M negativo, a inferior. Uma combinação por cálculo.')
            render_load_convention(st, 'end_plate_' + k, c.N)
    r=evaluate(c);encoded=json.dumps(c.to_dict(),ensure_ascii=False,indent=2,allow_nan=False);digest=hashlib.sha256(encoded.encode()).hexdigest()
    summary=getattr(r,'summary_checks',r.checks)
    with right:
        if r.status in ('GEOMETRIA INVÁLIDA','NÃO ATENDE','NÃO ATENDE AO DETALHAMENTO','FALHA NUMÉRICA · REVISAR ENTRADA','DADOS NECESSÁRIOS AUSENTES','DADOS NECESSÁRIOS AUSENTES OU INVÁLIDOS','CONDIÇÕES DO MÉTODO NÃO SATISFEITAS'):st.error(r.status)
        elif getattr(r,'coverage_note',''):st.warning(r.status)
        elif any(i.severity in ('pending','interference','extrapolation') for i in r.issues):st.warning(r.status)
        else:st.success(r.status)
        if getattr(r,'coverage_note',''):
            with st.expander('Detalhes do resultado'):
                st.write(r.coverage_note)
        if r.calculation_note:st.caption(r.calculation_note)
        if k=='moment':st.subheader('3. Geometria e resultado')
        st.image(image_bytes(c),width='stretch')
        if c.intermediate_n:
            st.caption(f'{display_value(c.count)} parafusos no detalhe; {display_value(c.calculation_count)} no grupo base usado no cálculo. Linhas intermediárias sem crédito resistente.')
        if k=='moment':
            gap=b.d-2*(b.tf+c.pfi+(c.pb if c.is_8es or c.is_mre12 else 0.));limit=min(24*min(c.tp,s.tf),300.)
            from math import ceil
            suggested=max(0,ceil(gap/limit)-1) if math.isfinite(gap) else 0
            if (c.is_8es or c.is_mre12) and suggested:
                st.info(f"O vão central de {display_format(gap, 'g')} mm supera {display_format(limit, 'g')} mm. Revise as dimensões do detalhe de linhas fixas; esta variante não admite linhas intermediárias adicionais.")
            elif suggested>c.intermediate_n:
                st.info(f"Para o vão entre linhas internas, são necessárias pelo menos {display_value(suggested)} linhas intermediárias para não superar {display_format(limit, 'g')} mm. Confira também espaçamentos mínimos, gabarito e o arranjo resistente.")
        for issue in r.issues:
            if issue.severity=='excluded':continue
            if issue.severity in ('error','noncompliance'):st.error(calculated_text(issue.text, assignments_only=True))
            elif issue.severity in ('pending','interference','extrapolation','warning'):st.warning(calculated_text(issue.text, assignments_only=True))
        if r.checks:
            a=r.geometry['actions'];x,y,z=st.columns(3)
            indices=result_indices(r)
            x.metric('Maior índice de verificação' if k=='pinned' else 'Utilização resistente',ratio_text(indices['resistance']['max_ratio']))
            y.metric('tp mínimo calculado',number(a['tp_required'],2)+' mm')
            z.metric('Parafusos',c.count)
            if c.is_mre12:
                nom=a['nominal']
                st.caption('MRE1/2 · chapa espessa / sem alavanca na demanda de cálculo: '+('ambas as espessuras atendem.' if a['demand_no_prying'] else 'espessura de chapa ou coluna não atende.'))
                st.caption('Diagnóstico nominal separado (DG39): chapa '+('atende' if nom['plate_no_prying'] else 'não atende')+'; coluna '+('atende' if nom['column_no_prying'] else 'não atende')+'. '+('Sem prying até Mnp.' if nom['all_no_prying'] else 'Não classificada sem prying até Mnp; este diagnóstico não é um requisito adicional do procedimento por demanda.'))
            elif k=='moment':st.caption('Espessura mínima pelo método de chapa espessa do DG39; o resultado também depende da mesa da coluna e das demais verificações.')
            else:st.caption('tp mínimo considera a tração e o efeito alavanca conforme NBR 6.3.5.4. Índices de espessura são tnecessária/tinformada; não representam a capacidade global da ligação.')
            if r.minimum_factor>1:st.info('Conferência adicional de força mínima: V e N multiplicados por '+number(r.minimum_factor,3)+'. O momento externo permanece igual à entrada; não há nova majoração da combinação.')
        for line in summary_lines(r)[1:]:st.caption(line)
        if not r.checks:st.caption(summary_lines(r)[0])
        st.caption(getattr(r,'scope_notice',SCOPE_NOTICE))
        if k=='pinned' and r.geometry.get('actions',{}).get('C',max(-c.N,0))>0:st.info('Compressão: este cálculo especifica faces da chapa e da coluna usinadas e ajustadas para contato, conforme NBR 6.6.2. Incluir no detalhe de fabricação.')
        st.subheader('Salvar e exportar')
        st.download_button('Salvar projeto JSON',encoded,'Projeto_LRO_end_plate.json','application/json',use_container_width=True)
        st.download_button('Desenho vetorial SVG',image_bytes(c,'svg'),'End_plate_LRO.svg','image/svg+xml',use_container_width=True)
        if k=='moment':st.caption('Resumida: duas tabelas — entradas e resultados. Completa: desenho, casos, equações e referências.')
        detailed=st.checkbox('Memória detalhada',key='ep_detailed')
        if st.button('Gerar memória Word',type='primary',disabled=not bool(r.checks),use_container_width=True):
            st.session_state.ep_report=(digest,detailed,create_report(c,r,detailed))
        saved=st.session_state.get('ep_report')
        if saved and saved[:2]==(digest,detailed):st.download_button('Baixar memória Word',saved[2],'Memoria_end_plate_LRO.docx','application/vnd.openxmlformats-officedocument.wordprocessingml.document',use_container_width=True)
    st.subheader('Verificações')
    if r.checks:
        if k=='moment':
            from .end_plate_moment_summary import component_summary
            st.caption('Resumo por componente, com o mecanismo e o caso governantes. Condições do método aparecem separadas das resistências. Falhas e pendências permanecem no resultado.')
            verification_table(component_summary(r),with_case=True)
            with st.expander('Todas as verificações por mecanismo'):
                verification_table(r.checks,with_case=True)
        else:verification_table(summary)
        if k=='moment':
            with st.expander('Casos de cálculo · entrada e mínimo de força'):
                for record in r.case_records:
                    a=record['actions'];st.write(record['label'])
                    st.caption('N='+number(a['N']/KGF,3)+' kgf; V='+number(a['V']/KGF,3)+' kgf; M='+number(a['M']/(1000*KGF),3)+' kgf·m. Sinais conforme a entrada; M não é ampliado na conferência mínima.')
                    if record.get('reason'):st.warning(record['reason'])
                    checks=r.actual_summary if record['label']=='Entrada' else r.minimum_summary
                    if checks:verification_table(checks)
                if r.minimum_factor<=1:st.caption('Não há caso adicional de ampliação de N/V. Em momento puro, não se inventa uma direção de força mínima.')
        with st.expander('Equações e referências'):
            equation_rows=r.actual+r.minimum if k=='moment' else r.checks
            for row in equation_rows:
                st.markdown('**'+row.name+(' ['+row.case+']' if k=='moment' else '')+'**');st.write(row.equation);st.write(calculated_text(row.substitution));st.caption(calculated_text(row.variables, assignments_only=True)+' '+row.reference)
                if k=='moment':st.caption(row.outcome)
    st.divider()
    with st.expander('Premissas e limites do cálculo',expanded=k=='pinned'):
        for note in c.assumptions:
            if note!=DETAIL_SCOPE:st.write(note)
        for issue in r.issues:
            if issue.severity in ('excluded','extrapolation','noncompliance'):st.write(calculated_text(issue.text, assignments_only=True)+' ['+issue.reference+']')
    st.caption(BRAND);st.link_button('Contato no LinkedIn',LINK)
