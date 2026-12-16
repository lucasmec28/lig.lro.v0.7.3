"""Uso direto da R31, sem seletor de modelo, com alertas independentes do MEF."""
from io import BytesIO
import json
from pathlib import Path

from docx import Document
from streamlit.delta_generator import DeltaGenerator
from streamlit.testing.v1 import AppTest
from w250.interferencias31 import transicoes


def test_margem_para_troca_de_fileira():
    base = dict(tipo="D38")
    p = dict(bx=750., by=1111., ex=15., ey=0.)
    assert not transicoes(base,p,(0.,0.))
    textos=transicoes(base,p,(1.,16.8))
    assert len(textos)==2
    assert "limite de troca" in textos[0] and "fundo" in textos[0]
    assert "0,5 mm" in textos[1] and "da frente para a de fundo" in textos[1]
    assert "mais de 0,5 mm" in transicoes(base,dict(p,by=1109.),(0.,-16.8))[0]
    assert not transicoes(base,dict(p,by=950.),(-1.,16.8))
    assert "limite de troca" in transicoes(dict(tipo="D44"),dict(p,bx=840.,ex=0.),(-1.,0.))[0]


def test_formulario_direto_e_resultados(monkeypatch):
    saidas={}
    orig=DeltaGenerator.download_button
    def captura(self,label,data,file_name=None,*args,**kwargs):
        if file_name and file_name.startswith("W250_R31_"):
            saidas[file_name]=data
        return orig(self,label,data,file_name,*args,**kwargs)
    monkeypatch.setattr(DeltaGenerator,"download_button",captura)
    a=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=90).run()
    a.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert not a.exception and not a.error
    assert all(e.key!="bb_metodo" for e in a.radio)
    assert a.radio(key="w250_origem").value=="Nova combinação"
    assert a.radio(key="w250_presets").value=="Livre"
    assert all(a.number_input(key="w250_Livre"+k).value==0 for k in ("N","Mx","My","Vx","Vy"))
    assert not a.checkbox(key="w250_arruela_soldada").value
    def botao():
        return next(b for b in a.button if b.label=="Resolver pelo MEF")
    assert botao().disabled
    assert any("Sugestão geométrica" in x.value for x in a.caption)
    a.number_input(key="w250_LivreMx").set_value(15.).run()
    assert not botao().disabled
    a.selectbox(key="w250_tipo").select("D32").run()
    assert any("pode tocar" in x.value for x in a.warning) and not botao().disabled
    a.selectbox(key="w250_tipo").select("D38")
    a.checkbox(key="w250_arruela_soldada").check().run()
    a.number_input(key="w250_arruela_perna").set_value(9.).run()
    assert any("Faixa do detalhe" in x.value for x in a.warning)
    assert not botao().disabled
    botao().click().run()
    assert not a.exception and len(saidas)==4
    dados=json.loads(saidas["W250_R31_Mx15.json"])
    msg=dados["interferencias"][0]
    assert "Faixa do detalhe" in msg and dados["r29"]["soldada"]
    assert dados["r29"]["Uarruela"]>1 and not dados["r31"]["automatico"]
    assert msg in saidas["W250_R31_Mx15.md"].decode()
    for tipo in ("Completa","Resumida"):
        doc=Document(BytesIO(saidas["W250_R31_Mx15_"+tipo+".docx"]))
        assert any(msg in p.text for p in doc.paragraphs)
        assert any("Detalhe cotado" in p.text for p in doc.paragraphs)
    a.number_input(key="w250_LivreMx").set_value(0.).run()
    assert botao().disabled and not a.metric and len(a.get("download_button"))==1
