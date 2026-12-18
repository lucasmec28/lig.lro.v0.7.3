"""Faixas de extremidade, transferência geométrica e sugestões de oficina."""

import math
from dataclasses import replace

import pytest
from joelho.calculo import calcular
from joelho.geometria import alertas, fora_do_dominio, rec, zona, zonas_compativeis
from joelho.modelo import ACOS, Caso, Entrada, perfis


def _sugerir(p):
    r = rec(p)
    assert r["sugestao_valida"]
    return replace(p, t=r["t"], b=r["b"], c=r["c"], de=r["de_rec"], dm=r["dm_rec"], da=r["da_rec"])


def test_faixas_incompativeis_preservam_diagnostico():
    p = Entrada(
        i=0,
        viga=perfis()["W 310 x 21,0"],
        zona_e=0,
        zona_d=7,
        da=4,
        travado=True,
        enrijecer=False,
        casos=(Caso("NM", 90, 0, -8, 0, 0),),
    )
    # eD < 57 e z = 194,8 não permitem eE > 303.
    for q in (p, replace(p, zona_e=7, zona_d=0)):
        assert not zonas_compativeis(q)
        assert fora_do_dominio(q)
        assert any("Faixas de extremidade incompatíveis" in v for v in calcular(q)[0].avisos)
    real = replace(p, zona_e=1)
    assert zonas_compativeis(real)
    assert not fora_do_dominio(real)
    j = next(j for j in calcular(real)[0].itens if j.nome == "Esq. · escoamento da alma")
    assert j.u == pytest.approx(1.113, abs=0.0001)


def test_igualdade_entre_faixas_exige_fronteiras_inclusivas():
    g = Entrada().viga
    # Para esta viga, eE > 200 e eD < 52 precisam de z estritamente maior que 148.
    a = replace(g, d=158, tf=10)
    p = Entrada(pilar=a, i=0, zona_e=0, zona_d=7)
    assert p.z == 148
    assert not zonas_compativeis(p)
    assert zonas_compativeis(replace(p, pilar=replace(a, d=158.01)))
    # Se 10 tf > d, eE >= 10tf e eD <= d podem estar exatamente nos dois limites.
    g = replace(g, tf=21)
    a = replace(a, d=20)
    p = replace(p, pilar=a, viga=g, zona_e=zona(g, 210), zona_d=zona(g, 200))
    assert p.z == 10 and zonas_compativeis(p)
    assert not zonas_compativeis(replace(p, pilar=replace(a, d=19.99)))


def test_ausencia_de_sobreposicao_so_afeta_o_reforco():
    p = Entrada(
        i=0,
        pilar=perfis()["W 360 x 39,0"],
        viga=perfis()["HP 250 x 62,0 (H)"],
        b=120,
        c=60,
        t=16,
        dm=9,
        da=5,
        de=8,
        travado=True,
        casos=(Caso("M", 0, 0, 80, 0, 0),),
    )
    # Semilargura de 64 mm e início do filete a 65,25 mm do eixo da alma.
    assert rec(p)["sobreposicao"] == 0
    assert fora_do_dominio(p)
    assert any("Sem sobreposição transversal" in v for v in calcular(p)[0].avisos)
    assert fora_do_dominio(replace(p, c=58.75))
    assert not fora_do_dominio(replace(p, c=20))
    assert rec(replace(p, c=20))["sobreposicao"] == pytest.approx(38.75)
    assert any("Sobreposição parcial" in v for v in alertas(replace(p, c=20)))
    sem = replace(p, enrijecer=False)
    assert not fora_do_dominio(sem)
    assert not any("sobreposição transversal" in v for v in alertas(sem))
    assert rec(Entrada())["sobreposicao"] == 32


@pytest.mark.parametrize(
    "nome,aco,t",
    [
        ("W 200 x 52,0 (H)", "ASTM A36", 8),
        ("W 460 x 97,0*", "ASTM A36", 12.7),
        ("W 530 x 72,0", "ASTM A36", 6.3),
        ("W 530 x 72,0", "ASTM A572 Gr. 50", 8),
    ],
)
def test_espessura_de_oficina_inclui_alinhamento_e_esbeltez(nome, aco, t):
    g = perfis()[nome]
    p = Entrada(pilar=g, viga=g, aco_chapa=aco, i=10)
    q = _sugerir(p)
    assert q.t == t
    assert not fora_do_dominio(q)
    assert rec(q)["tmin"] == max(g.tf / 2, q.b / 16)


def test_sem_opcao_de_oficina_conserva_espessura_informada():
    p = Entrada(viga=perfis()["W 610 x 217,0*"], t=14.5)
    r = rec(p)
    assert not r["sugestao_valida"] and r["t"] == p.t
    assert any(r["motivo_sugestao"] in v for v in alertas(p))


@pytest.mark.parametrize("i", [0, 10])
@pytest.mark.parametrize("aco", list(ACOS))
def test_varredura_de_sugestoes_entre_perfis_compativeis(i, aco):
    sem_opcao = com_opcao = 0
    for g in perfis().values():
        for a in perfis().values():
            if a.bf > g.bf:
                continue
            p = Entrada(pilar=a, viga=g, aco_chapa=aco, i=i)
            r = rec(p)
            if not r["sugestao_valida"]:
                sem_opcao += 1
                assert any(r["motivo_sugestao"] in v for v in alertas(p))
                continue
            q = _sugerir(p)
            com_opcao += 1
            assert not fora_do_dominio(q)
            assert 0.60 * q.b * (g.d - 2 * g.tf) / (g.d - 2 * g.tf - q.c) <= (a.bf - g.tw) / 2
            assert q.t >= max(g.tf / 2, q.b / 16)
            assert g.bf / 3 <= q.b + g.tw / 2 <= g.bf / 2
            assert q.b / q.t <= 0.56 * math.sqrt(200000 / ACOS[aco][0])
            assert a.tf / 2 <= q.t * math.cos(q.alfa) <= 2 * a.tf
    assert com_opcao and sem_opcao
