"""Fluxo de edição e legibilidade dos relatórios após as mudanças da R20."""
from io import BytesIO
from pathlib import Path
from docx import Document
from streamlit.testing.v1 import AppTest
from w250.dados import ler
from w250.modelo.ancoragem import avaliar
from w250.modelo.soldas import incorporar
from w250.figuras import gerar


def abrir():
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=85).run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert all(r.key != "bb_metodo" for r in app.radio)
    app.radio(key="w250_origem").set_value("Campanha calculada").run()
    assert not app.exception
    return app


def test_edicao_do_fuste_e_memoria():
    a=abrir()
    a.selectbox(key="w250_caso").select("Bt44_5")
    a.selectbox(key="w250_cenario").select("Estudo • 800 × 950 mm")
    a.text_input(key="w250_titulo").set_value("Exemplo de cálculo")
    a.number_input(key="w250_fck").set_value(35.).run()
    assert not a.exception
    assert a.metric[0].value=='1,133'
    assert any("ACI f′c = 35 MPa" in x.value and "Graute = 70 MPa" in x.value for x in a.caption)
    a.checkbox(key='w250_igual').uncheck()
    a.checkbox(key='w250_duplo').uncheck().run()
    a.number_input(key="w250_fc_aci").set_value(30.)
    a.number_input(key="w250_graute").set_value(50.).run()
    assert any("inferior ao dobro" in x.value for x in a.warning)
    assert a.number_input(key="w250_fc_aci").value==30.
    o=incorporar(ler('Bt44_5'));p=avaliar(o,800,950)
    figs=gerar(o,p)
    from lro.base_w250_mc import word
    for resumo in (True,False):
        doc=Document(BytesIO(word(o,p,curta=resumo,figuras=figs)))
        assert len(doc.inline_shapes)==(4 if resumo else 6)
        assert all(sh._inline.docPr.get("descr") for sh in doc.inline_shapes)
        assert all(fig in [i.blob for i in doc.part.package.image_parts] for k,fig in figs.items()
                   if not resumo or k not in ("reacoes","subgrupo"))
    a.radio(key="w250_origem").set_value("Nova combinação").run()
    a.radio(key="w250_presets").set_value("B").run()
    a.number_input(key="w250_BN").set_value(-110.)
    a.selectbox(key="w250_tp").select(44.5).run()
    a.radio(key='w250_presets').set_value('Livre').run()
    assert next(x for x in a.button if x.label=="Resolver pelo MEF").disabled
    a.radio(key="w250_origem").set_value("Campanha calculada").run()
    assert not a.exception
    assert a.selectbox(key="w250_caso").value=='Bt44_5'
    assert a.text_input(key='w250_titulo').value=='Exemplo de cálculo'
    assert a.number_input(key='w250_fck').value==35.
    a.radio(key="w250_origem").set_value("Nova combinação").run()
    a.radio(key="w250_presets").set_value("B").run()
    assert a.number_input(key="w250_BN").value==-110.
    assert a.selectbox(key="w250_tp").value==44.5
    a.button(key="w250_restaurar").click().run()
    assert a.number_input(key="w250_BN").value==-100.
    assert not a.exception


def test_resultado_sem_campos():
    abrir()
    from lro.base_w250_mc import word
    o=incorporar(ler("Bt32"))
    o['resumo']['id']='SemCampo'
    a=avaliar(o)
    figs=gerar(o,a)
    assert not figs["mef"]
    for curta in [True,False]:
        d=Document(BytesIO(word(o,a,curta=curta,figuras=figs)))
        assert 'não contém o campo completo' in ' '.join(x.text for x in d.paragraphs)
        assert len(d.inline_shapes)==4 + int(not curta and bool(figs["subgrupo"]))
