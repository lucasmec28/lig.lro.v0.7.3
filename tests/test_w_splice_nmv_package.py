"""Packaged catalogue integration, isolated from direct module-import tests."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]


def test_one_bolted_splice_card_and_route_with_three_actions():
    a=AppTest.from_file(str(ROOT/'app.py'),default_timeout=45).run()
    assert not a.exception and not a.error
    a.text_input(key='nav_guide_query').set_value('emenda').run()
    cards=[b.key for b in a.button if (b.key or '').startswith('nav_guide_card_')]
    assert 'nav_guide_card_w_splice_conventional' in cards
    assert 'nav_guide_card_w_splice_m004' not in cards
    a.button(key='nav_guide_card_w_splice_conventional').click().run()
    assert not a.exception
    assert a.number_input(key='wsnmv_N') and a.number_input(key='wsnmv_M') and a.number_input(key='wsnmv_V')
    assert a.number_input(key='wsnmv_web_rows') and a.number_input(key='wsnmv_web_levels')
    a.selectbox(key='_wsnmv_example').select('W 200 × 52 · convencional · JSON do usuário')
    a.button(key='_wsnmv_load_example').click().run()
    assert not a.exception
    assert a.selectbox(key='wsnmv_profile').value=='W 200 x 52,0 (H)'
    assert a.selectbox(key='wsnmv_profile').proto.set_value
    assert not a.toggle(key='wsnmv_include_inner_flange_plates').value
    assert a.toggle(key='wsnmv_include_inner_flange_plates').proto.set_value
    assert a.session_state['wsnmv_result']['status']=='LOCAL_CHECKS_PASS_WITHIN_SCOPE'
    a.number_input(key='wsnmv_N').set_value(-1234.567).run()
    c=a.session_state['wsnmv_project_object']
    assert c.profile.name=='W 200 x 52,0 (H)' and not c.include_inner_flange_plates
    a.selectbox(key='connection_family').select('Catálogo').run()
    assert not a.exception
    a.selectbox(key='connection_family').select('Emenda W · talas parafusadas · N/M/V').run()
    assert not a.exception and a.session_state['wsnmv_project_object']==c
