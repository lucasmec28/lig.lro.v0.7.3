"""Paridade entre a memória em Word e a envoltória dos critérios locais."""

from io import BytesIO

import pytest
from docx import Document
from joelho.calculo import calcular
from joelho.memoria import gerar
from joelho.modelo import Caso, Entrada, envoltoria, perfis


def memoria(p, detalhada):
    resultados = calcular(p)
    doc = Document(BytesIO(gerar(p, resultados, None, detalhada)))
    assert "R03" in doc.sections[0].header.paragraphs[0].text
    assert len(doc.tables) == 2
    texto = " ".join(par.text for par in doc.paragraphs)
    entradas = " ".join(c.text for c in doc.tables[0]._cells)
    valores = {r.cells[0].text: tuple(c.text for c in r.cells[1:]) for r in doc.tables[1].rows[1:]}
    assert set(valores) == {j.nome for _, j in envoltoria(resultados) if not j.info}
    return texto, entradas, valores, doc._element.xml


@pytest.mark.parametrize("detalhada", [False, True])
def test_comparacao_lateral_e_par_com_faixa_de_alma(detalhada):
    p = Entrada(i=0, lb=3000, rotacao="incerta", casos=(Caso("A", 75, 0, 0, 0, -37.5),))
    texto, entradas, valores, _ = memoria(p, detalhada)
    assert "Flambagem lateral da alma · rotação impedida" not in valores
    assert "Flambagem lateral da alma · rotação livre" in valores
    assert "Dir. · par e faixa de alma" in valores
    assert "Rotação impedida · 5.7.5.4" in texto
    assert "SEM REFORÇO EXCEDE" in texto
    assert "LIMITE EXCEDIDO" in texto
    assert "rotação da mesa incerta" in entradas


@pytest.mark.parametrize("detalhada", [False, True])
def test_apoio_livre_e_faixas_provisorias_visiveis(detalhada):
    p = Entrada(travado=True, enrijecer=False, apoio="livre", zona_d=1, zonas_confirmadas=False)
    texto, entradas, _, _ = memoria(p, detalhada)
    assert "Resultado parcial" in texto and "Pendências de cálculo" in texto
    assert "5.7.8" in texto and "altura total" in texto
    assert "Deslocamento lateral relativo das mesas impedido" in entradas
    assert "Livre." in entradas and "Faixas por confirmar" in entradas


def test_solda_por_chapa_e_painel_com_forca_minima():
    p = Entrada(i=0, travado=True, casos=(Caso("ELU", 10, 0, -5, 0, -130),))
    texto, _, valores, xml = memoria(p, True)
    assert valores["Painel · cisalhamento"][0] == "ELU · 45 kN"
    assert valores["Painel · cisalhamento"][-1] == "103,91%"
    assert "V₀ + ΔP/2" in xml and "V₀ − ΔP/2" in xml and "Nv,₀ + |ΔT|" in xml
    for nome in ("Par · filetes nas mesas", "Par · metal-base junto à mesa"):
        assert valores[nome][-2] == "N/mm"
    assert valores["Par · filetes na alma"][-2] == "kN"
    assert "qn(s)" in xml and "6 |e|/Lf" in xml
    assert "Tabela 9, nota d" in texto


@pytest.mark.parametrize(
    "vv, esperado",
    [(148.719, "< 100,00%"), (148.720, "100,00%"), (148.721, "> 100,00%")],
)
def test_limite_do_painel_sem_falso_excesso(vv, esperado):
    p = Entrada(
        i=0,
        travado=True,
        apoio="restrito",
        enrijecer=False,
        viga=perfis()["W 150 x 24,0"],
        da=4,
        casos=(Caso("Limite", 0, 0, 9.74, 0, vv),),
    )
    texto, _, valores, _ = memoria(p, False)
    assert valores["Painel · cisalhamento"][-1] == esperado
    assert ("LIMITE EXCEDIDO" in texto) == (vv > 148.720)
