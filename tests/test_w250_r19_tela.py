"""Conferir o seletor W, os avisos e os quatro arquivos oferecidos pela tela."""
from io import BytesIO
import json
from pathlib import Path

from docx import Document
import pytest
from streamlit.delta_generator import DeltaGenerator
from streamlit.testing.v1 import AppTest

from w250.dados import ler
from w250.modelo.ancoragem import avaliar
from w250.modelo.soldas import incorporar


@pytest.fixture(scope="module")
def tela():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),
                            default_timeout=85).run()
    assert not app.exception
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    metodo = app.radio(key="bb_metodo")
    assert metodo.options[1].endswith("R30")
    metodo.set_value(metodo.options[1]).run()
    # Conferir os valores originais do acervo em apoio rígido.
    app.checkbox(key="w250_referencia").check().run()
    assert not app.exception
    assert all(rotulo.split("·", 1)[0].strip() != "C1ct"
               for rotulo in app.selectbox(key="w250_caso").options)
    return app


@pytest.fixture
def arquivos(monkeypatch):
    # A AppTest mostra os botões, mas não expõe diretamente os arquivos.
    # Copiar os bytes entregues pela tela e manter a chamada original.
    saidas = {}
    original = DeltaGenerator.download_button

    def capturar(self, label, data, file_name=None, *args, **kwargs):
        if file_name and file_name.startswith("W250_"):
            saidas[file_name] = data
        return original(self, label, data, file_name, *args, **kwargs)

    monkeypatch.setattr(DeltaGenerator, "download_button", capturar)
    return saidas


def _baixar(tela, arquivos, nome):
    assert not tela.exception
    assert len(tela.get("download_button")) == len(arquivos) == 4
    assert all(arquivo.startswith(f"W250_R30_{nome}") for arquivo in arquivos)
    saida = json.loads(next(v for k, v in arquivos.items() if k.endswith(".json")))
    textos = [next(v for k, v in arquivos.items() if k.endswith(".md")).decode("utf-8")]
    for tipo in ("Completa", "Resumida"):
        dados = next(v for k, v in arquivos.items() if k.endswith(tipo + ".docx"))
        doc = Document(BytesIO(dados))
        assert "R30" in doc.sections[0].header.paragraphs[0].text
        assert len(doc.inline_shapes) >= 4
        textos.append(" ".join([p.text for p in doc.paragraphs] +
                               [c.text for t in doc.tables for row in t.rows for c in row.cells]))
    return saida, textos


# Valores elásticos originais das campanhas R17 e R18, lidos sem redistribuição.
LIVRE = "Filetes sem excesso nos dois controles"
PICO = "Rever filetes • limite local de estudo excedido"
LINHA = "Rever filetes • resistência por comprimento excedida"


@pytest.mark.parametrize("nome,status,uq,uloc,uanc", [
    ("Mx15", LIVRE, .302179, .421743, .357418),
    ("My15", PICO, .893480, 1.274010, .465267),
    ("C600_Mx15", LINHA, 1.162179, 1.731682, .005417),
    ("T160_Mx15", PICO, .776869, 1.071898, 1.005747),
    ("Bt44_5", LINHA, 1.133206, 1.577750, .972964),
    ("B170", LINHA, 2.537005, 3.485816, 1.688453),
    ("Mx30", LIVRE, .604358, .843486, .714836),
])
def test_tela_e_arquivos_r19(tela, arquivos, nome, status, uq, uloc, uanc):
    cenario = next(c for c in tela.sidebar.selectbox if c.label == "Cenário de partida")
    cenario.select("Estudo • 800 × 950 mm")
    tela.selectbox(key="w250_caso").select(nome).run()
    saida, textos = _baixar(tela, arquivos, nome)
    from w250.dados import acervo29
    v = incorporar(acervo29("solta") if nome=="Bt44_5" else ler(nome))
    ref = avaliar(v, 800, 950)
    assert "redistribuicao" not in saida
    soldas = saida["soldas"]
    anc = saida["ancoragem"]
    assert soldas == v["soldas"] and soldas["status"] == status
    assert not soldas["automatico"] and not anc["automatico"]
    assert soldas["modo"] == "filetes" and soldas["UPT"] is None
    assert (saida["resumo"]["Uq"], saida["resumo"]["Utr"],
            soldas["Uq"], soldas["Uloc"], anc["painel"]["U"]) == pytest.approx(
                (uq, uloc, uq, uloc, uanc), abs=1.e-6)
    avisos = " ".join(el.value for el in [*tela.info, *tela.warning, *tela.error])
    assert status in avisos
    assert all(status in texto and "Usup" not in texto for texto in textos)
    apoio = anc["apoio"]
    assert apoio["estado"] == ref["apoio"]["estado"]
    if nome == "T160_Mx15":
        assert apoio["estado"] == "bordo"
        assert apoio["mensagem"] in avisos
        assert all(apoio["mensagem"] in texto for texto in textos)
        assert anc["painel"]["grupo"]["U"] > 1
    if nome == "Mx30":
        arquivos.clear()
        next(c for c in tela.sidebar.selectbox if c.label == "Cenário de partida").select("Base").run()
        outra, _ = _baixar(tela, arquivos, nome)
        painel = outra["ancoragem"]["painel"]
        assert painel["grupo"]["U"] < 1 < painel["U"]
        assert painel["U"] == pytest.approx(1.014426, abs=1.e-6)
        assert outra["soldas"] == soldas


@pytest.mark.parametrize("nome,modo,upt,pico", [
    ("T1_PT", "total", .868123, 20.864845),
    ("T1_Mista", "mista", .870375, 20.850978),
])
def test_descarregar_penetracao(tela, arquivos, nome, modo, upt, pico):
    tela.selectbox(key="w250_caso").select(nome).run()
    saida, textos = _baixar(tela, arquivos, nome)
    s, r, pt = saida["soldas"], saida["resumo"], saida["penetracao"]
    assert saida["revisao"] == "R30" and r["id"] == nome
    assert "redistribuicao" not in saida and saida["mapa_chapa"]
    assert s["modo"] == r["solda"] == pt["modo"] == modo
    assert not s["automatico"] and not r["automatico"] and not pt["automatico"]
    assert s["UPT"] == pt["Umax"] == pytest.approx(upt, abs=1.e-6)
    assert s["U_pico_pt"] == pt["U_pico_pt"] == pytest.approx(pico, abs=1.e-6)
    assert "Penetração total em revisão" in s["status"]
    avisos = " ".join(el.value for el in [*tela.info, *tela.warning, *tela.error])
    assert s["status"] in avisos
    for texto in textos:
        assert s["status"] in texto and "UPT" in texto and "Usup" not in texto
        assert all(f"{u:.3f}".replace(".", ",") in texto for u in (upt, pico))
    partes = {p["nome"] for p in pt["partes"]}
    if modo == "total":
        assert partes == {"Mesa S", "Mesa N", "Alma"}
        assert not saida["cordoes"] and not saida["estacoes"]
        assert s["Uq"] is s["Uloc"] is None
        assert all(r[k] is None for k in ("Uq", "Utr", "qsd", "qrd", "cordao", "s_pico"))
        assert all("Uloc" not in texto for texto in textos)
    else:
        assert partes == {"Mesa S", "Mesa N"}
        assert {c["cordao"] for c in saida["cordoes"]} == {"AlmaE", "AlmaD"}
        assert (s["Uq"], s["Uloc"]) == pytest.approx((.130343, .208362), abs=1.e-6)
        assert all("Uloc" in texto and "Uq" in texto for texto in textos)
