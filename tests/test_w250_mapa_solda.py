"""Controle da representação dos índices lineares calculados nos filetes."""
from io import BytesIO
from math import hypot

from PIL import Image
import pytest
from w250.dados import adicionais, casos_integral, ler
from w250.mapa_solda import _leitura, figura
from w250.modelo.redistribuicao import incorporar


def test_mapa_solda_campanha():
    casos = casos_integral() + list(adicionais())
    assert len(casos) == 73
    for k in casos:
        obj = incorporar(ler(k))
        dados, faixas, det, ur = _leitura(obj)
        assert len(faixas) == len(dados) == 8
        assert det["cordao"] == obj["resumo"]["cordao"]
        assert max(ur) == pytest.approx(det["Ulinha"])
        assert sum(len(e) for e, _ in faixas.values()) == 172
        for nome, (est, bordas) in faixas.items():
            c = dados[nome]
            assert bordas[0] == 0 and bordas[-1] == c["compr_mm"]
            assert max(e["Uq"] for e in est) == pytest.approx(c["Uq"])
            for e, a, b in zip(est, bordas, bordas[1:]):
                assert b-a == pytest.approx(e["Ltrib"])
                q = hypot(e["qx"], e["qy"], e["qz"])
                assert q == pytest.approx(c["qrd_kN_mm"]*e["Uq"])


def test_mapa_solda_escolha_e_criticos_distintos():
    obj = incorporar(ler("B170"))
    assert obj["resumo"]["cordao"] == "ExtS"
    assert obj["redistribuicao"]["cordao"] == "IntSD"
    imgs = [figura(obj, None, nome) for nome in (None, "ExtS", "IntSD", "AlmaD")]
    assert imgs[0] == imgs[1] and len(set(imgs)) == 3
    for img in imgs:
        with Image.open(BytesIO(img)) as im:
            assert im.format == "PNG" and im.size == (1700, 860)
            im.verify()


def test_mapa_solda_rejeita_faixa_faltante():
    obj = incorporar(ler("Bt32"))
    with pytest.raises(ValueError):
        _leitura(obj, "ExtD")
    obj["estacoes"].pop(2)
    with pytest.raises(ValueError):
        _leitura(obj)
    obj["resumo"]["n_est"] -= 1
    with pytest.raises(ValueError):
        _leitura(obj)
