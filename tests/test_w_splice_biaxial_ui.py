from pathlib import Path
from streamlit.testing.v1 import AppTest
import pytest

ROOT=Path(__file__).resolve().parents[1]


def test_five_actions_recompute_and_signed_inputs_survive_reruns():
    a=AppTest.from_file(str(ROOT/'preview_w_splice.py'),default_timeout=30).run()
    assert not a.exception
    a.number_input(key='wsbi_M_weak').set_value(-1234.567).run()
    a.number_input(key='wsbi_V_flange').set_value(777.123).run()
    assert not a.exception
    c=a.session_state['wsbi_project_object']
    assert c.M_weak==pytest.approx(-1234.567*9.80665*1000)
    assert c.V_flange==pytest.approx(777.123*9.80665)
    a.run()
    assert a.session_state['wsbi_project_object']==c
    assert a.session_state['wsbi_result']['cases'][0]['case']['M_weak']==c.M_weak


def test_inner_toggle_and_automatic_lengths_are_live():
    a=AppTest.from_file(str(ROOT/'preview_w_splice.py'),default_timeout=30).run()
    a.checkbox(key='wsbi_include_inner_flange_plates').set_value(False).run()
    assert not a.exception
    assert a.session_state['wsbi_project_object'].include_inner_flange_plates is False
    a.number_input(key='wsbi_flange_rows').set_value(5).run()
    assert not a.exception
    c=a.session_state['wsbi_project_object'];r=a.session_state['wsbi_result']
    assert r['geometry']['flange_length_mm']==pytest.approx(c.gap+2*(c.flange_member_end+4*c.flange_pitch+c.flange_cover_end))
    assert len(r['cases'][0]['flanges']['top']['distribution']['pieces'])==1
    a.checkbox(key='wsbi_include_inner_flange_plates').set_value(True).run()
    assert not a.exception
    assert len(a.session_state['wsbi_result']['cases'][0]['flanges']['top']['distribution']['pieces'])==3
