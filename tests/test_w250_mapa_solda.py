"""Conferência dos mapas de filetes e das partes com penetração total."""
from io import BytesIO
from math import hypot

from PIL import Image
import pytest
from w250.dados import adicionais, casos_integral, ler, novos
from w250.mapa_solda import _faixas_pt, _leitura, critico, figura, selecoes
from w250.modelo.soldas import incorporar


def test_mapa_solda_campanha():
    casos = casos_integral() + list(adicionais())
    assert len(casos) == 73
    for k in casos:
        obj = incorporar(ler(k))
        dados, faixas, det, ur = _leitura(obj)
        assert len(faixas) == len(dados) == 8
        assert set(selecoes(obj)) == set(dados)
        assert critico(obj) == obj["soldas"]["cordao_local"]
        assert dados[critico(obj)]["Utracao"] == pytest.approx(obj["soldas"]["Uloc"])
        assert det["cordao"] == obj["resumo"]["cordao"]
        assert max(ur) == pytest.approx(det["Ulinha"])
        assert sum(len(e) for e, _ in faixas.values()) == 172
        for nome, (est, bordas) in faixas.items():
            c = dados[nome]
            assert bordas[0] == 0 and bordas[-1] == c["compr_mm"]
            assert max(e["Uq"] for e in est) == pytest.approx(c["Uq"])
            assert max(e["Umax"] for e in est) == pytest.approx(c["Utracao"])
            for e, a, b in zip(est, bordas, bordas[1:]):
                assert b-a == pytest.approx(e["Ltrib"])
                q = hypot(e["qx"], e["qy"], e["qz"])
                assert q == pytest.approx(c["qrd_kN_mm"]*e["Uq"])


@pytest.mark.parametrize("caso,linear,local,outros", [
    ("B170", "ExtS", "ExtS", ("IntSD", "AlmaD")),
    ("Vx20", "AlmaD", "IntNE", ("AlmaD", "ExtS")),
])
def test_mapa_solda_escolha_e_criticos_distintos(caso, linear, local, outros):
    obj = incorporar(ler(caso))
    assert obj["resumo"]["cordao"] == linear
    assert obj["soldas"]["cordao_local"] == local
    imgs = [figura(obj, None, nome) for nome in (None, local, *outros)]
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


@pytest.mark.parametrize("modo,opcoes", [
    ("mista", {"Mesa S", "Mesa N", "AlmaE", "AlmaD"}),
    ("total", {"Mesa S", "Mesa N", "Alma"}),
])
def test_mapa_das_partes_com_penetracao(modo, opcoes):
    exemplos = [k for k, v in novos().items() if v["resumo"]["solda"] == modo]
    assert exemplos
    obj = incorporar(ler(exemplos[0]))
    assert set(selecoes(obj)) == opcoes
    indices = {c["cordao"]: c["Utracao"] for c in obj["cordoes"]}
    for parte in obj["penetracao"]["partes"]:
        faixas, bordas = _faixas_pt(parte)
        assert bordas[0] == 0 and bordas[-1] == parte["comprimento_mm"]
        assert all(a < b for a, b in zip(bordas, bordas[1:]))
        # A interação deve considerar as duas componentes do mesmo ponto,
        # sem receber o pico bruto, que é sensível ao refino da malha.
        u = max(hypot(p["sigma_MPa"]/(250/1.1), p["tau_MPa"]/(150/1.1))
                for p in parte["estacoes"])
        assert max(f["Umax"] for f in faixas) == pytest.approx(u)
        assert parte["U_pico_pt"] == pytest.approx(max(p["U_pico_pt"] for p in parte["estacoes"]))
        indices[parte["nome"]] = u
    assert indices[critico(obj)] == pytest.approx(max(indices.values()))
    imagens = {nome: figura(obj, None, nome) for nome in opcoes}
    assert len(set(imagens.values())) == len(opcoes)
    assert figura(obj, None) == imagens[critico(obj)]
    with pytest.raises(ValueError):
        figura(obj, None, "ExtS")
    obj["penetracao"]["partes"].pop()
    with pytest.raises(ValueError):
        figura(obj, None)
