"""Exercise the deployed loader and pinned end-plate V/N form, including exports."""
from io import BytesIO
from pathlib import Path
from docx import Document
from streamlit.testing.v1 import AppTest

APP=Path(__file__).resolve().parents[1]/'app.py'


def test_pinned_nv_keeps_full_depth_and_exports_both_axial_signs():
    app=AppTest.from_file(str(APP),default_timeout=60).run()
    assert not app.exception
    app.button(key='nav_guide_card_end_plate_pinned').click().run()
    assert not app.exception
    assert any('ATENDE ÀS VERIFICAÇÕES REALIZADAS' in s.value for s in app.success)
    assert any('EP-NV-R03' in s.value for s in app.caption)
    assert any('efeito alavanca' in s.value for s in app.caption)
    assert not any('ESCOPO INCOMPLETO' in s.value for s in app.warning)
    assert any('Maior índice de verificação'==m.label for m in app.metric)
    next(b for b in app.button if b.label=='Gerar memória Word').click().run()
    assert not app.exception
    assert len(Document(BytesIO(app.session_state['ep_report'][2])).tables)==2
    app.number_input(key='ep_N_kgf').set_value(-203.94).run()
    assert not app.exception
    assert any('usinadas' in s.value for s in app.info)
    assert not any(b.label=='Baixar memória Word' for b in app.get('download_button'))
    next(c for c in app.checkbox if c.label=='Memória detalhada').check().run()
    next(b for b in app.button if b.label=='Gerar memória Word').click().run()
    assert not app.exception
    doc=Document(BytesIO(app.session_state['ep_report'][2]))
    assert len(doc.tables)==2
    assert any('Distribuição e alavanca' in p.text for p in doc.paragraphs)
    assert any(b.label=='Baixar memória Word' for b in app.get('download_button'))
    app.number_input(key='ep_N_kgf').set_value(500000.).run()
    assert not app.exception
    assert any('NÃO ATENDE' in s.value for s in app.error)
    assert not next(b for b in app.button if b.label=='Gerar memória Word').disabled


def test_legacy_common_weld_import_can_be_edited_independently():
    app=AppTest.from_file(str(APP),default_timeout=60).run()
    assert not app.exception
    from lro.end_plate import EndPlate
    from lro.models import profiles,KGF
    p=profiles()
    c=EndPlate(p['VS 200 x 26'],p['HP 310 x 79,0 (H)'],support_steel='ASTM A572 Gr.50',
        bp=140.,gauge=80.,n=2,pitch=120.,overhang=10.,weld=6.,V=1350*KGF,N=4138*KGF)
    native=c.to_dict();assert 'flange_weld' not in native['connection']
    app.session_state['_end_plate_projects']={'pinned':native}
    app.button(key='nav_guide_card_end_plate_pinned').click().run()
    assert not app.exception
    assert app.number_input(key='ep_weld').value==6.
    assert app.number_input(key='ep_flange_weld').value==6.
    assert any('Filete alma–chapa' in e.value for e in app.error)
    app.number_input(key='ep_weld').set_value(4.).run()
    assert not app.exception
    assert app.number_input(key='ep_flange_weld').value==6.
    assert not app.error
    assert any('ATENDE ÀS VERIFICAÇÕES REALIZADAS' in s.value for s in app.success)
    next(b for b in app.button if b.label=='Gerar memória Word').click().run()
    assert not app.exception
    d=Document(BytesIO(app.session_state['ep_report'][2]))
    assert len(d.tables)==2
    assert 'mesas: w=6,00 mm' in ' '.join(cell.text for t in d.tables for row in t.rows for cell in row.cells)
    app.number_input(key='ep_flange_weld').set_value(5.).run()
    assert not app.exception
    assert app.number_input(key='ep_weld').value==4.
    assert not any(b.label=='Baixar memória Word' for b in app.get('download_button'))
    app.selectbox(key='connection_family').select('Catálogo').run()
    app.button(key='nav_guide_card_end_plate_pinned').click().run()
    assert not app.exception
    assert app.number_input(key='ep_weld').value==4.
    assert app.number_input(key='ep_flange_weld').value==5.


def test_inclination_note_components_execution_fields_and_persistence():
    app=AppTest.from_file(str(APP),default_timeout=60).run()
    app.button(key='nav_guide_card_end_plate_pinned').click().run()
    assert not app.exception
    assert app.number_input(key='ep_inclination').value==0.
    assert app.number_input(key='ep_V_kgf').label=='V perpendicular à barra (kgf)'
    assert any('Não decomponha antes' in i.value and 'já combinados e majorados' in i.value for i in app.info)
    assert not any(s.key=='ep_weld_process' for s in app.selectbox)
    app.number_input(key='ep_inclination').set_value(-45.).run()
    assert not app.exception
    assert any('Nch=' in c.value and 'Vch=' in c.value for c in app.caption)
    assert app.selectbox(key='ep_weld_process').value==''
    assert any('lado agudo' in w.value for w in app.warning)
    app.selectbox(key='ep_weld_process').select('SMAW')
    app.selectbox(key='ep_weld_position').select('F/H').run()
    assert not app.exception
    assert not any('Solda no lado agudo: selecione' in w.value for w in app.warning)
    next(b for b in app.button if b.label=='Gerar memória Word').click().run()
    assert not app.exception
    assert len(Document(BytesIO(app.session_state['ep_report'][2])).tables)==2
    app.number_input(key='ep_inclination').set_value(-30.).run()
    assert not app.exception
    assert not any(b.label=='Baixar memória Word' for b in app.get('download_button'))
    app.selectbox(key='connection_family').select('Catálogo').run()
    app.button(key='nav_guide_card_end_plate_pinned').click().run()
    assert not app.exception
    assert app.number_input(key='ep_inclination').value==-30.
    app.number_input(key='ep_inclination').set_value(45.).run()
    assert app.selectbox(key='ep_weld_process').value=='SMAW'
    assert app.selectbox(key='ep_weld_position').value=='F/H'
