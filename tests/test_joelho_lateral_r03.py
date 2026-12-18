"""Apoio, flambagem lateral da alma e comparação entre alternativas na R03."""

from dataclasses import replace

import pytest
from joelho.calculo import calcular
from joelho.modelo import Caso, Entrada, envoltoria

LIVRE = "Flambagem lateral da alma · rotação livre"
IMPEDIDA = "Flambagem lateral da alma · rotação impedida"
PAR = "Dir. · par e faixa de alma"


def axial(n, nome="A"):
    return Caso(nome, n, 0, 0, 0, -n / 2)


def itens(p):
    (r,) = calcular(p)
    return {j.nome: j for j in r.itens}


@pytest.mark.parametrize("apoio", ["incerto", "livre", "restrito"])
@pytest.mark.parametrize("enrijecer", [False, True])
@pytest.mark.parametrize("n,travado", [(70, False), (70, True), (-70, False)])
def test_apoio_independe_do_sinal_da_forca_e_da_dispensa_de_575(apoio, enrijecer, n, travado):
    p = Entrada(
        i=0, apoio=apoio, enrijecer=enrijecer, travado=travado, lb=1000, rotacao="livre", casos=(axial(n),)
    )
    (r,) = calcular(p)
    assert sum("5.7.8" in nome for nome, _ in r.passos) == 1
    exige = not enrijecer and apoio != "restrito"
    pendencias = [texto for texto in r.pendencias if "5.7.8" in texto]
    assert len(pendencias) == int(exige)
    if exige:
        assert "altura total" in pendencias[0]
        assert ("Confirme" in pendencias[0]) == (apoio == "incerto")


def test_apoio_e_comprimento_podem_ser_pendencias_independentes():
    p = Entrada(enrijecer=False, apoio="incerto", travado=False, lb=0)
    (r,) = calcular(p)
    assert any("5.7.8" in x for x in r.pendencias)
    assert any("5.7.5" in x for x in r.pendencias)
    (r,) = calcular(replace(p, apoio="restrito"))
    assert not any("5.7.8" in x for x in r.pendencias)
    assert any("5.7.5" in x for x in r.pendencias)


@pytest.mark.parametrize("mudanca", [dict(c=8), dict(b=30), dict(t=2.5), dict(de=2.5)])
def test_chapas_inaplicaveis_nao_substituem_a_alma(mudanca):
    p = Entrada(
        i=0, apoio="livre", enrijecer=True, lb=3000, rotacao="impedida", casos=(axial(90),), **mudanca
    )
    (r,) = calcular(p)
    assert any("5.7.8" in x for x in r.pendencias)
    j = itens(p)
    assert not j[IMPEDIDA].info and j[IMPEDIDA].u > 1
    assert PAR not in j


def test_envoltoria_nao_troca_de_modelo_ao_cruzar_resistencia_sem_reforco():
    p = Entrada(
        i=0, lb=3000, rotacao="impedida", enrijecer=True, casos=(axial(74, "Menor"), axial(75, "Maior"))
    )
    a, b = calcular(p)
    ia, ib = ({j.nome: j for j in r.itens} for r in (a, b))
    assert ia[IMPEDIDA].u < 1 < ib[IMPEDIDA].u
    for indice in (ia, ib):
        assert indice[IMPEDIDA].info and indice[IMPEDIDA].grupo == "Viga sem reforço"
        assert not indice[PAR].info
    assert ia[PAR].rd == pytest.approx(ib[PAR].rd)
    assert ib[PAR].u / ia[PAR].u == pytest.approx(75 / 74)
    assert b.pior.u >= a.pior.u
    picos = {j.nome: (nome, j) for nome, j in envoltoria((a, b))}
    assert picos[IMPEDIDA] == ("Maior", ib[IMPEDIDA])
    assert picos[PAR] == ("Maior", ib[PAR])
    sem = itens(replace(p, enrijecer=False, casos=(axial(75),)))
    assert not sem[IMPEDIDA].info and sem[IMPEDIDA].u > 1
    assert PAR not in sem


def test_mesmo_par_com_comprimentos_distintos_e_rotacao_incerta():
    p = Entrada(i=0, lb=2900, rotacao="impedida", enrijecer=True, casos=(axial(75),))
    a, b = itens(p), itens(replace(p, lb=3100))
    assert a[IMPEDIDA].u < 1 < b[IMPEDIDA].u
    assert a[PAR] == b[PAR]
    assert a[IMPEDIDA].info and b[IMPEDIDA].info
    ambos = itens(replace(p, rotacao="incerta"))
    assert ambos[LIVRE].u > 1 and not ambos[LIVRE].info
    assert ambos[IMPEDIDA].info and ambos[PAR] == a[PAR]
    livre = itens(replace(p, rotacao="livre"))
    assert livre[LIVRE] == ambos[LIVRE] and IMPEDIDA not in livre and PAR not in livre


def test_pares_no_limite_geometrico_e_em_uma_linha_de_compressao():
    limite = 170 * 100 / (4.3 * 2.3)
    p = Entrada(i=0, lb=limite, rotacao="impedida", enrijecer=True, casos=(Caso("M", 0, 0, 8, 0, 0),))
    j = itens(p)
    assert j[IMPEDIDA].info and PAR in j
    assert "Esq. · par e faixa de alma" not in j
    menor = itens(replace(p, lb=limite - 0.01))
    assert PAR not in menor and IMPEDIDA not in menor
