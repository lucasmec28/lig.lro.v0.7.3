"""Conferência do quadro W250 e dos avisos de referência, sem recalcular o MEF."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest

from w250.dados import adicionais, casos_integral, ler
from w250.modelo.ancoragem import avaliar


CAMINHO = Path(__file__).resolve().parents[1] / "base_analitica_overlay/lro/base_medidas.py"
spec = spec_from_file_location("medidas_r20", CAMINHO)
m = module_from_spec(spec)
spec.loader.exec_module(m)


def detalhe(k="Bt44_5", **fuste):
    obj = ler(k)
    return m.a11(obj, avaliar(obj, **fuste))


def quadro(v):
    return {linha[0]: linha[1:] for linha in m.linhas(v)}


@pytest.mark.parametrize("caso,bb,nb,furo,arruela,en", [
    ("BD32", 590, 1100, "50", "75 × 9,5", "60"),
    ("Bt44_5", 640, 1300, "60", "90 × 9,5", "70"),
    ("BD44", 770, 1600, "70", "100 × 12,5", "80"),
])
def test_tabela_corrigida_usa_placa_adotada_e_nao_troca_detalhe(caso, bb, nb, furo, arruela, en):
    v = detalhe(caso)
    q = quadro(v)
    assert m.minimos_bloco(v) == (bb, nb, nb)
    assert q["Furo da placa · Ø"][-1] == furo
    assert q["Arruela · lado × t"][-1] == arruela
    assert q["Graute · eₙ"][-1] == en
    assert q["Furo da arruela · Ø"][0] == "—"
    assert q["Filete · mesa"][1:3] == ("6", "11,5")
    assert q["Filete · alma"][1:3] == ("5", "6,1")
    assert "Gr. 55" in m.notas(v)[0]
    assert "um passe" in m.notas(v)[1]
    assert all(s in " ".join(m.notas(v)) for s in m.avisos_estudo(v))


def test_dimensoes_alertas_e_associacao_entre_altura_e_nb():
    v = detalhe(by=1500, h=1350, fck=22, graute=44)
    assert m.minimos_bloco(v) == (640, 1300, 1500)
    assert quadro(v)["Graute (MPa)"][1] == "44"
    assert quadro(v)["Eixos haste–barra · dₐ"][2] == "278"
    assert "610 mm" in m.notas(v)[3]
    texto = " ".join(m.avisos_estudo(v))
    for parte in ["em Ab.", "25 MPa", "50 / 60", "75 × 12,5 / 90 × 9,5", "graute 60 / 70"]:
        assert parte in texto
    assert "em Nb" not in texto
    assert not m.avisos_estudo(detalhe("BD32", by=1100, h=1100))


def test_espessura_resistencia_e_comprimento_da_solda_sao_distintos():
    v = detalhe("BJ", fck=30, graute=50)
    assert "54,2 mm" in m.notas(v)[1]
    assert "40 mm" in m.notas(v)[1]
    assert "abaixo do mínimo" in m.notas(v)[2]
    assert "60 MPa" in m.notas(v)[2]
    assert "60 / 70" in m.notas(v)[4]
    assert "59,2 mm" in m.notas(detalhe("Bt32"))[1]


def test_os_73_detalhes_preservam_a_geometria_e_a_memoria():
    for k in casos_integral() + list(adicionais()):
        v = detalhe(k)
        antes = v.copy()
        assert len(m.notas(v)) == 6
        assert len(m.linhas(v)) == 27
        assert m.avisos_estudo(v)
        assert v == antes
