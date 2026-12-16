"""A memória leva a planta, o corte e os avisos do caso exibido."""
from io import BytesIO

from docx import Document
import pytest

from base_analitica_overlay.lro.base_w250_mc import word
from w250.dados import acervo29
from w250.desenho31 import desenhar
from w250.figuras import gerar
from w250.interferencias31 import avisos
from w250.modelo import escopo31
from w250.modelo.ancoragem import avaliar
from w250.sensibilidade import integrar, salvo


def _caso(soldada, ex):
    p = dict(bx=750., by=900., h=900., fck=25., ex=ex, ey=-9.)
    detalhe = dict(soldada=soldada, perna=6. if soldada else None)
    rigido = acervo29("soldada" if soldada else "solta")
    obj = integrar(rigido, salvo(rigido, p), p, detalhe=detalhe)
    anc = avaliar(obj, **p)
    obj["r31"] = escopo31.avaliar(obj, anc)
    obj["interferencias"] = avisos(obj["resumo"], anc["painel"], **detalhe)
    figs = gerar(obj, anc)
    figs["cotado"] = desenhar(obj["resumo"], anc["painel"], **detalhe)
    return obj, anc, figs


@pytest.mark.parametrize("soldada", [True, False])
def test_cotas_e_interferencias_em_ambas_as_memorias(soldada):
    obj, anc, figs = _caso(soldada, 155.)
    aviso, = obj["interferencias"]
    assert "+X" in aviso
    for curta in (True, False):
        doc = Document(BytesIO(word(obj, anc, curta=curta, figuras=figs)))
        texto = "\n".join(p.text for p in doc.paragraphs)
        assert texto.count("Detalhe cotado da placa de base") == 1
        assert texto.count(aviso) == 1
        assert "Os alertas não impedem o cálculo" in texto
        assert sum(p.blob == figs["cotado"] for p in doc.part.package.image_parts) == 1
        margens = next(t for t in doc.tables if t.cell(0, 0).text == "Eixo")
        assert [[c.text for c in l.cells[-2:]] for l in margens.rows[1:]] == [
            ["360", "50"], ["206", "224"]]


def test_desenho_sem_alertas_e_compatibilidade_sem_imagem_ou_escopo():
    obj, anc, figs = _caso(False, 0.)
    assert not obj["interferencias"]
    for escopo, imagem in ((True, True), (False, True), (True, False)):
        caso = obj if escopo else {k: v for k, v in obj.items() if k != "r31"}
        imagens = figs if imagem else {k: v for k, v in figs.items() if k != "cotado"}
        doc = Document(BytesIO(word(caso, anc, curta=True, figuras=imagens)))
        texto = "\n".join(p.text for p in doc.paragraphs)
        assert ("Detalhe cotado da placa de base" in texto) == (escopo and imagem)
        assert "Interferências a conferir" not in texto
