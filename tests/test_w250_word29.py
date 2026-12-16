"""A memória preserva o detalhe original e distingue os controles da R30."""
from io import BytesIO

from docx import Document
import pytest

from base_analitica_overlay.lro.base_w250_mc import word
from w250.dados import acervo29, ler
from w250.figuras import gerar
from w250.modelo.ancoragem import avaliar
from w250.modelo.detalhe29 import aplicar
from w250.modelo import leitura30
from w250.modelo.leitura29 import tabelas, textos
from w250.modelo.premissas import indice_solda
from w250.modelo.soldas import incorporar
from w250.sensibilidade import integrar, salvo


@pytest.mark.parametrize("soldada", [False, True])
@pytest.mark.parametrize("acoplado", [False, True])
def test_detalhe_da_arruela_e_metal_base_nas_duas_memorias(soldada, acoplado):
    p = dict(bx=750., by=900., h=900., fck=25.)
    opcao = dict(soldada=soldada, perna=6. if soldada else None)
    if acoplado:
        rigido = acervo29("soldada" if soldada else "solta")
        obj = integrar(rigido, salvo(rigido, p), p, detalhe=opcao)
    else:
        obj = aplicar(incorporar(ler("Bt44_5")), fck=25., **opcao)
    anc = avaliar(obj, **p)
    figs = gerar(obj, anc)
    detalhe = obj["r29"]
    assert detalhe["acoplado"] is acoplado
    for curta in (True, False):
        doc = Document(BytesIO(word(obj, anc, curta=curta, figuras=figs)))
        assert "R30" in doc.sections[0].header.paragraphs[0].text
        texto = "\n".join(p.text for p in doc.paragraphs)
        assert leitura30.resumo(anc) in texto.split("Ações de cálculo", 1)[0]
        assert "Sem aprovação automática" in texto
        assert detalhe["status"] in texto
        assert "mobilização simultânea das hastes no corte depende da montagem" not in texto
        assert "Quatro hastes em contato radial imediato" not in texto
        assert "As verificações do metal-base são parciais." not in texto
        assert all(t in texto for t in textos(obj, curta=curta))
        resumo = {l.cells[0].text: (l.cells[1].text, l.cells[2].text) for l in doc.tables[1].rows}
        for rotulo, chave in (("Transferência do corte", "Utransf"),
                               ("Arruela superior", "Uarruela"), ("Metal-base", "Umetal")):
            assert resumo[rotulo][0] == indice_solda(detalhe[chave])
        assert ("Soldada" if soldada else "Solta") in resumo["Arruela superior"][1]
        h1 = [c.text for c in doc.tables[2].rows[1].cells]
        assert h1[:4] == (["1", "3,00", "-4,00", "5,00"] if soldada else ["1", "6,00", "-8,00", "10,00"])
        originais = tabelas(obj, curta=curta)
        complementares = list(leitura30.tabelas(anc, curta=curta))
        assert bool(complementares) == acoplado
        assert all(t in texto for t in leitura30.textos(anc, curta=curta))
        if acoplado:
            u = anc["r30"]["envoltoria"]["Uel"]
            assert resumo["Haste"][0] == indice_solda(obj["resumo"]["Uel"])
            assert "original" in resumo["Haste"][1]
            assert indice_solda(u["adicional"]) in {
                str(x) for _, _, dados in complementares for linha in dados for x in linha
            }
            if soldada:
                assert indice_solda(u["adicional"]) == "1,062"
                assert "fileira" in resumo["Corte na ancoragem"][1]
        for pos, (titulo, cab, itens) in enumerate([*originais, *complementares], start=2):
            assert titulo in texto
            assert [[c.text for c in l.cells] for l in doc.tables[pos].rows] == [
                [str(x) for x in linha] for linha in (cab, *itens)
            ]
        if not curta:
            assert ("O corte atua no furo da arruela superior soldada." in texto) == soldada


def test_momento_forte_sem_corte_nao_recebe_hipotese_de_fileira():
    p = dict(bx=750., by=900., h=900., fck=25.)
    rigido = ler("Mx15")
    obj = integrar(rigido, salvo(rigido, p), p, detalhe=dict(soldada=True, perna=6.))
    anc = avaliar(obj, **p)
    figs = gerar(obj, anc)
    for curta in (True, False):
        doc = Document(BytesIO(word(obj, anc, curta=curta, figuras=figs)))
        texto = "\n".join(p.text for p in doc.paragraphs)
        assert "Sem corte externo" in texto.split("Ações de cálculo", 1)[0]
        assert not leitura30.tabelas(anc, curta=curta)
        assert "Corte alternativo" not in texto
        assert "Aço por fileira" not in doc.tables[1].rows[-2].cells[2].text
