"""R31. A pressão deve vir do campo da solução, sem alisamento."""
import json

import numpy as np
import pytest

from w250.dados import acervo29, ler
from w250.modelo.pressao31 import verificar
from w250.sensibilidade import disponiveis, salvo


def _caso(p, area=(1., 1., 1., 1.), xy=((0, 0), (2, 0), (2, 2), (0, 2)),
          elementos=((0, 1, 2, 3),)):
    p, area = np.array(p, float), np.array(area, float)
    f = p*area
    c = f.sum()/1000
    centro = (f @ xy/f.sum()).tolist() if f.sum() > .01 else None
    return dict(resumo=dict(k_N_mm3=2., C=c),
                apoio=dict(k_N_mm3=2., C_kN=c, centro_mm=centro, pico_MPa=p.max(),
                           area_bruta_menos_furos_mm2=area.sum(),
                           area_ativa_mm2=area[f > 1.e-4].sum()),
                campos=dict(xy_mm=xy, elementos=elementos, p_MPa=p.tolist(),
                            dz_mm=(-p/2).tolist(), area_mm2=area.tolist()))


def test_centro_ponderado_e_pico_sem_redistribuicao():
    obj = _caso([8, 2, 0, 0], [1, 3, 3, 1])
    z = verificar(obj, 5)
    assert z["estado"] == "rever_pressao" and z["automatico"] is False
    assert z["pico_MPa"] == 8 and z["Upico"] == 1.6
    q, = z["regioes"]
    assert z["regiao_critica"] == q["id"] == 1
    assert q["centro_mm"] == pytest.approx([12/14, 0])
    assert q["C_kN"] == .014 and q["area_mm2"] == 4
    assert q["media_MPa"] == 3.5 and q["Umedia"] == .7
    assert verificar(obj, 8)["estado"] == "sem_excesso"


def test_diagonal_nao_e_aresta_e_residuo_nao_une_regioes():
    z = verificar(_caso([3, 1.e-4, 6, 0]), 5)
    assert z["residuo_N"] == pytest.approx(1.e-4)
    assert z["area_mm2"] == 2 and z["C_kN"] == pytest.approx(.0090001)
    assert [q["C_kN"] for q in z["regioes"]] == [.003, .006]
    assert z["regiao_critica"] == 2
    assert len(verificar(_caso([3, 1.1e-4, 6, 0]), 5)["regioes"]) == 1


def test_sem_pontes_atraves_do_furo():
    # O quadrilátero central da grade está ausente. Os nós ativos ocupam
    # dois bordos opostos com nós inativos entre eles nos outros bordos.
    xy = [(x, y) for y in range(5) for x in range(5)]
    elementos = [(i, i+1, i+6, i+5) for i in range(25)
                 if i < 20 and i % 5 < 4 and i not in (6, 7, 11, 12)]
    # O nó interno 12 inexiste na malha da chapa.
    del xy[12]
    elementos = [[i if i < 12 else i-1 for i in e] for e in elementos]
    p = [3 if y == 2 and x in (1, 3) else 0 for x, y in xy]
    z = verificar(_caso(p, [1]*len(xy), xy, elementos), 5)
    assert [q["centro_mm"] for q in z["regioes"]] == [[1., 2.], [3., 2.]]


def test_zero_e_campos_ausentes():
    obj = _caso([0]*4)
    z = verificar(obj, 5)
    assert z["estado"] == "sem_contato" and z["Upico"] == 0 and not z["regioes"]
    obj = _caso([2]*4)
    del obj["campos"]
    z = verificar(obj, 5)
    assert z["estado"] == "sem_campo" and z["pico_MPa"] is z["Upico"] is None
    z = verificar(ler("Mx15"), 5)
    assert z["estado"] == "rigido" and z["pico_MPa"] is z["Upico"] is None
    assert z["automatico"] is False


@pytest.mark.parametrize("alterar", [
    lambda o: o["apoio"].update(C_kN=2.),
    lambda o: o["resumo"].update(C=3.),
    lambda o: o["apoio"].update(k_N_mm3=3.),
    lambda o: o["apoio"].update(centro_mm=[1., 1.]),
    lambda o: o["apoio"].update(area_ativa_mm2=99.),
    lambda o: o["campos"].update(elementos=[[0, 1, 2, 4]]),
    lambda o: o["campos"].update(elementos=[[0, 1, 3, 2]]),
    lambda o: o["campos"].update(dz_mm=[0.]*4),
    lambda o: o["campos"].update(area_mm2=[-1.]*4),
    lambda o: o["campos"].update(p_MPa=[float("nan")]*4),
    lambda o: o["campos"].update(p_MPa=[-1.]*4),
])
def test_dados_incompativeis(alterar):
    obj = _caso([5, 6, 3, 0])
    alterar(obj)
    with pytest.raises(ValueError):
        verificar(obj, 5)


@pytest.mark.parametrize("limite", [0, -1, float("inf"), float("nan"), None])
def test_referencia_invalida(limite):
    with pytest.raises(ValueError):
        verificar(_caso([0]*4), limite)


def test_dez_series_e_dois_caminhos_de_corte():
    limite = .85*25/1.4
    nomes = disponiveis()
    assert len(nomes) == 10
    for nome in [*nomes, "solta", "soldada"]:
        base = ler(nome) if nome in nomes else acervo29(nome)
        pacote = salvo(base, dict(h=900., fck=25.))
        assert len(pacote["solucoes"]) == 4
        n = 4 if nome.startswith("T1") else 2 if nome in ("Bt44_5", "solta", "soldada") else 1
        for obj in pacote["solucoes"]:
            z = verificar(obj, limite)
            assert json.dumps(z, allow_nan=False) and z["automatico"] is False
            assert z["estado"] == "sem_excesso" and len(z["regioes"]) == n
            assert z["Upico"] == pytest.approx(obj["apoio"]["pico_MPa"]/limite)
            assert z["Upico"] == max(q["Upico"] for q in z["regioes"])
            assert sum(q["C_kN"] for q in z["regioes"]) == pytest.approx(obj["resumo"]["C"])
            assert sum(q["area_mm2"] for q in z["regioes"]) == pytest.approx(z["area_mm2"])
            momento = sum(q["C_kN"]*np.array(q["centro_mm"]) for q in z["regioes"])
            assert momento/z["C_kN"] == pytest.approx(obj["apoio"]["centro_mm"], abs=1.e-9)
