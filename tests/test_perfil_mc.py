"""Geometria comum à prévia, às recomendações e às memórias da base 3D."""
from io import BytesIO

from docx import Document
import pytest

from base_analitica_overlay.lro import base_medidas as medidas, base_w250_mc as mc
from w250.modelo.geometria import geometria


def _entrada(raio=14., solda="filetes"):
    perfil = dict(nome="I de teste", d=320., bf=220., tw=11., tf=18., r=raio)
    resumo = dict(perfil=perfil, tipo="D38", diametro=38.1, t=32., malha="J",
                  solda=solda, d=10., alma=6., recuo=5., furo=50., arruela=75.,
                  ta=12.5, hef=400., graute=60.)
    obj = dict(resumo=resumo, hastes=[dict(x_mm=160., y_mm=-215.)])
    painel = dict(bx=950., by=1100., h=1200., ex=15., ey=-25., fck=25., fc_aci=25.)
    return resumo, medidas.a11(obj, dict(painel=painel, graute_MPa=50.))


def test_quadro_de_medidas_e_filetes_com_raio_maior():
    _, v = _entrada()
    q = {linha[0]: linha[1:] for linha in medidas.linhas(v)}
    assert q["Placa B · x"][:2] == ("420", "245")
    assert q["Placa L · y"][0] == "530"
    assert q["Borda x / y · a₁"][0] == "50 / 50"
    assert q["Passo em x · a₂"][0] == "320"
    assert q["Eixo à mesa em y"][0] == "55"
    assert q["Filete · mesa"][1:3] == ("6", "16,5")
    assert q["Filete · alma"][1:3] == ("5", "9,5")
    assert (v["m_xm"], v["m_xp"], v["m_ym"], v["m_yp"]) == (280., 250., 260., 310.)
    assert v["menores"] == {"f": 84.5, "w": 254.}
    texto, avisos = medidas.conferencia_solda(v)
    assert "Raio de 14 mm" in texto and "afastamento de 15 mm" in texto
    assert not avisos


@pytest.mark.parametrize("raio,trecho", [(0., 262), (8., 262), (14., 254)])
def test_comprimentos_de_penetracao_e_reserva_na_raiz(raio, trecho):
    _, v = _entrada(raio, "total")
    texto, avisos = medidas.conferencia_solda(v)
    assert f"220 mm por mesa e {trecho} mm de alma" in texto and not avisos
    assert v["menores"] == {}


@pytest.mark.parametrize("curta", [False, True])
def test_secao_e_ressalva_na_abertura_e_no_rodape(curta):
    r, _ = _entrada()
    g = geometria(r["perfil"], r["tipo"])
    doc = mc._doc(curta, "Teste", g, em_estudo=True)
    mc._identificar_secao(doc, r, g)
    out = BytesIO()
    doc.save(out)
    doc = Document(out)
    assert doc.core_properties.title == "Placa de base I de teste"
    texto = "\n".join(p.text for p in doc.paragraphs)
    assert "Estudo sem liberação para projeto" in doc.sections[0].footer.paragraphs[0].text
    assert "Estudo sem liberação para projeto" in texto
    assert "I de teste A572 Gr. 50" in texto and "420 × 530 × 32 mm" in texto
    assert all(t in texto for t in ("Altura 320 mm", "Mesas 220 × 18 mm", "Alma 11 mm", "Raio 14 mm"))
    assert "W 250" not in texto
