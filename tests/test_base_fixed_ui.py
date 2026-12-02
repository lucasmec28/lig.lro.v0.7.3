"""State and document regressions for the fixed-base review screen."""
from pathlib import Path
from streamlit.testing.v1 import AppTest
from io import BytesIO
from docx import Document

ROOT=Path(__file__).resolve().parents[1]

def launch():
    app=AppTest.from_file(str(ROOT/'preview_base_fixed.py'),default_timeout=45).run()
    assert not app.exception
    return app


def test_anchor_count_and_hidden_rib_values_survive_view_changes():
    a=launch()
    a.selectbox(key='bp_external_anchor_count').set_value(8).run()
    a.selectbox(key='bp_stiffener_detail').set_value('both').run()
    assert not a.exception
    a.number_input(key='bp_flange_stiffener_height').set_value(130.).run()
    a.number_input(key='bp_flange_stiffener_t').set_value(19.05).run()
    a.selectbox(key='bp_stiffener_detail').set_value('none').run()
    a.selectbox(key='bp_stiffener_detail').set_value('both').run()
    assert not a.exception
    c=a.session_state['_base_plate_project']['connection']
    assert c['external_anchor_count']==8
    assert c['flange_stiffener_height']==130. and c['flange_stiffener_t']==19.05
    assert any('Cada linha contém 4 chumbadores' in item.value for item in a.markdown)
    assert not any('Cada linha contém dois chumbadores' in item.value for item in a.markdown)


def test_signed_actions_preserved_and_word_is_invalidated_after_input_change():
    a=launch()
    for key,value in [('bp_N_kgf',-1500.123),('bp_M_kgfm',1250.456),('bp_V_kgf',-800.789)]:
        a.number_input(key=key).set_value(value).run()
    c=a.session_state['_base_plate_project']
    a.run()
    assert a.session_state['_base_plate_project']==c
    next(b for b in a.button if b.label=='Gerar memória da placa de base').click().run()
    assert not a.exception
    report=a.session_state['bp_report'][2]
    assert len(Document(BytesIO(report)).tables)==2
    a.number_input(key='bp_M_kgfm').set_value(-1250.456).run()
    assert not a.exception and 'bp_report' not in a.session_state


def test_shear_path_toggle_keeps_each_geometry_and_actual_grout():
    a=launch()
    a.number_input(key='bp_grout_t').set_value(52.).run()
    a.selectbox(key='bp_shear_mechanism').set_value('friction').run()
    a.selectbox(key='bp_shear_mechanism').set_value('anchors').run()
    assert not a.exception
    c=a.session_state['_base_plate_project']['connection']
    assert c['grout_t']==52. and c['anchor_washer_side']==50.


def test_drawing_panel_governing_reference_and_washer_clearance_follow_inputs():
    a=launch()
    a.selectbox(key='bp_stiffener_detail').set_value('both').run()
    a.number_input(key='bp_rib_fillet_leg').set_value(6.).run()
    assert not a.exception
    captions = [item.value for item in a.caption]
    assert any('Maior índice de referência' in item for item in captions)
    assert any('Menor folga em planta entre nervura com filetes e arruela' in item for item in captions)
    a.selectbox(key='bp_stiffener_detail').set_value('none').run()
    assert not a.exception
    captions = [item.value for item in a.caption]
    assert any('Maior índice das verificações calculadas' in item for item in captions)
    assert not any('Menor folga em planta entre nervura com filetes e arruela' in item for item in captions)


def test_exported_screen_project_preserves_weld_leg_and_signed_loads_in_cfe():
    import json
    from tools.base_cfe.current import from_app_export

    project = json.loads((ROOT/'examples/base_W_CJP_montagem_R07.json').read_text())['input']['base']
    project['connection'].update(a1=25.,a2=60.,anchor_washer_side=35.,rib_fillet_leg=6.)
    supplement = json.loads((ROOT/'examples/base_W_complemento_MEF.json').read_text())
    a = AppTest.from_file(str(ROOT/'preview_base_fixed.py'),default_timeout=45)
    a.session_state['_base_plate_project'] = project
    a.run()
    a.number_input(key='bp_rib_fillet_leg').set_value(5.).run()
    a.number_input(key='bp_M_kgfm').set_value(-300.).run()
    assert not a.exception
    saved = a.session_state['_base_plate_project']
    local, hardware = from_app_export(saved,supplement)
    assert local.rib_fillet_leg == 5. and local.M == saved['connection']['M'] < 0.
    assert (local.L,local.B) == (local.base.L,local.base.B)
    assert local.anchor_coordinates == local.base.anchor_coordinates
    assert hardware.plate_hole == saved['connection']['direct_shear']['hole_diameter']
    assert any('Maior índice de referência' in text.value for text in a.caption)


def test_stiffener_strength_inputs_follow_project_and_report():
    a = launch()
    a.selectbox(key='bp_stiffener_detail').set_value('both').run()
    a.selectbox(key='bp_rib_steel').set_value('ASTM A36').run()
    a.number_input(key='bp_rib_weld_fu').set_value(485.).run()
    a.selectbox(key='bp_cw_column_steel').set_value('ASTM A572 Gr.50').run()
    assert not a.exception
    project = a.session_state['_base_plate_project']
    data = project['connection']
    assert data['rib_steel'] == 'ASTM A36' and data['rib_weld_fu'] == 485.
    assert data['column_weld']['column_steel'] == 'ASTM A572 Gr.50'
    next(b for b in a.button if b.label=='Gerar memória da placa de base').click().run()
    assert not a.exception
    report = Document(BytesIO(a.session_state['bp_report'][2]))
    content = '\n'.join(cell.text for table in report.tables for row in table.rows for cell in row.cells)
    assert 'Aço dos enrijecedores' in content and '485' in content


def test_numeric_result_on_screen_is_removed_when_design_load_changes():
    import json
    from base_plate_overlay.lro.base_mef_result import SCHEMA, project_digest

    a = launch()
    a.selectbox(key='bp_stiffener_detail').set_value('both').run()
    if not any(e.key=='bp_mef_result' for e in a.file_uploader):
        project=json.loads((ROOT/'examples/base_W_CJP_montagem_R07.json').read_text())['input']['base']
        a=AppTest.from_file(str(ROOT/'preview_base_fixed.py'),default_timeout=45)
        a.session_state['_base_plate_project']=project
        a.run()
    data=a.session_state['_base_plate_project']
    packet=dict(schema=SCHEMA,qualified_for_design=False,project_sha256=project_digest(data),
                model_sha256='1'*64,input_sha256='2'*64,frd_sha256='3'*64,
                rows=[['A4','Tração da haste',0.069,'kN']],assembly=[['Placa','Espessura',25.,'mm']])
    a.file_uploader(key='bp_mef_result').set_value(('resultado.json',json.dumps(packet).encode(),'application/json')).run()
    assert not a.exception
    assert any('Campo de deslocamentos SHA-256' in v.value for v in a.caption)
    a.number_input(key='bp_M_kgfm').set_value(51.).run()
    assert any('diferem do projeto' in w.value for w in a.warning)
    assert not any('Campo de deslocamentos SHA-256' in v.value for v in a.caption)


def test_actual_solved_external_project_and_result_upload():
    import json

    path = ROOT / 'examples/base_W_resultado_R11.json'
    result = json.loads(path.read_bytes())
    project = json.loads((ROOT / 'examples/base_W_tela_R11.json').read_bytes())
    a = AppTest.from_file(str(ROOT/'preview_base_fixed.py'), default_timeout=45)
    a.session_state['_base_plate_project'] = project
    a.run()
    a.file_uploader(key='bp_mef_result').set_value(('resultado.json', path.read_bytes(), 'application/json')).run()
    assert not a.exception
    assert any(result['frd_sha256'] in v.value for v in a.caption)
    assert any('Grout' in frame.value['Componente'].values for frame in a.dataframe if 'Componente' in frame.value)
    a.number_input(key='bp_M_kgfm').set_value(-30.).run()
    assert any('diferem do projeto' in w.value for w in a.warning)
    assert not any(result['frd_sha256'] in v.value for v in a.caption)


def test_layout_editor_draws_actual_internal_and_mixed_anchor_rows():
    app = launch()
    app.radio(key='bp_review_type').set_value('Montagem MEF por gabarito').run()
    app.button[0].click().run()
    assert not app.exception
    coords = next(t.value for t in app.dataframe if 'Haste' in t.value)
    assert len(coords) == 6 and list(coords['x (mm)']).count(0) == 2
    import json
    solved = (ROOT/'examples/base_W_resultado_misto_R11.json').read_bytes()
    app.file_uploader(key='mef_layout_result').set_value(('misto.json',solved,'application/json')).run()
    assert not app.exception
    digest = json.loads(solved)['frd_sha256']
    assert any(digest in c.value for c in app.caption)
    selector = next(s for s in app.selectbox if s.label=='Posição dos chumbadores')
    selector.set_value('internal').run()
    assert not app.exception
    coords = next(t.value for t in app.dataframe if 'Haste' in t.value)
    assert list(coords['Haste']) == ['A1','A2'] and set(coords['x (mm)']) == {0}
    assert not any('Chumbadores por linha externa' == s.label for s in app.selectbox)
    assert not any(digest in c.value for c in app.caption)
    assert any('diferem do projeto' in w.value for w in app.warning)
