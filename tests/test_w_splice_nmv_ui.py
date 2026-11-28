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
