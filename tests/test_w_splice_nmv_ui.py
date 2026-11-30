from pathlib import Path
import pytest
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1]


def launch():
    a=AppTest.from_file(str(ROOT/'preview_w_splice_nmv.py'),default_timeout=30).run()
    assert not a.exception
    return a


def test_three_signed_actions_and_live_geometry_keep_exact_inputs():
    a=launch()
    assert not any('fraco' in n.label or 'paralelo' in n.label for n in a.number_input)
    a.number_input(key='wsnmv_N').set_value(-12345.678).run()
    a.number_input(key='wsnmv_M').set_value(-2345.123).run()
    a.number_input(key='wsnmv_V').set_value(4567.891).run()
    c=a.session_state['wsnmv_project_object'];a.run()
    assert a.session_state['wsnmv_project_object']==c
    assert c.N==pytest.approx(-12345.678*9.80665)
    assert c.M==pytest.approx(-2345.123*9806.65)
    a.number_input(key='wsnmv_flange_rows').set_value(5).run()
    assert not a.exception
    assert a.session_state['wsnmv_result']['geometry']['flange_length_mm']==650.


def test_inner_toggle_automatic_width_and_document_invalidation():
    a=launch()
    a.number_input(key='wsnmv_flange_outer_width').set_value(230.).run()
    assert a.session_state['wsnmv_project_object'].flange_inner_width==115.
    a.toggle(key='wsnmv_include_inner_flange_plates').set_value(False).run()
    assert not a.exception
    assert a.session_state['wsnmv_result']['bolts']['flange_shear_planes']==1
    a.button(key='_wsnmv_summary').click().run()
    old=a.session_state['_wsnmv_doc_summary'][0]
    a.number_input(key='wsnmv_V').set_value(1000.).run()
    assert a.session_state['wsnmv_result']['input_digest']!=old
    assert any('Prepare novamente' in v.value for v in a.caption)
    a.toggle(key='wsnmv_include_inner_flange_plates').set_value(True).run()
    assert not a.exception
    assert a.session_state['wsnmv_result']['bolts']['flange_shear_planes']==2


def test_web_counts_and_user_example_are_editable_and_invalidate_exports():
    a=launch()
    a.selectbox(key='_wsnmv_example').select('W 200 × 52 · convencional · JSON do usuário')
    a.button(key='_wsnmv_load_example').click().run()
    assert not a.exception
    # A server-side default alone does not reset keyed widgets in the browser.
    # Streamlit must send the explicit value update for every loaded field.
    c=a.session_state['wsnmv_project_object']
    assert a.selectbox(key='wsnmv_profile').value=='W 200 x 52,0 (H)'
    assert a.selectbox(key='wsnmv_profile').proto.set_value
    assert a.text_input(key='wsnmv_project').value==c.project
    assert a.text_input(key='wsnmv_project').proto.set_value
    assert not a.toggle(key='wsnmv_include_inner_flange_plates').value
    assert a.toggle(key='wsnmv_include_inner_flange_plates').proto.set_value
    assert a.number_input(key='wsnmv_web_rows').value==2
    assert a.number_input(key='wsnmv_web_levels').value==2
    assert a.session_state['wsnmv_result']['status']=='LOCAL_CHECKS_PASS_WITHIN_SCOPE'
    assert not any('Recomendação da NBR' in s.label for s in a.selectbox)
    assert a.number_input(key='wsnmv_N').value==pytest.approx(-52000.)
    assert a.number_input(key='wsnmv_M').value==pytest.approx(200.)
    assert a.number_input(key='wsnmv_V').value==pytest.approx(200.)
    a.button(key='_wsnmv_summary').click().run()
    old=a.session_state['_wsnmv_doc_summary'][0]
    a.number_input(key='wsnmv_web_rows').set_value(3).run()
    assert not a.exception
    r=a.session_state['wsnmv_result']
    assert r['input_digest']!=old
    assert r['geometry']['web_length_mm']==470.
    assert r['bolts']['total_bolts']==36
    assert len(r['load_model']['web_groups'][0]['bolts'])==6
    a.number_input(key='wsnmv_web_levels').set_value(3).run()
    assert not a.exception
    assert len(a.session_state['wsnmv_result']['geometry']['web_y_mm'])==3
    assert a.session_state['wsnmv_project_object'].web_levels==3
    # Returning to the example resets widgets and restores its tested result.
    a.button(key='_wsnmv_load_example').click().run()
    assert a.number_input(key='wsnmv_web_rows').value==2
    assert a.number_input(key='wsnmv_web_levels').value==2
    assert a.session_state['wsnmv_result']['status']=='LOCAL_CHECKS_PASS_WITHIN_SCOPE'


def test_commercial_bolt_controls_recalculate_holes_and_round_trip_legacy():
    a=launch()
    assert a.selectbox(key='wsnmv_db').value==19.05
    assert a.number_input(key='wsnmv_hole_diameter').value==20.6375
    assert all('"' in opt for opt in a.selectbox(key='wsnmv_db').options)
    a.selectbox(key='wsnmv_db').set_value(25.4).run()
    assert not a.exception
    assert a.number_input(key='wsnmv_hole_diameter').value==28.575
    assert a.session_state['wsnmv_result']['geometry']['dn']==30.575
    a.number_input(key='wsnmv_hole_diameter').set_value(27.).run()
    assert a.session_state['wsnmv_result']['geometry']['dh']==27.
    assert a.session_state['wsnmv_result']['geometry']['dn']==30.575
