"""Regressões do formulário publicado e do conteúdo dos arquivos por combinação."""
from io import BytesIO
from pathlib import Path

from docx import Document
from streamlit.testing.v1 import AppTest


def test_new_card_calculates_and_retains_project_separately_from_old_card():
    root=Path(__file__).resolve().parents[1]
    app=AppTest.from_file(str(root/"app.py"),default_timeout=60).run()
    assert app.button(key="nav_guide_card_base_plate_fixed")
    app.button(key="nav_guide_card_base_plate_w_analytical").click().run()
    assert not app.error and not app.exception
    from lro.base_analitica import calculate, checks
    from lro.base_analitica_ui import _reports
    data=app.session_state["baw_project_record"]
    case=calculate(data)
    assert abs(case["r"]["contact"]["gap"]-6.975)<1e-7
    assert all(abs(row["V"]-10)<1e-6 for row in case["r"]["rods"])
    assert abs(max(row[-1] for row in checks(case))-.97346)<.0001
    app.number_input(key="baw_Mx").set_value(-28.).run()
    assert not app.error and not app.exception
    changed=dict(app.session_state["baw_project_record"])
    assert calculate(changed)["r"]["rods"] != case["r"]["rods"]
    exports=_reports(changed)
    for i,(doc,pdf) in enumerate(exports):
        document=Document(BytesIO(doc))
        assert len(document.tables)==2 if i==0 else len(document.tables)>2
        assert len(document.inline_shapes)==1 and pdf.startswith(b"%PDF-")
        assert "−28,00" in document.tables[0].cell(1,1).text.replace("-","−")
    assert len(app.get("download_button"))==5
    app.number_input(key="baw_hef").set_value(2000.).run()
    assert app.error and not app.get("download_button") and not app.exception
    app.number_input(key="baw_hef").set_value(350.).run()
    assert not app.error and not app.exception
    app.selectbox(key="connection_family").select("Catálogo").run()
    app.button(key="nav_guide_card_base_plate_fixed").click().run()
    assert not app.error and not app.exception
    app.selectbox(key="connection_family").select("Placa de base W · duas chapas laterais · analítica").run()
    assert not app.error and app.number_input(key="baw_Mx").value==-28.
