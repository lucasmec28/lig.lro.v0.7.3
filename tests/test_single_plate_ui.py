"""Packaged Streamlit regression: calculation, draft state and Word exports."""
from pathlib import Path
from streamlit.testing.v1 import AppTest

APP=Path(__file__).resolve().parents[1]/'app.py'


def test_reported_case_is_exportable_and_mounting_clearance_is_not_collision():
    app=AppTest.from_file(str(APP),default_timeout=60).run()
    assert not app.exception
    # Use models loaded by the real package loader, not a second lro checkout.
    from lro.models import Connection,profiles,KGF
    p=profiles()['W 200 x 15,0']
    c=Connection(beam=p,support=p,kind='beam_web',n=2,pitch=70.,edge_v=35.,
        edge_h=35.,a=92.,gap=57.,tp=6.35,weld=4.,plate_top=30.,V=1300*KGF,
        N=2700*KGF,plate_shape='between_flanges',root_width=47.,corner_clip=15.,
        flange_weld=4.,clearance=10.)
    app.session_state['_single_plate_project']=c.to_dict()
    app.button(key='nav_guide_card_single_plate').click().run()
    assert not app.exception
    assert app.number_input(key='gap').value==57.
    assert len([w for w in app.warning if 'comprimento útil de 32.00' in w.value])==2
    assert len([w for w in app.warning if 'Folga de montagem' in w.value])==2
    assert not any('GEOMETRIA INVÁLIDA' in e.value for e in app.error)
    assert any('NÃO ATENDE' in e.value for e in app.error)
    assert any('Contato e rasgamento da alma' in c.value for c in app.caption)
    assert any('wcalc mm' in frame.value.columns for frame in app.dataframe)
    button=next(b for b in app.button if b.label=='Gerar memória Word')
    assert not button.disabled
    button.click().run()
    assert not app.exception
    assert any(b.label=='Baixar memória .docx' for b in app.get('download_button'))
    next(c for c in app.checkbox if c.label=='Memória detalhada').check().run()
    next(b for b in app.button if b.label=='Gerar memória Word').click().run()
    assert not app.exception
    assert any(b.label=='Baixar memória .docx' for b in app.get('download_button'))
    app.number_input(key='clearance').set_value(9.).run()
    assert not app.exception
    assert not any('Folga de montagem' in w.value for w in app.warning)
    assert not any(b.label=='Baixar memória .docx' for b in app.get('download_button'))
    app.number_input(key='gap').set_value(40.).run()
    assert not app.exception
    assert len([w for w in app.warning if 'Sobreposição física com a mesa' in w.value])==2
