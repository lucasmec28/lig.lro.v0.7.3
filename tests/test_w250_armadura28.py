"""Envoltória da alternativa com armadura para os quatro apoios deformáveis."""
from io import BytesIO
from pathlib import Path
import json
import pytest
from docx import Document
from w250.dados import ler
from w250.sensibilidade import integrar, salvo
from w250.modelo.ancoragem import avaliar, armadura_dedicada
from w250.modelo.premissas import resumo_ancoragem_apoios, resumo_armadura

P = dict(bx=900, by=1050, h=900, fck=25)


@pytest.mark.parametrize("nome,areas", [
    ("T1_11_6", [130.] * 4),
    ("T1_11_6", [129.5] * 4),
    ("Bt44_5", [198., 85., 102., 12.]),
    ("Mx15", [155., 150., 150., 140.]),
])
def test_envoltoria_sem_misturar_forcas(nome, areas):
    r = ler(nome)
    pacote = salvo(r, P)
    obj = integrar(r, pacote, P)
    anc = avaliar(obj, **P)
    antes = json.dumps(anc)
    alt = armadura_dedicada(obj, anc, areas, 420, True)
    assert len(alt["cenarios"]) == 4
    assert alt["automatico"] is False and json.dumps(anc) == antes
    for sol in pacote["solucoes"]:
        c = next(c for c in alt["cenarios"] if c["k"] == sol["resumo"]["k_N_mm3"])
        ref = armadura_dedicada(sol, avaliar(sol, **P), areas, 420, True)
        assert c["por_haste"] == ref["por_haste"]
        for k in ("U", "UN", "UV"):
            assert c[k] == ref[k]
    assert alt["U"] == max(c["U"] for c in alt["cenarios"])
    if nome == "T1_11_6" and areas[0] == 130.:
        assert alt["U_nominal"] == pytest.approx(.99644, abs=1e-5)
        assert alt["muda"] and alt["excede"] and alt["fator"] == 4
        assert alt["U"] == pytest.approx(1.02863, abs=1e-5)
        assert alt["As_max_por_haste_mm2"] == pytest.approx([133.72197]*4, abs=1e-5)
    if areas[0]==129.5:
        assert "U > 1,000" in resumo_armadura(alt)
    obj["estudo_apoio"]["cenarios_armadura"].pop()
    with pytest.raises(ValueError, match="série"):
        armadura_dedicada(obj,anc,areas,420,True)


def test_ancoragem_nominal_e_envoltoria_abaixo_e_acima():
    p = dict(P, bx=760, by=776)
    r = ler("T1_11_6")
    obj = integrar(r, salvo(r,p),p)
    assert avaliar(obj,**p)["painel"]["U"] < 1
    assert "máximo 1,031" in resumo_ancoragem_apoios(obj["estudo_apoio"])


def test_armadura_tela_e_documentos(monkeypatch):
    from streamlit.delta_generator import DeltaGenerator
    from streamlit.testing.v1 import AppTest
    arquivos={}
    original=DeltaGenerator.download_button
    def pegar(self,label,data,file_name=None,*args,**kwargs):
        if file_name and file_name.startswith("W250_"):
            arquivos[file_name]=data
        return original(self,label,data,file_name,*args,**kwargs)
    monkeypatch.setattr(DeltaGenerator,"download_button",pegar)
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120).run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert all(r.key != "bb_metodo" for r in app.radio)
    app.radio(key="w250_origem").set_value("Campanha calculada").run()
    app.selectbox(key="w250_cenario").select("Ampliado")
    app.selectbox(key="w250_caso").select("T1_11_6").run()
    for i in range(4):
        app.number_input(key=f"T1_11_6a{i}").set_value(130.)
    app.run()
    arquivos.clear()
    next(x for x in app.checkbox if str(x.key).startswith("comprova")).check().run()
    assert not app.exception
    texto="Máximo 1,029 em 4 k₀. Rever a alternativa."
    assert any(texto in e.value for e in app.error)
    assert len(arquivos)==4
    for k,conteudo in arquivos.items():
        if k.endswith(".json"):
            assert json.loads(conteudo)["armadura_alternativa"]["muda"]
        elif k.endswith(".md"):
            assert texto in conteudo.decode()
        else:
            doc=Document(BytesIO(conteudo))
            assert texto in ' '.join(par.text for par in doc.paragraphs)
            assert any("4 k₀" in [c.text for r in t.rows for c in r.cells] for t in doc.tables)
