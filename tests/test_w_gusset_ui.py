from pathlib import Path
from streamlit.testing.v1 import AppTest

APP=Path(__file__).resolve().parents[1]/'app.py'

def word_downloads(app):
    return [x for x in app.get('download_button') if x.label.startswith('Baixar Word')]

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
    # The illustrative thin-web section fails local compression with auto K=2;
    # this is an engineering result, not an interface failure or export block.
    assert any('NÃO ATENDE' in x.value.upper() for x in app.error)
    assert any(x.label=='Diagonal recortada' and x.value=='1,340' for x in app.metric)
    downloads=word_downloads(app)
    assert sorted(x.label for x in downloads)==['Baixar Word completo','Baixar Word resumido']
    assert any('pendente' in x.value.lower() for x in app.error)
    app.checkbox(key='wwg_threads').uncheck().run()
    assert not word_downloads(app)
    assert sorted(x.label for x in app.get('download_button'))==['Baixar desenho cotado SVG','Salvar projeto JSON']
    assert any('alterados' in x.value for x in app.info)
    app.button(key='wwg_calculate').click().run()
    assert len(word_downloads(app))==2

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
    assert len(word_downloads(app))==2

def test_k_l_auto_measurement_recalculation_and_draft_persistence():
    app=launch_example()
    assert app.selectbox(key='wwg_stability_mode').value=='auto'
    assert any(m.label=='L local do recorte' and m.value=='220,00 mm' for m in app.metric)
    assert any(m.label=='K do recorte' and m.value=='2,00' for m in app.metric)
    assert any(m.label=='Le local do recorte' and m.value=='440,00 mm' for m in app.metric)
    assert not any(x.key in ('wwg_Le_brace','wwg_K_brace','wwg_L_brace') for x in app.number_input)
    app.selectbox(key='wwg_stability_mode').select('direct').run()
    app.number_input(key='wwg_Le_brace').set_value(125.).run()
    app.selectbox(key='wwg_stability_mode').select('k_l').run()
    app.selectbox(key='wwg_gusset_stability_mode').select('k_l').run()
    app.selectbox(key='wwg_L_brace_source').select('cope').run()
    app.selectbox(key='wwg_L_gusset_source').select('axis_to_first').run()
    app.number_input(key='wwg_K_brace').set_value(1.2)
    app.number_input(key='wwg_K_gusset').set_value(2.)
    app.text_input(key='wwg_stability_source').set_value('Teste da interface: fatores explícitos do modelo')
    app.button(key='wwg_calculate').click().run()
    assert not app.exception,[e.message for e in app.exception]
    assert any(m.label=='Le local do recorte' and m.value=='264,00 mm' for m in app.metric)
    assert len(word_downloads(app))==2
    app.number_input(key='wwg_rows').set_value(4).run()
    assert any(m.label=='Le local do recorte' and m.value=='342,00 mm' for m in app.metric)
    assert not word_downloads(app)
    app.selectbox(key='connection_family').select('Catálogo').run()
    app.button(key='nav_guide_card_w_brace_gusset').click().run()
    assert not app.exception,[e.message for e in app.exception]
    assert app.selectbox(key='wwg_stability_mode').value=='k_l'
    assert app.number_input(key='wwg_K_brace').value==1.2
    assert app.selectbox(key='wwg_L_brace_source').value=='cope'
    app.selectbox(key='wwg_stability_mode').select('auto').run()
    assert any(m.label=='Le local do recorte' and m.value=='570,00 mm' for m in app.metric)
    app.selectbox(key='wwg_stability_mode').select('direct').run()
    assert app.number_input(key='wwg_Le_brace').value==125.


def test_json_import_restores_hidden_fields_and_invalidates_old_results():
    app=launch_example()
    from lro.w_brace_gusset import Case,demo,project_json
    from dataclasses import replace,asdict
    # Exercise the real import callback before rendering the actual form.
    harness=AppTest.from_string("""
import streamlit as st
from io import BytesIO
from lro.w_brace_gusset_ui import render,import_project
from lro.w_brace_gusset import demo,project_json
def upload_test():
    import_project(st.session_state,BytesIO(st.session_state['_test_json']))
st.button('Upload fixture',on_click=upload_test,key='test_upload')
render()
""",default_timeout=60)
    c=replace(demo(),project='JSON fixture',tension_N=12345.678901234567,compression_N=0.,
        columns=1,gauge=93.,Le_brace=240.,Le_gusset=500.,stability_mode='k_l',gusset_stability_mode='k_l',
        L_brace_source='cope',L_gusset_source='axis_to_first',K_brace=1.2,K_gusset=1.4,
        threads=False,drilled=True,pretensioned=True,stability_source='Fixture de importação')
    harness.session_state['_test_json']=project_json(c).encode()
    harness.run();harness.button(key='test_upload').click().run()
    assert not harness.exception,[e.message for e in harness.exception]
    assert harness.session_state['wwg_draft']==asdict(c)
    assert harness.number_input(key='wwg_display_tension_N').value==c.tension_N/1000
    assert not word_downloads(harness)
    assert any(b.label=='Salvar projeto JSON' for b in harness.get('download_button'))
    harness.button(key='wwg_calculate').click().run()
    assert len(word_downloads(harness))==2
    harness.session_state['_test_json']=b'{bad json'
    harness.button(key='test_upload').click().run()
    assert not harness.exception
    assert harness.session_state['wwg_draft']==asdict(c)
    assert len(word_downloads(harness))==2
    harness.session_state['_test_json']=project_json(replace(c,compression_N=12345.)).encode()
    harness.button(key='test_upload').click().run()
    assert not harness.exception,[e.message for e in harness.exception]
    assert not word_downloads(harness)
    assert harness.selectbox(key='wwg_L_gusset_source').value=='axis_to_first'
    assert harness.number_input(key='wwg_K_gusset').value==1.4
    harness.selectbox(key='wwg_gusset_stability_mode').select('auto').run()
    assert not harness.exception
    assert any(m.label=='K do gusset' and m.value=='1,20' for m in harness.metric)
    assert any('Não é a altura vertical' in i.value for i in harness.info)
    harness.number_input(key='wwg_display_tension_N').set_value(20.).run()
    assert harness.session_state['wwg_draft']['tension_N']==20000.
