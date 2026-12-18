"""Conferência das cotas e dos máximos impressos, sem repetir a análise 3D."""
from io import BytesIO

from docx import Document
import pytest

from w250 import dados, desenho31, interferencias31, lote, mapa_solda, relatorio_lote
from w250.modelo import campos
from w250.modelo.bitolas import BITOLAS
from w250.modelo.premissas import indice_solda
from w250.vistas import fmt

FUSTE = dict(bx=900., by=1050., h=900., ex=0., ey=0., fck=25., fc_aci=25., graute=50.)
ARR = dict(soldada=False, perna=None)


@pytest.mark.parametrize("tipo", list(BITOLAS))
def test_prancha_das_sete_bitolas(tipo, monkeypatch):
    b = BITOLAS[tipo]
    t = {"D19": 9.5, "D22": 12.7}.get(tipo, 16.)
    r = dict(tipo=tipo, t=t, diametro=b.db, furo=b.furo, arruela=b.lado, ta=b.ta, graute=b.gr,
             hef=580., solda="filetes", d=6.25, alma=5.75)
    desenho31._gerar.cache_clear()
    titulos = {}
    texto = desenho31.Tela.texto

    def medir(self, x, y, s, t=31, cor=desenho31.AZUL, a="mm", bold=False):
        texto(self, x, y, s, t, cor, a, bold)
        caixa = self.d.textbbox((2*x, 2*y), s, font=self.fontes[t, bold], anchor=a)
        x0, y0, x1, y1 = caixa
        assert 0 <= x0 < x1 <= self.im.width and 0 <= y0 < y1 <= self.im.height
        for outro, (i, j, k, l) in titulos.items():
            assert x0 >= k or i >= x1 or y0 >= l or j >= y1, (outro, s)
        titulos[s] = caixa

    monkeypatch.setattr(desenho31.Tela, "texto", medir)
    assert desenho31.desenhar(r, FUSTE, True, 4.25).startswith(b"\x89PNG")
    assert f"t {fmt(t)}" in titulos
    assert f"4 hastes Ø{fmt(b.db,3)}   ·   4 furos Ø{fmt(b.furo)}" in titulos
    assert f"Furo Ø{fmt(b.db+1.5,3)}" in titulos
    assert "Soldas   ·   Mesas 6,25   /   Alma 5,75" in titulos
    assert "Soldada · perna 4,25" in titulos
    alerta = interferencias31.avisos(r, dict(FUSTE, h=590.), True, 4.25)
    assert any("ponta excedem" in m for m in alerta)
    desenho31._gerar.cache_clear()


def test_legenda_mapa_solda_sem_arredondar_perna(monkeypatch):
    titulos = []
    monkeypatch.setattr(mapa_solda._Tela, "texto", lambda self, x, y, t, *args: titulos.append(t))
    v = dados.ler("B170")
    v["cordoes"] = [dict(c, perna=6.25) for c in v["cordoes"]]
    mapa_solda.figura(v, None, "ExtS")
    assert any("Filete de 6,25 mm" in s for s in titulos)


@pytest.mark.parametrize("parcial", [False, True])
def test_word_envoltoria_em_lote(parcial):
    a = campos.entrada(dados.ler("C400_10_6"))
    casos = {"Compressão": [400., 0., 0., 0., 0.], "Tração": [-160., 0., 0., 0., 0., 0.0000025]}
    if parcial:
        casos["Sem ações"] = [0.]*5
    r = lote.executar(a, FUSTE, ARR, casos, lambda x: dados.ler(dados.correspondente(x)))
    assert r["resolvidos"] == 2 and r["completo"] == (not parcial), r["falhas"]
    word = relatorio_lote.word(r, a, FUSTE, ARR, "Projeto teste")
    doc = Document(BytesIO(word))
    texto = "\n".join(p.text for p in doc.paragraphs)
    assert "Projeto teste" in texto and "torção" in texto
    assert ("Máximos parciais" in texto) == parcial
    assert ("Combinações sem solução" in texto) == parcial
    tabelas = [[c.text for c in row.cells] for t in doc.tables for row in t.rows]
    for linha in r["parcial" if parcial else "envoltoria"]:
        assert any(row[0] == linha["criterio"] and row[1] == indice_solda(linha["valor"])
                   and linha["caso"] in row[3] for row in tabelas)
    assert any(row[0].endswith("Tração") and row[-1] == "2,5e−06" for row in tabelas)
    assert any(row[0] == "Sem ações" for row in tabelas) == parcial
    with pytest.raises(ValueError, match="detalhe mudou"):
        relatorio_lote.word(r, dict(a, t=9.5), FUSTE, ARR)
