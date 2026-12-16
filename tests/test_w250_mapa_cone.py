"""Conferência geométrica independente e renderização da planta de tração."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

from PIL import Image
import pytest

from w250.dados import ler, casos_integral, adicionais
from w250.mapa_cone import _geometria, figura
from w250.modelo.ancoragem import avaliar, cenarios


def test_projecoes_campanha():
    ids = casos_integral() + list(adicionais())
    assert len(ids) >= 73
    for nome in ids:
        obj = ler(nome)
        for bx, by, ex, ey in cenarios.values():
            anc = avaliar(obj, bx, by, ex=ex, ey=ey)
            for sub in (False, True):
                g, hastes, quad, partes = _geometria(obj, anc, sub)
                if not g:
                    assert not quad and not partes
                    continue
                assert len(quad) == len(g["hastes"])
                assert len(hastes) == 4
                for (a,b,c,d), j in zip(quad, g["hastes"]):
                    haste = next(h for h in obj["hastes"] if h["haste"] == j)
                    assert (a+b)/2 == pytest.approx(haste["x_mm"]+ex)
                    assert (c+d)/2 == pytest.approx(haste["y_mm"]+ey)
                    assert b-a == pytest.approx(3*g["hef_calc_mm"])
                    assert d-c == pytest.approx(b-a)
                # Após recorte, os cantos devem coincidir com os usados pelo motor.
                recortes = sorted((max(-bx/2,a),min(bx/2,b),max(-by/2,c),min(by/2,d))
                                  for a,b,c,d in quad)
                for z, esperado in zip(recortes,sorted(g["projecoes_mm"])):
                    assert z == pytest.approx(esperado)
                assert all(1 <= n <= g["n"] for _,_,_,_,n,_ in partes)
                assert sum((b-a)*(d-c) for a,b,c,d,_,ok in partes if ok) == pytest.approx(g["ANc_mm2"])


def test_subgrupo_e_recorte():
    obj = ler("Bt32")
    anc = avaliar(obj,700,800)
    g, _, _, partes = _geometria(obj,anc)
    assert g["hastes"] == [1,2,3,4]
    assert {n for *_,n,ok in partes if ok} == {1,2,4}
    assert sum((b-a)*(d-c) for a,b,c,d,_,ok in partes if not ok) == pytest.approx(21000)
    assert _geometria(obj,anc,True)[0]["hastes"] == [1,4]
    assert figura(obj,anc,True) != figura(obj,anc)
    anc["painel"]["grupo"]["ANc_mm2"] -= 1
    with pytest.raises(ValueError, match="diverge"):
        figura(obj,anc)


def test_excentricidade_sem_tracao_e_vistas_parciais():
    obj = ler("Mx15")
    for h in obj["hastes"]:
        h["T_kN"] = 0.
    anc = avaliar(obj,50000,500,ex=-24000)
    assert not _geometria(obj,anc)[0]
    with Image.open(BytesIO(figura(obj,anc))) as im:
        assert im.format == "PNG" and im.size == (1716,880)
        im.verify()
    normal = ler("Bt32")
    ex = avaliar(normal,400,80000,ey=-39000)
    with ThreadPoolExecutor(2) as pool:
        a, b = pool.map(lambda _: figura(normal, ex), range(2))
    assert a == b and a != figura(normal,avaliar(normal))
