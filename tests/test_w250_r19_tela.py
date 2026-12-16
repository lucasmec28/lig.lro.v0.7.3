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
from w250.modelo.redistribuicao import incorporar


@pytest.fixture(scope="module")
def tela():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),
                            default_timeout=85).run()
    assert not app.exception
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    metodo = app.radio(key="bb_metodo")
    assert metodo.options[1].endswith("R20")
    metodo.set_value(metodo.options[1]).run()
    assert not app.exception
    assert "C1ct" not in app.selectbox(key="w250_caso").options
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
    assert all(nome in arquivo for arquivo in arquivos)
    saida = json.loads(next(v for k, v in arquivos.items() if k.endswith(".json")))
    textos = [next(v for k, v in arquivos.items() if k.endswith(".md")).decode("utf-8")]
    for tipo in ("Completa", "Resumida"):
        dados = next(v for k, v in arquivos.items() if k.endswith(tipo + ".docx"))
        doc = Document(BytesIO(dados))
        textos.append(" ".join(p.text for p in doc.paragraphs))
    return saida, textos


# Referências das campanhas R17 e R18, antes da divisão dos avisos.
@pytest.mark.parametrize("nome,leitura,uq,uloc,usup,uanc", [
    ("Mx15", "sem_excesso", .302179, .421743, .165989, .357418),
    ("My15", "pico_local", .893480, 1.274010, .538803, .465267),
    ("C600_Mx15", "requer_redistribuicao", 1.162179, 1.731682, .674601, .005417),
    ("T160_Mx15", "pico_local", .776869, 1.071898, .444816, 1.005747),
    ("Bt44_5", "requer_redistribuicao", 1.134665, 1.579654, .629751, .918812),
    ("B170", "insuficiente", 2.537005, 3.485816, 1.165934, 1.596350),
    ("Mx30", "sem_excesso", .604358, .843486, .331978, .714836),
])
def test_tela_e_arquivos_r19(tela, arquivos, nome, leitura, uq, uloc, usup, uanc):
    cenario = next(c for c in tela.sidebar.selectbox if c.label == "Cenário de partida")
    cenario.select("Estudo • 800 × 950 mm")
    tela.selectbox(key="w250_caso").select(nome).run()
    saida, textos = _baixar(tela, arquivos, nome)
    v = incorporar(ler(nome))
    ref = avaliar(v, 800, 950)
    red = saida["redistribuicao"]
    anc = saida["ancoragem"]
    assert red["leitura"] == leitura
    assert red["mensagem"] == v["redistribuicao"]["mensagem"]
    assert not red["automatico"] and not anc["automatico"]
    assert (saida["resumo"]["Uq"], saida["resumo"]["Utr"],
            red["Usup"], anc["painel"]["U"]) == pytest.approx(
                (uq, uloc, usup, uanc), abs=1.e-6)
    avisos = " ".join(el.value for el in [*tela.info, *tela.warning, *tela.error])
    assert red["mensagem"] in avisos
    assert all(red["mensagem"] in texto for texto in textos)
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
        assert outra["redistribuicao"] == red
