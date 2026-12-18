"""Controle da configuração, transições da alma e referências numéricas da R02."""

import json
from dataclasses import replace
from io import BytesIO

import pytest
from docx import Document
from joelho.calculo import calcular, interacao
from joelho.geometria import abrir, salvar, zonas_validas
from joelho.memoria import gerar
from joelho.modelo import Caso, Entrada, envoltoria, perfis
from joelho.tela import _faixas


def uma(p):
    (r,) = calcular(p)
    return {j.nome: j for j in r.itens}


def test_migracao_v1_preserva_faixa_sem_cota_e_nao_inventa_travamento():
    obj = json.loads(salvar(Entrada()))
    d = obj["inputs"]
    for campo in ("zona_e", "zona_d", "rotacao", "lb", "abaixo_mr", "apoio", "zonas_confirmadas"):
        d.pop(campo)
    d["balanco"] = 225.0
    obj["version"] = 1
    p, projeto = abrir(json.dumps(obj))
    assert (p.zona_e, p.zona_d, p.lb, p.travado) == (0, 1, 0, False)
    assert uma(p)["Dir. · escoamento da alma"].rd == pytest.approx(63.383925052)
    assert calcular(p)[0].pendencias
    assert b"balanco" not in salvar(p)
    assert abrir(salvar(p)) == (p, projeto)
    d["balanco"] = float("nan")
    with pytest.raises(ValueError):
        abrir(json.dumps(obj))


def test_limites_da_zona_do_formulario_incluem_todos_os_perfis():
    for g in perfis().values():
        assert zonas_validas(g) == set(_faixas(g))


@pytest.mark.parametrize(
    "delta", [dict(rotacao="0"), dict(zona_e=True), dict(zona_d=2), dict(lb=-1), dict(abaixo_mr=1)]
)
def test_bloqueia_opcao_invalida(delta):
    with pytest.raises(ValueError):
        salvar(Entrada(**delta))


@pytest.mark.parametrize("c", [Caso(nv=None), Caso(vv=None), Caso(nv=None, vv=None)])
def test_painel_pendente_nao_equivale_a_corte_zero(c):
    p = Entrada(casos=(c,), travado=True)
    assert abrir(salvar(p))[0] == p
    (r,) = calcular(p)
    assert "Painel · cisalhamento" not in uma(p)
    assert len(r.pendencias) == 1 and "Painel" in r.pendencias[0]
    assert "Painel · cisalhamento" in uma(replace(p, casos=(Caso(nv=0, vv=0),)))


def test_contencao_relativa_e_compressoes():
    p = Entrada()
    assert calcular(p)[0].pendencias
    assert not calcular(replace(p, travado=True))[0].pendencias
    assert not calcular(replace(p, i=0, casos=(Caso("T", -80, 0, 0),)))[0].pendencias
    assert not calcular(replace(p, lb=1200))[0].pendencias
    assert not any("Flambagem" in j for j in uma(replace(p, lb=1200)))


@pytest.mark.parametrize("rot,lim", [("livre", 1.7), ("impedida", 2.3)])
def test_dispensa_estrita_no_limite(rot, lim):
    L = 170 * 100 / (4.3 * lim)
    p = Entrada(lb=L, rotacao=rot, enrijecer=False)
    nome = "Flambagem lateral da alma · rotação " + rot
    assert nome in uma(p)
    assert nome not in uma(replace(p, lb=L - 0.001))
    assert nome in uma(replace(p, lb=L + 0.001))
    assert nome in uma(replace(p, rotacao="incerta"))


@pytest.mark.parametrize("en", [True, False])
def test_alma_livre_nao_dispensa_por_ter_chapas(en):
    p = Entrada(enrijecer=en, lb=3000)
    a = uma(p)
    f = "Flambagem lateral da alma · rotação livre"
    i = "Flambagem lateral da alma · rotação impedida"
    assert a[f].rd == pytest.approx(35.240942761)
    assert a[i].rd == pytest.approx(74.360687687)
    assert a[f].u == pytest.approx(1.699785858)
    assert not a[f].info
    assert uma(replace(p, abaixo_mr=True))[f].rd == pytest.approx(2 * a[f].rd)
    assert f not in uma(replace(p, lb=2100)) and i in uma(replace(p, lb=2100))


def test_par_e_faixa_de_alma_somente_com_rotacao_impedida():
    p = Entrada(i=0, lb=3000, rotacao="impedida", casos=(Caso("A", 110, 0, 0),))
    f = "Flambagem lateral da alma · rotação livre"
    i = "Flambagem lateral da alma · rotação impedida"
    par = "Dir. · par e faixa de alma"
    a = uma(p)
    assert a[par].sd == 55
    assert a[par].rd == pytest.approx(233.45, abs=0.01)
    assert a[i].info
    assert uma(replace(p, zona_d=1))[par].rd < a[par].rd
    assert uma(replace(p, enrijecer=False))[i].sd == 110
    assert uma(replace(p, rotacao="incerta"))[f].u > 1
    assert par not in uma(replace(p, rotacao="livre"))


@pytest.mark.parametrize("perna,u", [(5, 1.064133507), (6, 0.886777923)])
def test_solda_da_alma_pela_secao_ligada(perna, u):
    p = Entrada(
        pilar=perfis()["HP 200 x 53,0 (H)"],
        viga=perfis()["W 250 x 89,0 (H)"],
        enrijecer=False,
        i=0,
        dm=9,
        da=perna,
        casos=(Caso("S", 0, 120, 75),),
        travado=True,
    )
    assert uma(p)["Alma · garganta"].u == pytest.approx(u)


def test_interacao_linearizada_e_separacao_das_cargas():
    assert interacao(0, 0, 0) == 0
    assert interacao(0.5, 0.25, 0.25) == pytest.approx(1)
    p = Entrada(casos=(Caso("F", 90, -45, -9, 400, 30),), travado=True)
    assert uma(p)["Chapa · interação no recorte"].u == pytest.approx(1.01801, abs=1e-5)
    assert uma(p)["Painel · cisalhamento"].rd == uma(replace(p, enrijecer=False))["Painel · cisalhamento"].rd


@pytest.mark.parametrize("det", [False, True])
def test_falha_sem_reforco_separada_da_tabela_mas_ativa_ao_retirar_chapas(det):
    # Força localizada de tração acima de 53 kN na mesa direita.
    p = Entrada(casos=(Caso("B", -85, 22, -4, 90, 40),))
    for en in (True, False):
        q = replace(p, enrijecer=en)
        r = calcular(q)
        d = Document(BytesIO(gerar(q, r, None, det)))
        texto = " ".join(v.text for v in d.paragraphs)
        assert len(d.tables) == 2
        tabela = " ".join(c.text for c in d.tables[1]._cells)
        crit = "Dir. · flexão da mesa"
        assert (crit in tabela) is (not en)
        assert ("120,40%" in tabela) is (not en)
        assert ("SEM REFORÇO EXCEDE" in texto) is en
        assert ("LIMITE EXCEDIDO" in texto) is (not en)
        assert "120,40%" in texto
        assert (r[0].pior.u > 1) is (not en)
        assert r[0].pior.u == max(j.u for _, j in envoltoria(r) if not j.info)
        with pytest.raises(ValueError):
            gerar(replace(q, enrijecer=not en), r, None, det)


def test_relatorio_parcial_e_criterio_ativo_excedido():
    p = Entrada(casos=(Caso("Momento", 0, 0, 28),))
    r = calcular(p)
    assert r[0].pior.u > 1
    d = Document(BytesIO(gerar(p, r, None)))
    texto = " ".join(v.text for v in d.paragraphs)
    assert "Resultado parcial" in texto and "LIMITE EXCEDIDO" in texto
    assert "Flambagem lateral da alma" in texto
    assert r[0].pior.nome in texto


@pytest.mark.parametrize("com_chapas", [True, False])
@pytest.mark.parametrize(
    "caso,refs",
    [
        (
            Caso("A", 60, 12, 6, 30, -20),
            (0.54421673, 0.28761815, 0.24655804, 1.69978586, 0.65579722, 0.6959381862),
        ),
        (Caso("B", -85, 22, -4, 90, 40), (0.57977167, 0.28363282, 0.14715850, 0.0, 0.69864198, 0.7414054451)),
        (
            Caso("C", 0, 0, 12, 0, 0),
            (0.55688019, 0.33138198, 0.37875249, 1.73933841, 0.67105706, 0.7121320695),
        ),
        (
            Caso("D", 150, 0, 0, 40, -70),
            (0.67800163, 0.29536542, 0.02859548, 4.23528904, 0.81701197, 0.8670207946),
        ),
        (
            Caso("E", 0, -100, 0, 140, -10),
            (0.04520011, 0.38259538, 0.03104873, 0.28235260, 0.05446746, 0.0578013863),
        ),
        (
            Caso("F", 90, -45, -9, 400, 30),
            (0.84480116, 0.45249528, 0.23907040, 2.66823209, 1.01801034, 1.0803221527),
        ),
    ],
)
def test_matriz_w200(caso, refs, com_chapas):
    """Referências por equilíbrio matricial e quadratura de Gauss de oito linhas.

    R03. Última coluna recalculada independentemente para o fluxo linear.
    Com L = b − c, resolver q₁ L + q₂ L = Pcp e
    q₁ L(c + L/3) + q₂ L(c + 2L/3) = Vcp H, por filete.
    Combinar o maior módulo com Vcp/(2L) na mesma extremidade.
    """
    j = uma(Entrada(enrijecer=com_chapas, lb=3000, rotacao="livre", casos=(caso,)))
    lat = j.get("Flambagem lateral da alma · rotação livre")
    obs = [j[n].u for n in ("Mesa interna · garganta", "Alma · garganta", "Painel · cisalhamento")]
    obs.append(lat.u if lat else 0.0)
    if com_chapas:
        obs.extend([j["Chapa · interação no recorte"].u, j["Par · metal-base junto à mesa"].u])
    assert obs == pytest.approx(refs[: len(obs)], abs=1e-8)
