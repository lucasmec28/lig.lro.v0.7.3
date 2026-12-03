"""Entradas do cartão Tipo 2, equilíbrios independentes, arquivos e retrocompatibilidade."""
from io import BytesIO
import math
from pathlib import Path
from docx import Document
import pytest
from streamlit.testing.v1 import AppTest

APP=Path(__file__).resolve().parents[1]/'app.py'


def open_card():
    a=AppTest.from_file(str(APP),default_timeout=60).run()
    a.button(key='nav_guide_card_base_plate_pinned').click().run()
    assert not a.exception and not a.error
    return a


def test_tabulated_modes_and_independent_capacities():
    open_card()
    from lro.rotulada_analitica import DEFAULTS,calculate,governing
    c,r,g=calculate(DEFAULTS)
    assert g is None and r.geometry['case']=='C1'
    assert c.L==pytest.approx(466) and c.B==pytest.approx(200)
    assert r.geometry['sigma']==pytest.approx(150000/(466*200))
    c,r,g=calculate({**DEFAULTS,'axial':-100.})
    assert r.geometry['case']=='T1' and r.geometry['Ft_max']==pytest.approx(25000)
    assert r.geometry['t_required']==pytest.approx(math.sqrt(100000*(100-c.column.tw)/(min(c.column.d,100+1.75*(100-c.column.tw))*250/1.1)))
    assert g['demand']==pytest.approx(100000)
    assert g['resistance']==pytest.approx(138906.724,rel=1e-6)
    pull=next(x for x in r.checks if x.id=='p2_pullout')
    assert pull.demand==25000 and pull.resistance==pytest.approx(75088.,rel=.0001)
    c,r,g=calculate({**DEFAULTS,'path':'Atrito placa–graute','axial':-100.})
    assert governing(r).id=='p2_open_friction' and not governing(r).passed
    c,r,g=calculate({**DEFAULTS,'path':'Atrito placa–graute','shear':75.})
    assert governing(r).id=='bp_shear' and governing(r).ratio==pytest.approx(1.5)
    c,r,g=calculate({**DEFAULTS,'path':'Atrito placa–graute','shear':0.,'axial':0.})
    assert governing(r) is None
    with pytest.raises(ValueError):calculate({**DEFAULTS,'hef':945.})


def test_packaged_controls_reports_and_existing_native_form():
    a=open_card()
    from lro.rotulada_analitica_ui import reports
    a.number_input(key='p2a_axial').set_value(-100.).run()
    assert not a.exception and not a.error
    data=a.session_state['p2a_entradas']
    assert data['axial']==-100
    (short_doc,short_pdf),(full_doc,full_pdf)=reports(data)
    assert short_pdf.startswith(b'%PDF-') and full_pdf.startswith(b'%PDF-')
    d=Document(BytesIO(short_doc))
    assert len(d.tables)==2 and len(d.inline_shapes)==1
    assert '-100' in d.tables[0].cell(3,1).text
    assert len(Document(BytesIO(full_doc))._element.xpath('.//m:oMath'))>=12
    assert len(a.get('download_button'))==6
    a.number_input(key='p2a_hef').set_value(2000.).run()
    assert a.error and not a.get('download_button')
    a.number_input(key='p2a_hef').set_value(300.).run()
    a.radio(key='tipo2_modo').set_value('Opções avançadas e projetos anteriores').run()
    assert not a.exception and a.file_uploader(key='pp_upload')
    a.radio(key='tipo2_modo').set_value('Cálculo analítico · Tipo 2').run()
    assert not a.exception and a.number_input(key='p2a_axial').value==-100.
