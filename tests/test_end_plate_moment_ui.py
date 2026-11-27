from io import BytesIO
from pathlib import Path
from docx import Document
from streamlit.testing.v1 import AppTest

def test_all_moment_variants_export_two_tables_and_keep_editable_geometry():
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=60).run()
    assert not app.exception
    app.button(key='nav_guide_card_end_plate_moment').click().run()
    assert not app.exception
    from lro.end_plate import presets
    for name,c in presets().items():
        if c.kind!='moment':continue
        app.selectbox(key='ep_example').select(name)
        next(b for b in app.button if b.label=='Carregar exemplo').click().run()
        assert not app.exception
        assert any('Esforços N, V e M' in q.value for q in app.caption)
        assert any('já combinados e majorados' in q.value for q in app.info)
        assert not app.selectbox(key='ep_layout').disabled
        next(b for b in app.button if b.label=='Gerar memória Word').click().run()
        assert not app.exception
        d=Document(BytesIO(app.session_state['ep_report'][2]))
        assert len(d.tables)==2
        assert len(app.dataframe[0].value)<=9
