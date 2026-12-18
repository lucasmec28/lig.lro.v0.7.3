"""Optional visual catalogue. Presentation state is confined to nav_guide_*.

No projects, widgets of physical inputs, drafts, results or imports are inspected.
Only an explicit validated open action delegates to the existing native router.
The optional gallery keeps the native form mounted. The standalone home page
has no active connection and renders only the catalogue until a family is opened.
"""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import unicodedata

from .guided_selection import (
    FAMILIES, INTERFACES, JOELHO_W, MODELS, PERMANENT_NOTE, OUTSIDE_NOTE, EMPTY_NOTE,
    STATIC_NOTES, available_models, search_families, interface_changed,
    model_changed, clear_filters, open_family, route_label,
)

ROOT = Path(__file__).resolve().parent.parent
GROUPS = (('all', 'Todas as famílias'), ('shear', 'Cortante / flexíveis'),
          ('moment', 'Momento'), ('bases', 'Placas de base'),
          ('splices', 'Emendas W'), ('bracing', 'Diagonais / chapas de nó'),
          ('seats', 'Apoios / assentos'))
BASE_NOTES = {
    'joelho_w': 'Solda direta na mesa inferior da viga. N, V e M no plano das almas. Enrijecedores opcionais.',
    'base_plate_pinned': 'Tipo 2 · quatro hastes internas. N e V sem momento aplicado. Atrito ou arruelas soldadas.',
    'base_w_uniaxial': 'Tipo 1 · quatro, seis ou oito hastes externas. N, M no eixo forte e V paralelo à alma.',
    'base_w_biaxial': 'W, HP, VS, CS, CVS ou I/H manual. A validação local cobre o W 250 × 44,8 com filetes. Demais seções em estudo. Arruelas soltas com corte servem apenas para triagem.',
    'base_plate_w_analytical': 'Duas chapas laterais contínuas. Modelo complementar com convenção de momentos própria.',
}
EXAMPLE_NOTE = ('As miniaturas são exemplos ilustrativos dos desenhos nativos; as origens estão indicadas no manifesto. '
                'Dimensões, valores, estados e verificações impressos nelas pertencem apenas ao preset identificado; '
                'não representam o projeto atual nem sua aprovação. Abra o formulário para ver o projeto real.')


# Status do método no escopo local documentado. Não ler a situação de
# um projeto nem o resultado do exemplo para definir a moldura do catálogo.
# Apenas rotinas conferidas entram na lista. Novas famílias começam pendentes.
# Ver docs/VALIDACAO_CATALOGO.md.
VALIDATED_LOCAL = frozenset({
    'w_brace_gusset', 'end_plate_pinned', 'end_plate_moment',
    'base_w_uniaxial', 'base_plate_pinned', 'base_w_biaxial',
    'w_splice_conventional', 'welded_w_splice',
    'double_angle_r016', 'welded_double_angle_r015', 'coped_double_angle_r017',
    'axial_double_angle_bolted', 'axial_single_angle_bolted',
    'welded_angle_gusset', 'welded_double_angle_gusset', 'welded_opposed_angle_gusset',
    'bolted_angle_gusset', 'corner_gusset',
    'welded_support_single_angle', 'welded_support_double_angle_shear',
    'beam_direct_seat', 'stiffened_console',
})

CARD_BORDER_CSS = """
<style>
[class*="st-key-lro_validada_"] {border: 2px solid #159457 !important;}
[class*="st-key-lro_pendente_"] {border: 2px solid #E67A16 !important;}
</style>
"""

# The packaged navy theme also styles secondary buttons inside cards. Keep
# their dark text off the primary action, including Streamlit's Markdown label.
NAVY_CARD_CSS = """
<style>
[class*="st-key-nav_guide_card_"] button[data-testid="stBaseButton-primary"] {
    color: #fff;
    background: var(--lro-navy);
    border-color: var(--lro-navy);
}
[class*="st-key-nav_guide_card_"] button[data-testid="stBaseButton-primary"]:is(:hover, :focus) {
    background: var(--lro-accent);
    border-color: var(--lro-accent);
}
[class*="st-key-nav_guide_card_"] button[data-testid="stBaseButton-primary"] p {
    color: inherit;
}
</style>
"""


def catalogue_card_key(family_id):
    status = 'validada' if family_id in VALIDATED_LOCAL else 'pendente'
    return f'lro_{status}_{family_id}'


@lru_cache(maxsize=1)
def catalogue_assets():
    """Validate the complete packaged asset map once; return no mutable globals."""
    payload = json.loads((ROOT / 'data/catalogue_native.json').read_text(encoding='utf-8'))
    if payload.get('schema') != 1 or not isinstance(payload.get('views'), list):
        raise ValueError('Manifesto de miniaturas inválido.')
    # The historical package still ships the retired Type 1 illustration.
    records = [view for view in payload['views'] if view.get('id') != 'base_plate_fixed']
    # The new card uses the same parametric drawing as the live form.
    records.append(dict(id='beam_web_double_cover',title='Alma de viga · duas talas',group='shear',
                        preset='W360 × 39,0 na W410 × 38,8',renderer='vv_drawing',
                        alt='Ligação unilateral de duas vigas a 90° com chapa central e duas talas.',
                        file='beam_web_double_cover.png'))
    records.append(dict(id='joelho_w', title=JOELHO_W, group='moment',
                        preset='Viga e pilar W 200 × 15,0 com enrijecedores transversais.',
                        renderer='joelho.desenho.desenhar',
                        alt='Pilar vertical soldado à mesa inferior da viga inclinada, com as almas no mesmo plano.',
                        file='joelho_w.png'))
    records.append(dict(id='base_w_uniaxial',title='Base W · eixo forte · NBR 8800',group='bases',
                        preset='W 310 × 52,0 com seis chumbadores',renderer='base_uniaxial_desenho',
                        alt='Tipo 1 com hastes externas, momento no eixo forte e cortante paralelo à alma.',
                        file='base_w_uniaxial.png'))
    if len(records) != len(FAMILIES) or {r.get('id') for r in records} != {f.id for f in FAMILIES}:
        raise ValueError(f'As miniaturas não correspondem às {len(FAMILIES)} famílias do catálogo.')
    result = {}
    for record in records:
        family_id = record['id']
        if family_id == 'base_w_biaxial':
            # A miniatura antiga representava o contato simplificado da R03.
            record = dict(id=family_id, group='bases', file='base_w_biaxial.png',
                          title='Base I/H · flexão biaxial 3D',
                          preset='Exemplo Mx15 com quatro chumbadores externos e arruelas soltas.',
                          renderer='w250.vistas.geometria',
                          alt='Planta cotada e perspectiva da base W 250 × 44,8 sem enrijecedores.')
        filename = record.get('file')
        if filename != family_id + '.png' or record.get('group') not in dict(GROUPS) or record['group'] == 'all':
            raise ValueError('Caminho ou grupo inválido de miniatura: ' + family_id)
        for field in ('title', 'preset', 'renderer', 'alt'):
            if not isinstance(record.get(field), str) or not record[field]:
                raise ValueError('Descrição ausente de miniatura: ' + family_id)
        if family_id in ('joelho_w', 'beam_web_double_cover', 'base_w_uniaxial', 'base_w_biaxial'):
            result[family_id] = dict(record)
            continue
        data = (ROOT / 'data/catalogue_native' / filename).read_bytes()
        if not data.startswith(b'\x89PNG\r\n\x1a\n') or sha256(data).hexdigest() != record.get('sha256'):
            raise ValueError('Miniatura ausente ou diferente do pacote: ' + family_id)
        result[family_id] = dict(record)
    return result


def validate_installation():
    catalogue_assets()


def _normalized(value):
    return ''.join(c for c in unicodedata.normalize('NFKD', str(value)).casefold()
                   if not unicodedata.combining(c))


def search_catalogue(interface='all', model='all', group='all', query=''):
    """Pure metadata AND filtering in the unchanged native route order."""
    assets = catalogue_assets()
    if group not in dict(GROUPS):
        return ()
    words = _normalized(query).split()
    return tuple(family for family in search_families(interface, model)
                 if (group == 'all' or assets[family.id]['group'] == group)
                 and all(word in _normalized(' '.join((family.id, route_label(family.route_select_value),
                     assets[family.id]['title'], family.scope_caption))) for word in words))


def _results(state):
    return search_catalogue(state.get('nav_guide_interface', 'all'), state.get('nav_guide_model', 'all'),
                            state.get('nav_guide_group', 'all'), state.get('nav_guide_query', ''))


def presentation_filter_changed(state):
    state['nav_guide_candidate'] = 'none'


def clear_catalogue_filters(state):
    clear_filters(state)
    state['nav_guide_group'] = 'all'
    state['nav_guide_query'] = ''


def choose_candidate(state, family_id):
    """Legacy metadata-only helper; direct-opening cards no longer use it."""
    state['nav_guide_candidate'] = family_id if family_id in {f.id for f in _results(state)} else 'none'


def catalogue_open(state):
    candidate = state.get('nav_guide_candidate', 'none')
    if candidate not in {family.id for family in _results(state)}:
        return False
    changed = open_family(state)
    # A repeated opening focuses the current form without reloading its project.
    state['nav_guide_catalog_expanded'] = False
    return changed


def open_catalogue_card(state, family_id):
    """Open a visible card directly; no preset, importer or project-state access."""
    if family_id not in {family.id for family in _results(state)}:
        return False
    state['nav_guide_candidate'] = family_id
    return catalogue_open(state)


def show_catalogue(state):
    state['nav_guide_catalog_enabled'] = True
    state['nav_guide_catalog_expanded'] = True


def _render_scope(st, family, asset):
    st.caption('Consulta informativa: este painel não abre nem altera a ligação.')
    st.markdown('**' + route_label(family.route_select_value) + '**')
    st.caption(family.scope_caption)
    if family.id in STATIC_NOTES:
        st.caption(STATIC_NOTES[family.id])
    st.caption(asset['preset'])


def _filters_and_cards(st, state, show_cards=True, home=False):
    assets = catalogue_assets()
    st.caption(PERMANENT_NOTE)
    st.info(EXAMPLE_NOTE)
    groups = dict(GROUPS)
    interfaces, models = dict(INTERFACES), dict(MODELS)
    interface, model = state['nav_guide_interface'], state['nav_guide_model']
    valid_interface = interface in ('all', *interfaces)
    valid_model = model in ('all', *available_models(interface))
    valid_group = state['nav_guide_group'] in groups
    row = st.columns([1, 2])
    if valid_group:
        row[0].selectbox('Grupo do catálogo', list(groups), format_func=groups.__getitem__,
                         key='nav_guide_group', on_change=presentation_filter_changed, args=(state,))
    row[1].text_input('Buscar família ou detalhe', key='nav_guide_query',
                       placeholder='Ex.: single plate, emenda W, cantoneira…',
                       on_change=presentation_filter_changed, args=(state,))
    filters = st.columns(2)
    if valid_interface:
        filters[0].selectbox('1 · Onde é a ligação?', ['all', *interfaces],
                             format_func=lambda v: 'Todos' if v == 'all' else interfaces[v],
                             key='nav_guide_interface', on_change=interface_changed, args=(state,))
    if valid_interface and valid_model:
        filters[1].selectbox('2 · Modelo de ligação', ['all', *available_models(interface)],
                             format_func=lambda v: 'Todos os modelos' if v == 'all' else models[v],
                             key='nav_guide_model', on_change=model_changed, args=(state,))
    if state.get('nav_guide_model_cleared', False):
        st.caption('O filtro de modelo foi limpo para “Todos os modelos”, pois a nova interface não contém a categoria anterior.')
    results = _results(state)
    if not home and state.get('connection_family') not in {f.route_select_value for f in results}:
        st.info(OUTSIDE_NOTE)
    by_id = {f.id: f for f in results}
    selected = None
    if results and valid_interface and valid_model and valid_group:
        if state['nav_guide_candidate'] not in ('none', *by_id):
            state['nav_guide_candidate'] = 'none'
        st.selectbox('3 · Ligação para abrir', ['none', *by_id],
                     format_func=lambda v: 'Selecione uma família' if v == 'none' else route_label(by_id[v].route_select_value),
                     key='nav_guide_candidate')
        selected = by_id.get(state['nav_guide_candidate'])
        if selected:
            st.markdown('**Seleção preparada:** ' + route_label(selected.route_select_value))
            with st.popover('Escopo da seleção · consulta'):
                _render_scope(st, selected, assets[selected.id])
    else:
        st.warning(EMPTY_NOTE)
    already_open = selected is not None and selected.route_select_value == state.get('connection_family')
    actions = st.columns([1, 1, 2])
    actions[0].button('Ver ligação atual' if already_open else 'Abrir ligação selecionada', key='nav_guide_open',
                       disabled=selected is None, type='primary',
                       on_click=catalogue_open, args=(state,))
    actions[1].button('Limpar filtros', key='nav_guide_clear', on_click=clear_catalogue_filters, args=(state,))
    actions[2].caption(str(len(results)) + ' famílias · clique na foto ou em “Abrir ligação” para acessar o formulário abaixo. A lista acima apenas prepara uma escolha.')
    if not show_cards:
        return
    st.html(CARD_BORDER_CSS + (NAVY_CARD_CSS if state.get('nav_guide_navy') else ''))
    st.caption('Moldura verde indica rotina conferida no escopo descrito. Laranja indica validação pendente. '
               'A cor não aprova o projeto.')
    for start in range(0, len(results), 3):
        columns = st.columns(3)
        for col, family in zip(columns, results[start:start + 3]):
            asset = assets[family.id]
            with col.container(border=True, key=catalogue_card_key(family.id)):
                st.markdown('**' + asset['title'] + '**')
                st.caption(groups[asset['group']] + ' · exemplo ilustrativo')
                from .catalogue_image import render_image
                render_image(st, state, family, asset)
                st.caption(BASE_NOTES.get(family.id, 'Clique no desenho para abrir a ligação.'))
                active = family.route_select_value == state.get('connection_family')
                st.button('Ver ligação atual' if active else 'Abrir ligação',
                          key='nav_guide_card_' + family.id, type='primary',
                          on_click=open_catalogue_card, args=(state, family.id), width='stretch')
                with st.popover('Ver escopo e limites'):
                    _render_scope(st, family, asset)


def render(home=False):
    import streamlit as st
    from .visual_identity import render_header, render_project_heading
    from .guided_selection import render as render_sidebar_guide

    state = st.session_state
    defaults = {'nav_guide_catalog_enabled': True, 'nav_guide_catalog_expanded': True,
                'nav_guide_navy': True, 'nav_guide_group': 'all', 'nav_guide_query': '',
                'nav_guide_interface': 'all', 'nav_guide_model': 'all',
                'nav_guide_candidate': 'none', 'nav_guide_model_cleared': False}
    for key, value in defaults.items():
        state.setdefault(key, value)
    # Preserve presentation-only widgets while the optional catalogue is hidden.
    for key in defaults:
        state[key] = state[key]
    # Keep only this component's presentation keys while gallery cards are hidden.
    for family in FAMILIES:
        key = 'nav_guide_image_' + family.id
        if key in state:
            state[key] = state[key]
    if home:
        st.sidebar.toggle('Identidade LRO · marinho', key='nav_guide_navy')
        if state['nav_guide_navy']:
            render_header(st)
        st.title('Catálogo de ligações')
        st.caption('Escolha uma ligação para abrir o formulário de cálculo.')
        _filters_and_cards(st, state, home=True)
        return
    st.sidebar.toggle('Catálogo visual', key='nav_guide_catalog_enabled')
    st.sidebar.toggle('Identidade LRO · marinho', key='nav_guide_navy')
    st.sidebar.button('Voltar ao catálogo', key='nav_guide_back_catalogue',
                      on_click=show_catalogue, args=(state,))
    if state['nav_guide_navy']:
        render_header(st)
    if state['nav_guide_catalog_enabled']:
        with st.expander('Catálogo de ligações · encontrar e abrir uma família',
                         expanded=True, key='nav_guide_catalog_expanded', on_change='rerun') as catalogue:
            # Only illustration cards are lazy. Search widgets and the native form
            # still render to preserve their existing Streamlit state lifecycle.
            _filters_and_cards(st, state, show_cards=catalogue.open)
    else:
        render_sidebar_guide()
    if state['nav_guide_navy']:
        render_project_heading(st, route_label(state.get('connection_family', '')))
