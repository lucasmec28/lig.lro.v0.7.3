"""A envoltória de uma série integrada acompanha o fuste usado em todas as rigidezes."""
import json
import pytest

from base_analitica_overlay.lro.base_w250_mc import word
from w250.dados import acervo29
from w250.figuras import gerar
from w250.modelo.ancoragem import avaliar, armadura_dedicada
from w250.modelo.premissas import memoria
from w250.sensibilidade import integrar, salvo


@pytest.fixture(scope="module")
def casos():
    base = acervo29("solta")
    pacote = salvo(base, dict(h=900, fck=25))
    objetos = []
    for bx, by in ((850, 1000), (800, 950)):
        p = dict(bx=bx, by=by, h=900, fck=25)
        obj = integrar(base, pacote, p, detalhe=dict(soldada=False))
        objetos.append((obj, avaliar(obj, **p)))
    return objetos


def test_troca_de_fuste_exige_reintegrar(casos):
    (antes, _), (agora, anc) = casos
    assert antes["estudo_apoio"]["envoltoria"]["Uanc"]["maximo"] == pytest.approx(.88857553)
    assert anc["painel"]["U"] == pytest.approx(.99567666)
    assert agora["estudo_apoio"]["envoltoria"]["Uanc"]["maximo"] == pytest.approx(1.00166538)
    assert "máximo 1,002" in memoria(agora, anc)
    with pytest.raises(ValueError, match="Fuste"):
        avaliar(antes, bx=800, by=950)
    for executar in (memoria, gerar, word, lambda o, a: word(o, a, curta=True),
                     lambda o, a: armadura_dedicada(o, a, [200.]*4, 420., True)):
        with pytest.raises(ValueError, match="Fuste"):
            executar(antes, anc)


@pytest.mark.parametrize("delta", [dict(bx=855), dict(by=950), dict(h=910), dict(ex=15),
                                   dict(ey=-8), dict(fc_aci=30), dict(graute=55), dict(fck=30)])
def test_dados_do_fuste(casos, delta):
    (obj, _), _ = casos
    with pytest.raises(ValueError, match="Fuste|fck"):
        avaliar(obj, **dict({"bx": 850, "by": 1000}, **delta))


def test_padroes_equivalentes_e_identificacao_da_serie(casos):
    (obj, anc), _ = casos
    copia = json.loads(json.dumps(obj))
    r = avaliar(copia, bx=850., by=1000., h=900., fck=25., fc_aci=25., ex=0., ey=0., graute=50.)
    assert r["painel"]["U"] == anc["painel"]["U"]
    del copia["estudo_apoio"]["fuste"]
    with pytest.raises(ValueError, match="Fuste"):
        avaliar(copia, bx=850, by=1000)
