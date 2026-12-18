"""Referências do nó de topo soldado. Ações fictícias em kN e kN·m.

As referências locais são calculadas em separado das funções do motor.
As verificações não constituem validação experimental da ligação.
"""

from dataclasses import replace
from math import atan, cos, degrees, hypot, isfinite, pi, sqrt

import pytest
from joelho.calculo import beta, calcular, forcas
from joelho.geometria import abrir, alertas, d_borda, d_min, rec, salvar, validar, zona
from joelho.modelo import Caso, Entrada, envoltoria, perfis


def test_geometria_de_corte_10_por_cento():
    p = Entrada()
    r = rec(p)
    assert (p.pilar.d, p.pilar.bf, p.pilar.tw, p.pilar.tf, p.pilar.r) == (200, 100, 4.3, 5.2, 9.8)
    assert degrees(p.alfa) == pytest.approx(5.71059314)
    # Projeção na mesa inferior. Chapas alinhadas pelas faces externas.
    assert r["espacamento"] == pytest.approx(194.697512422)
    assert p.z == pytest.approx(195.771577099)
    assert 220 - p.z / 2 == pytest.approx(122.11421145)
    assert 220 + p.z / 2 == pytest.approx(317.88578855)
    assert r["li"] == pytest.approx(38.05)
    assert r["la"] == pytest.approx(170.84788556)
    assert r["bmin"] == pytest.approx(31.18333333)
    assert r["bmax"] == pytest.approx(47.85)
    assert r["tmin"] == pytest.approx(2.8125)


@pytest.mark.parametrize(
    "t,perna,borda",
    [
        (5.2, 3, 5.2),
        (6.3, 3, 4.8),
        (6.31, 5, 4.81),
        (12.5, 5, 11),
        (12.7, 6, 11.2),
        (19, 6, 17.5),
        (19.1, 8, 17.6),
    ],
)
def test_transicoes_de_filete(t, perna, borda):
    assert d_min(t) == perna
    assert d_borda(t) == pytest.approx(borda)


def test_recomendacoes_cabem_em_todos_os_perfis():
    for g in perfis().values():
        p = Entrada(pilar=g, viga=g)
        r = rec(p)
        assert g.bf / 3 <= r["b"] + g.tw / 2 <= g.bf / 2
        assert max(r["b"] / 16, g.tf / 2) <= r["t"]
        assert g.r <= r["c"] < min(r["b"], (g.d - 2 * g.tf) / 2)
        assert r["li"] > 0 and r["la"] > 0


def test_recorte_elimina_solda_so_quando_habilitado():
    p = Entrada(c=45, b=45)
    with pytest.raises(ValueError):
        validar(p)
    sem = replace(p, enrijecer=False)
    validar(sem)
    assert alertas(sem) == alertas(Entrada(enrijecer=False))


def test_casos_independentes_do_json():
    p = Entrada(
        casos=(Caso("G", 25, -50, -7, 100, -8), Caso("Vento", -12, 76, 14, 0, 7)),
        pilar=perfis()["HP 200 x 53,0 (H)"],
        dm=4.25,
        da=5.5,
        enrijecer=False,
    )
    assert abrir(salvar(p, "Aço")) == (p, "Aço")
    with pytest.raises(ValueError):
        abrir(salvar(p).replace(b'"G"', b'"venTo "'))
    with pytest.raises(ValueError):
        abrir(salvar(p).replace(b'"dm": 4.25', b'"dm": NaN'))


def itens(p):
    (r,) = calcular(p)
    por_nome = {j.nome: j for j in r.itens}
    assert len(por_nome) == len(r.itens)
    assert all(j.rd > 0 and isfinite(j.u) and j.u >= 0 for j in r.itens)
    return por_nome


@pytest.mark.parametrize(
    "k, i",
    [
        (Caso("N", 60, 0, 0), 0),
        (Caso("V", 0, -45, 0), 10),
        (Caso("M", 0, 0, 13), -8),
        (Caso("NVM", -25, -45, -15), 17),
    ],
)
def test_equilibrio_por_reconstrucao_das_forcas_globais(k, i):
    p = Entrada(i=i, casos=(k,))
    normal, tang, esq, direita = forcas(p, k)
    # Vetores unitários na face da viga, em base cartesiana global.
    ux, uy = 100 / hypot(100, i), i / hypot(100, i)
    assert esq + direita == pytest.approx(normal)
    assert (esq + direita) * ux + tang * uy == pytest.approx(k.n)
    assert -(esq + direita) * uy + tang * ux == pytest.approx(k.v)
    # Produto vetorial r × F das mesas em relação à face inferior.
    x = (200 - 5.2) / 2
    y = x * i / 100
    assert (x * ux + y * uy) * (direita - esq) / 1000 == pytest.approx(k.m)


def test_w200_controles_locais_conferidos_a_mao():
    p = Entrada(enrijecer=False, zona_d=1, casos=(Caso("ELU", 60, 12, 6),))
    j = itens(p)
    assert forcas(p, p.casos[0]) == pytest.approx((58.508186784, 17.910669424, -1.393869345, 59.902056130))
    assert j["Esq. · escoamento da alma"].sd == pytest.approx(1.393869345)
    assert j["Dir. · escoamento da alma"].sd == pytest.approx(59.902056130)
    assert j["Esq. · escoamento da alma"].rd == pytest.approx(119.015175052)
    assert j["Dir. · escoamento da alma"].rd == pytest.approx(63.383925052)
    assert j["Esq. · flexão da mesa"].rd == pytest.approx(53.004545455)
    assert j["Dir. · enrugamento"].rd == pytest.approx(107.313383547)
    assert "Esq. · enrugamento" not in j and "Dir. · flexão da mesa" not in j


def test_hp_limite_proximo_a_extremidade_e_inclinacao_negativa():
    hp = perfis()["HP 200 x 53,0 (H)"]
    p = Entrada(
        enrijecer=False,
        pilar=hp,
        viga=hp,
        zona_d=7,
        dm=6,
        da=6,
        i=-10,
        casos=(Caso("ELU", -110, -55, -25),),
    )
    j = itens(p)
    assert forcas(p, p.casos[0]) == pytest.approx(
        (-114.926795469, -43.781636369, 71.628090357, -186.554885826)
    )
    # A 78,169 mm da ponta direita, incidem os limites e < 10 tf e e ≤ d.
    assert j["Dir. · flexão da mesa"].rd == pytest.approx(125.150710227)
    assert j["Dir. · escoamento da alma"].rd == pytest.approx(253.817142323)
    assert j["Esq. · enrugamento"].rd == pytest.approx(742.686459365)


@pytest.mark.parametrize(
    "e,modo,forca,capacidade",
    [
        (51.999, "flexão da mesa", -100, 26.502272727),
        (52, "flexão da mesa", -100, 53.004545455),
        (99.999, "enrugamento", 100, 53.641868957),
        (100, "enrugamento", 100, 107.283737913),
        (200, "escoamento da alma", 100, 63.34545),
        (200.001, "escoamento da alma", 100, 118.9767),
    ],
)
def test_limites_junto_a_extremidade(e, modo, forca, capacidade):
    p = Entrada(i=0, zona_d=zona(Entrada().viga, e), enrijecer=False, casos=(Caso("N", forca, 0, 0),))
    assert itens(p)["Dir. · " + modo].rd == pytest.approx(capacidade)


def test_soldas_por_integracao_independente_dos_8_cordoes():
    # Coordenadas no corte inclinado. Quadratura de Gauss em cada um dos oito
    # filetes em vez da expressão fechada de inércia. Pesos já incluem garganta.
    k = Caso("Combinação", -90, 60, 21)
    p = Entrada(casos=(k,), dm=4.75, da=3.75)
    j = itens(p)
    escala = hypot(1, 0.1)
    a = 4.75 * cos(pi / 4 + atan(0.1) / 2)
    aw = 3.75 / sqrt(2)
    pontos = []
    for face in (-1, 1):
        pontos += [
            (face * 100 * escala, 100 * a),
            (face * 94.8 * escala, 38.05 * a),
            (face * 94.8 * escala, 38.05 * a),
        ]
        for sinal in (-1, 1):
            pontos.append((sinal * 85 * escala / sqrt(3), 85 * escala * aw))
    area = sum(da for x, da in pontos)
    inercia = sum(x * x * da for x, da in pontos)
    normal = (-90 - 60 * 0.1) / escala
    tangencial = (60 - 90 * 0.1) / escala

    def elastico(x):
        return abs(1000 * normal / area + 21e6 * x / inercia)

    assert sum((1000 * normal / area + 21e6 * x / inercia) * da * x for x, da in pontos) == pytest.approx(
        21e6
    )
    forca = abs(normal) / 2 + 21e3 / (194.8 * escala)
    # Integração da alma reta da seção projetada com a mesma quadratura de Gauss.
    blocos = [(u * 97.4 * escala, 520 * escala) for u in [-1, 1]]
    blocos += [(u * 85 * escala / sqrt(3), 85 * escala * 4.3) for u in [-1, 1]]
    ac = sum(a for x, a in blocos)
    ic = sum(x * x * a for x, a in blocos)

    def sigma(x):
        return 1e3 * abs(normal) / ac + 21e6 * escala * x / ic

    for nome, x, comprimento in [("Mesa externa", 100, 100), ("Mesa interna", 94.8, 2 * 38.05)]:
        binario = 1000 * forca / (2 * comprimento)
        elast = a * max(elastico(x * escala), elastico(-x * escala))
        assert j[nome + " · garganta"].sd == pytest.approx(max(binario, elast, 2.6 * escala * sigma(100)))
        assert j[nome + " · garganta"].rd == pytest.approx(a * 0.6 * 485 / 1.35)
    qn = aw * max(elastico(85 * escala), elastico(-85 * escala))
    qt = 1e3 * tangencial / (2 * 170 * escala)
    assert j["Alma · garganta"].sd == pytest.approx(max(hypot(qn, qt), hypot(2.15 * sigma(85), qt)))
    assert j["Alma · garganta"].rd == pytest.approx(aw * 0.6 * 485 / 1.35)


@pytest.mark.parametrize("L,d,b", [(500, 5, 1), (1000, 5, 0.8), (1500, 5, 0.6), (1800, 5, 0.5)])
def test_reducao_de_filetes_longos(L, d, b):
    assert beta(L, d) == pytest.approx(b)


def test_piso_45_preserva_a_direcao_e_a_acao_informada():
    # Resultante original de 5 kN e reações -14 e +11. Com o piso,
    # a reação direita fixa daria -0,5 kN. Com a esquerda fixa,
    # o painel recebe -(11 + 13,5) = -24,5 kN.
    k = Caso("A", 3, 4, 0, vv=-14)
    p = Entrada(i=0, enrijecer=False, casos=(k,))
    resultados = calcular(p)
    assert len(resultados) == 2
    real, piso = sorted(resultados, key=lambda r: len(r.caso.nome))
    assert "45" in piso.caso.nome
    j = {t.nome: t for t in piso.itens}
    assert j["Pilar · força por mesa"].sd == pytest.approx(13.5)
    assert j["Pilar · corte na alma"].sd == pytest.approx(36)
    envolvida = {j.nome: (caso, j) for caso, j in envoltoria([real, piso])}
    assert envolvida["Pilar · força por mesa"][0] == piso.caso.nome
    assert next(i for i in real.itens if i.nome == "Painel · cisalhamento").sd == pytest.approx(12.5)
    assert envolvida["Painel · cisalhamento"][0] == piso.caso.nome
    assert envolvida["Painel · cisalhamento"][1].sd == pytest.approx(24.5)


def test_momento_puro_e_acao_exatamente_no_piso():
    p = Entrada(i=0, enrijecer=False, casos=(Caso("M", 0, 0, -9.74),))
    j = itens(p)
    assert j["Pilar · corte na alma"].sd == 0
    assert j["Esq. · enrugamento"].sd == pytest.approx(50)
    assert j["Dir. · flexão da mesa"].sd == pytest.approx(50)
    j = itens(replace(p, casos=(Caso("V", 0, -45, 0),)))
    assert j["Pilar · força por mesa"].sd == 0
    assert j["Pilar · corte na alma"].sd == pytest.approx(45)
    assert j["Alma · garganta"].sd == pytest.approx(45000 / 340)


@pytest.mark.parametrize("fracao, fator", [(0.0, 1.0), (0.4, 1.0), (0.6, 0.8)])
def test_painel_corte_da_ponta_e_reducao_por_axial(fracao, fator):
    # Axial da viga informado em módulo. V, i e M nulos eliminam a força tangencial.
    k = Caso("N", 100, 0, 0, nv=1940 * 345 * fracao / 1000, vv=-13)
    j = itens(Entrada(casos=(k,), i=0, enrijecer=False))["Painel · cisalhamento"]
    assert j.sd == pytest.approx(37)
    assert j.rd == pytest.approx(161.836363636 * fator)


def test_pares_com_forca_integral_sem_somar_resistencias():
    p = Entrada(enrijecer=True, casos=(Caso("ELU", 60, 12, 6),), de=5)
    com = itens(p)
    sem = itens(replace(p, enrijecer=False))
    local = "Dir. · escoamento da alma"
    assert com[local].info and not sem[local].info
    assert com[local].u == pytest.approx(sem[local].u)
    assert com["Painel · cisalhamento"].rd == pytest.approx(sem["Painel · cisalhamento"].rd)
    assert com["Mesa interna · garganta"].u == pytest.approx(sem["Mesa interna · garganta"].u)
    assert not any(j.nome.startswith(("Par ·", "Enrijecedores ·")) for j in sem.values())
    # Um único par suporta a força da mesa correspondente, descontando o
    # recorte no comprimento útil de cada um dos quatro cordões da interface.
    # Duas linhas por chapa na mesa, com fluxo normal linear.
    F = 59.902056130
    x = 27 * 189.6 / 176.6
    q = hypot(500 * F * (1 + 6 * abs(x - 29) / 32), 500 * F * 27 / 176.6) / 32
    assert com["Par · filetes nas mesas"].sd == pytest.approx(q)
    assert com["Par · filetes nas mesas"].rd == pytest.approx(2 * (5 / sqrt(2)) * (0.6 * 485 / 1.35))
    assert com["Par · filetes na alma"].sd == pytest.approx(F)
    assert com["Par · filetes na alma"].rd == pytest.approx(
        4 * 163.6 * (5 / sqrt(2)) * (0.6 * 485 / 1.35) / 1000
    )
    assert com["Enrijecedores · tração"].rd == pytest.approx(2 * 32 * 6.3 * 400 / 1350)
    # Na mesa, duas faces de fusão por chapa. Junto à alma também se
    # verifica o cisalhamento longitudinal das duas seções das chapas.
    assert com["Par · metal-base junto à mesa"].rd == pytest.approx(2 * 5 * 0.6 * 250 / 1.1)
    assert com["Par · metal-base junto à alma"].rd == pytest.approx(2 * 163.6 * 6.3 * 0.6 * 250 / 1100)


def test_efeito_do_recorte_e_da_perna_limitada():
    p = Entrada(enrijecer=True, b=45, c=29, de=5)
    # Restam 16 mm por face. O limite L/4 reduz de 5 para 4 mm a perna de cálculo.
    j = itens(p)["Par · filetes nas mesas"]
    assert j.rd == pytest.approx(2 * (4 / sqrt(2)) * (0.6 * 485 / 1.35))
    assert j.u > 1


def test_limite_superior_da_expressao_do_painel():
    caso = Caso("Fora do domínio", 100, 0, 0, nv=1.41 * 1940 * 345 / 1000)
    with pytest.raises(ValueError):
        calcular(Entrada(casos=(caso,)))


def test_varredura_numerica_do_catalogo_com_e_sem_enrijecedores():
    """Critérios finitos nos dois arranjos. Este ensaio não aprova o dimensionamento."""
    casos = (Caso("Combinada", 60, 12, 6), Caso("M", 0, 0, -30), Caso("V", 0, -20, 0), Caso("N", -150, 0, 0))
    for viga in perfis().values():
        for pilar in (Entrada().pilar, viga):
            for reforco in (True, False):
                p = Entrada(viga=viga, pilar=pilar, i=-15, enrijecer=reforco, casos=casos)
                r = rec(p)
                q = replace(p, t=r["t"], b=r["b"], c=r["c"], dm=r["dm_rec"], de=r["de_rec"], da=r["da_rec"])
                resultados = calcular(q)
                assert len(resultados) == 5  # incluindo o piso de força do caso V
                for resultado in resultados:
                    assert resultado.itens
                    assert all(isfinite(j.u) and j.rd > 0 and j.sd >= 0 for j in resultado.itens)
