"""Exercise the packaged app, including the overlay that runs in Streamlit Cloud."""
import ast
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent
APP = ROOT / 'app.py'


def launch():
    app = AppTest.from_file(str(APP), default_timeout=45).run()
    assert not app.exception, [e.message for e in app.exception]
    assert not app.error, [e.value for e in app.error]
    return app


def assert_home(app):
    assert not app.exception, [e.message for e in app.exception]
    assert app.session_state['connection_family'] == 'Catálogo'
    assert 'Catálogo de ligações' in [t.value for t in app.title]
    assert not app.number_input
    assert not any('Calcular' in b.label for b in app.button)
    assert any((b.key or '').startswith('nav_guide_card_') for b in app.button)


def test_packaged_files_match_loader():
    constants = {}
    for node in ast.parse(APP.read_text()).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            constants[node.targets[0].id] = node.value.value
    for prefix in ('BUNDLE', 'ADDON'):
        archive = ROOT / constants[prefix + '_NAME']
        assert sha256(archive.read_bytes()).hexdigest() == constants[prefix + '_SHA256']
        with ZipFile(archive) as z:
            assert z.testzip() is None
    with ZipFile(ROOT / constants['ADDON_NAME']) as z:
        assert 'lro/catalogue_ui.py' in z.namelist()


def test_fresh_session_and_filter_reruns_stay_in_catalogue():
    app = launch()
    assert_home(app)
    app.text_input(key='nav_guide_query').set_value('single plate').run()
    assert_home(app)
    assert [b.key for b in app.button if (b.key or '').startswith('nav_guide_card_')] == ['nav_guide_card_single_plate']
    # A catalogue has no active connection to report as outside the filter.
    from lro.guided_selection import OUTSIDE_NOTE
    assert OUTSIDE_NOTE not in [i.value for i in app.info]


def test_card_opens_native_form_and_field_rerun_keeps_selection():
    app = launch()
    app.button(key='nav_guide_card_single_plate').click().run()
    assert not app.exception
    assert app.session_state['connection_family'] == 'Single plate'
    app.number_input(key='V_kgf').set_value(900.0).run()
    assert not app.exception
    assert app.session_state['connection_family'] == 'Single plate'
    assert app.number_input(key='V_kgf').value == 900.0
    # Existing optional-gallery navigation retains the mounted calculation form.
    app.button(key='nav_guide_back_catalogue').click().run()
    assert app.session_state['nav_guide_catalog_expanded']
    assert app.number_input(key='V_kgf').value == 900.0


def test_prepared_selection_does_not_open_until_explicit_click():
    app = launch()
    app.selectbox(key='nav_guide_candidate').select('single_plate').run()
    assert_home(app)
    app.button(key='nav_guide_open').click().run()
    assert not app.exception
    assert app.session_state['connection_family'] == 'Single plate'
    assert app.number_input(key='V_kgf')


@pytest.mark.parametrize('route', [
    'Base nervurada · N + M · revisão',
    'Base nervurada · N + M + V · direta · revisão',
    'Viga sobre coluna · DG39 4E · candidata',
])
def test_special_routes_remain_accessible_and_menu_returns_home(route):
    app = launch()
    app.selectbox(key='connection_family').select(route).run()
    assert not app.exception, [e.message for e in app.exception]
    assert app.session_state['connection_family'] == route
    assert 'Catálogo de ligações' not in [t.value for t in app.title]
    assert app.text_input or app.number_input
    if 'DG39' in route:
        app.text_input(key='dg39_N').set_value('321').run()
    app.selectbox(key='connection_family').select('Catálogo').run()
    assert_home(app)
    if 'DG39' in route:
        app.selectbox(key='connection_family').select(route).run()
        assert app.text_input(key='dg39_N').value == '321'


def test_fixed_base_rib_weld_leg_survives_navigation_and_reaches_word():
    from io import BytesIO
    from docx import Document
    app = launch()
    from lro.base_plate import BasePlate
    app.button(key='nav_guide_card_base_plate_fixed').click().run()
    layout = 'bp_stiffener_detail'
    field = 'bp_rib_fillet_leg'
    app.selectbox(key=layout).set_value('both').run()
    assert app.number_input(key=field).value is None
    app.number_input(key=field).set_value(8.).run()
    assert not app.exception
    saved = app.session_state['_base_plate_project']
    assert BasePlate.from_dict(saved).rib_fillet_leg == 8.
    app.selectbox(key=layout).set_value('none').run()
    assert field not in {e.key for e in app.number_input}
    app.selectbox(key=layout).set_value('both').run()
    assert app.number_input(key=field).value == 8.
    for version in ('Resumida · duas tabelas', 'Completa · cálculo e desenhos'):
        app.radio(key='bp_report_variant').set_value(version).run()
        next(b for b in app.button if b.label=='Gerar memória da placa de base').click().run()
        assert not app.exception
        doc = Document(BytesIO(app.session_state['bp_report'][2]))
        words = ' '.join(c.text for t in doc.tables for row in t.rows for c in row.cells)
        assert 'Dois filetes contínuos' in words and 'z=8' in words and 'a=5.66' in words
    app.number_input(key=field).set_value(4.).run()
    assert 'bp_report' not in app.session_state
