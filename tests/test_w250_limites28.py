"""R28. Preservar o lado do limite unitário em tela e nas exportações."""
from io import BytesIO
import json
from pathlib import Path

from docx import Document
import pytest
from streamlit.delta_generator import DeltaGenerator
from streamlit.testing.v1 import AppTest

from w250.modelo.premissas import equacao_indice, indice_solda


@pytest.mark.parametrize("u,valor,expressao", [
    (.8456, "0,846", "U = 0,846"),
    (.99999999, "< 1,000", "U < 1,000"),
    (1., "1,000", "U = 1,000"),
    (1.00000001, "> 1,000", "U > 1,000"),
    (1.001, "1,001", "U = 1,001"),
])
def test_lado_do_limite(u, valor, expressao):
    assert indice_solda(u) == valor
    assert equacao_indice("U", u) == expressao


def test_limite_na_tela_nas_equacoes_e_nas_tabelas(monkeypatch):
    arquivos = {}
    original = DeltaGenerator.download_button

    def capturar(self, label, data, file_name=None, *args, **kwargs):
        if file_name and file_name.startswith("W250_"):
            arquivos[file_name] = data
        return original(self, label, data, file_name, *args, **kwargs)

    def arquivo(sufixo):
        return next(b for nome, b in arquivos.items() if nome.endswith(sufixo))

    monkeypatch.setattr(DeltaGenerator, "download_button", capturar)
    tela = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),
                             default_timeout=120).run()
    tela.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert all(r.key != "bb_metodo" for r in tela.radio)
    tela.radio(key="w250_origem").set_value("Campanha calculada").run()
    tela.selectbox(key="w250_caso").select("T1_11_6")
    tela.number_input(key="w250_Basebx").set_value(760.)
    for largura, esperado, lado in ((775., 1.000440499, ">"), (775.4, .999677321, "<")):
        arquivos.clear()
        tela.number_input(key="w250_Baseby").set_value(largura).run()
        assert not tela.exception
        valor = lado + " 1,000"
        painel = json.loads(arquivo(".json"))["ancoragem"]["painel"]
        assert painel["U"] == pytest.approx(esperado, abs=1.e-8)
        assert any("Envoltória " + valor in tx.value for tx in tela.markdown)
        assert any("Índice" in t.value and valor in set(t.value["Índice"]) for t in tela.table)
        md = arquivo(".md").decode("utf8")
        assert "Índice do grupo " + valor in md
        assert "índice de interação " + valor in md
        assert "= >" not in md and "= <" not in md
        for tipo in ("Resumida", "Completa"):
            d = Document(BytesIO(arquivo(tipo + ".docx")))
            linhas = [[c.text for c in r.cells] for t in d.tables for r in t.rows]
            assert any(r[0] == "Cone do grupo principal" and r[1] == valor for r in linhas)
            if tipo == "Completa":
                assert any(r[0] == "Cone com subconjuntos" and r[1] == valor for r in linhas)
                assert any(r[0] == "1, 2, 3, 4" and r[-1] == valor for r in linhas)
                equacoes = d.element.xpath("//m:oMath//m:t/text()")
                assert any("UN " + valor in tx and "U " + valor in tx for tx in equacoes)

    # Mesmo reduzindo o fck, a referência rígida permite conferir as recomendações.
    arquivos.clear()
    tela.number_input(key="w250_fck").set_value(20.).run()
    assert not tela.exception
    for tipo in ("Resumida", "Completa"):
        d = Document(BytesIO(arquivo(tipo + ".docx")))
        texto = " ".join(p.text for p in d.paragraphs)
        assert "Dimensões do bloco abaixo da referência para hastes A36" in texto
        assert "O fck está abaixo dos 25 MPa de referência junto à porca." in texto
        assert "2 fck = 40 MPa" in texto
