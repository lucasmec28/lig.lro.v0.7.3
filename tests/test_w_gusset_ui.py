from pathlib import Path
from streamlit.testing.v1 import AppTest

APP=Path(__file__).resolve().parents[1]/'app.py'

def launch_example():
    app=AppTest.from_file(str(APP),default_timeout=60).run()
    assert not app.exception
    app.button(key='nav_guide_card_w_brace_gusset').click().run()
    assert not app.exception
    assert app.session_state['connection_family']=='Contraventamento W–gusset–coluna W'
    app.button(key='wwg_example').click().run()
    assert not app.exception,[e.message for e in app.exception]
    return app

def test_ui_calculates_and_exposes_both_word_versions():
    app=launch_example()
    assert app.checkbox(key='wwg_threads').value is True
    app.button(key='wwg_calculate').click().run()
    assert not app.exception,[e.message for e in app.exception]
    assert not app.error
    downloads=app.get('download_button')
    assert sorted(x.label for x in downloads)==['Baixar Word completo','Baixar Word resumido']
    assert any('pendente' in x.value.lower() for x in app.warning)
    app.checkbox(key='wwg_threads').uncheck().run()
    assert not app.get('download_button')
    assert any('alterados' in x.value for x in app.info)
    app.button(key='wwg_calculate').click().run()
    assert len(app.get('download_button'))==2

def test_grid_and_draft_survive_catalogue_navigation():
    app=launch_example()
    app.number_input(key='wwg_rows').set_value(4).run()
    app.number_input(key='wwg_columns').set_value(3).run()
    assert app.session_state['wwg_draft']['rows']==4
    assert app.session_state['wwg_draft']['columns']==3
    app.selectbox(key='connection_family').select('Catálogo').run()
    assert not app.exception
    assert not app.number_input
    app.button(key='nav_guide_card_w_brace_gusset').click().run()
    assert not app.exception,[e.message for e in app.exception]
    assert app.number_input(key='wwg_rows').value==4
    assert app.number_input(key='wwg_columns').value==3

def test_warning_does_not_hide_independent_results():
    app=launch_example()
    app.number_input(key='wwg_gauge').set_value(40.).run()
    app.button(key='wwg_calculate').click().run()
    assert not app.exception
    assert any('2,7' in w.value for w in app.warning)
    assert len(app.get('download_button'))==2
