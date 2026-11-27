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
    assert any('EP-NV-R01' in s.value for s in app.caption)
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
