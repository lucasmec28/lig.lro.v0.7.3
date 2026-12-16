"""Controles de equilíbrio, resistência e interface da base W sem enrijecedores."""
import json
from io import BytesIO
from pathlib import Path

import numpy as np
import pytest
from docx import Document
from streamlit.testing.v1 import AppTest

from w250.dados import casos, casos_integral, ler
from w250.modelo.ancoragem import avaliar as ancoragem
from w250.modelo.premissas import memoria
from w250.modelo.soldas import incorporar as leitura_elastica
from w250.modelo.redistribuicao import TAU_MPA, avaliar, campo, incorporar


@pytest.mark.parametrize("i", range(5))
def test_limites_exatos(i):
    # Força pura nos três eixos e momentos puros nos dois eixos da face.
    b = np.eye(6)[i]
    lo, hi, t, linear = campo(b, .12)
    assert lo == pytest.approx(1., abs=1.e-8)
    assert hi == pytest.approx(1., abs=2.e-6)
    assert linear == pytest.approx(1. if i < 3 else 1.5)
    assert t.shape == (24, 24, 3)


def test_forca_normal_e_flexao():
    # Blocos complementares a ±τ. M/Mpl = 1 − (N/Npl)².
    for x in (0., .25, .5, .75, 1.):
        lo, hi, _, _ = campo([0, 0, x, 0, 1-x*x, 0], .07)
        assert lo <= 1+1.e-8 and hi >= 1-1.e-8 and hi-lo < .0025


def test_vetor_espacial_independente():
    a, L, n = 6., 92., 24
    b = np.array([.82, -.31, .29, -.45, .58, .24])
    lo, hi, t, linear = campo(b, a/L, n)
    assert 0 < lo <= hi < linear
    # Integral das 6 ações em dimensões físicas e comparação a escala negativa.
    s = (np.arange(n)+.5) / n - .5
    X, Y = np.meshgrid(L*s, a*s)
    pos = np.stack([X, Y, X*0], axis=2)
    ref = TAU_MPA * a * L
    F = t * ref / n**2
    np.testing.assert_allclose(F.sum((0,1)), b[:3]*ref, atol=1.e-8)
    np.testing.assert_allclose(np.cross(pos,F).sum((0,1)), b[3:]*[a,L,L]*ref/4, atol=1.e-7)
    li, ls, tt, _ = campo(-3.5*b, a/L, n)
    np.testing.assert_allclose([li,ls], 3.5*np.array([lo,hi]), rtol=1.e-7)
    np.testing.assert_allclose(tt, -3.5*t, atol=1.e-6)


@pytest.mark.parametrize("b,r", [([0]*5, .1), ([1]*6, 0), ([float('nan')]*6, .1)])
def test_dados_invalidos(b,r):
    with pytest.raises(ValueError):
        campo(b, r)


def test_bloquear_dados_incompativeis():
    assert set(casos()) - set(casos_integral()) == {"C1ct"}
    with pytest.raises(ValueError, match="contato direto"):
        incorporar(ler("C1ct"))
    for chave in ["Fx_kN", "My_kNmm", "compr_mm", "qrd_kN_mm", "garganta"]:
        obj = ler("Bt32")
        obj["cordoes"][0][chave] += .5
        with pytest.raises(ValueError):
            avaliar(obj)
    obj = ler("Bt32")
    obj["cordoes"].pop()
    with pytest.raises(ValueError):
        avaliar(obj)


def test_preservar_metal_ancoragem_e_esforcos_da_campanha():
    for nome in casos_integral():
        original = ler(nome)
        obj = incorporar(original)
        red = obj["redistribuicao"]
        assert not red["automatico"] and not obj["resumo"]["automatico"]
        assert len(red["cordoes"]) == 8 and red["erroF_N"] < .1 and red["erroM_Nmm"] < 20.
        for v in red["cordoes"]:
            assert v["Ulinha"] == pytest.approx(v["qSd"]/v["qRd"])
            assert v["Ulinha"] <= v["Usup"] + 1.e-9
            assert v["Uinf"] <= v["Usup"] + 1.e-9
            assert v["erroF_kN"] < 1.e-7 and v["erroM_kNmm"] < 1.e-5
        assert all(original[k] == obj[k] for k in original)
        assert ancoragem(original) == ancoragem(obj)
        json.dumps(obj,allow_nan=False)
        # O cálculo plástico permanece reprodutível, mas o relatório vigente
        # deve descartar a leitura histórica mesmo se ela vier anexada.
        atual = leitura_elastica(obj)
        assert "redistribuicao" not in atual
        texto = memoria(atual, ancoragem(atual))
        assert atual["soldas"]["status"] in texto
        assert "Redistribuição estática" not in texto and "Usup" not in texto


def test_estado_e_linearidade():
    obj=ler("Bt32")
    v=avaliar(obj)
    assert v["estado"] == "condicionado" and v["cordao"]=="IntSD"
    assert v["Usup"] == pytest.approx(.68584338,abs=1.e-5)
    assert avaliar(ler("T1t44_5"))["estado"] == "sem_excesso"
    for fator,estado in [(1.7,"insuficiente"),(.1,"sem_excesso")]:
        escala = ler("Bt32")
        for k in ("N","Mx","My","Vx","Vy","Uq","Utr"):
            escala["resumo"][k] *= fator
        for c in escala["cordoes"]:
            for k in ("Fx_kN","Fy_kN","Fz_kN","Mx_kNmm","My_kNmm","Mz_kNmm","Uq","Utracao"):
                c[k] *= fator
        d = avaliar(escala)
        assert d["Usup"] == pytest.approx(fator*v["Usup"], abs=1.e-7)
        assert d["estado"] == estado and not d["automatico"]


def test_tela_e_memorias():
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=85).run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert all(r.key != "bb_metodo" for r in app.radio)
    app.radio(key="w250_origem").set_value("Campanha calculada").run()
    from w250.dados import acervo29
    from w250.modelo.detalhe29 import aplicar
    # O MEF da R29 resolve o corte do caso biaxial no plano de contato do furo.
    app.checkbox(key="w250_referencia").check().run()
    assert not app.exception and "C1ct" not in app.selectbox(key="w250_caso").options
    for nome in ("Bt44_5", "C1t44_5", "T1t44_5"):
        app.selectbox(key="w250_caso").select(nome).run()
        assert not app.exception
        v = aplicar(leitura_elastica(acervo29("solta") if nome=="Bt44_5" else ler(nome)))
        status = v["soldas"]["status"]
        assert app.metric[0].value == f'{v["resumo"]["Uq"]:.3f}'.replace(".",",")
        assert len(app.get("download_button"))==4
        assert any(status in x.value for x in [*app.info, *app.warning, *app.error])
        from lro.base_w250_mc import word
        for curto in (False,True):
            doc = Document(BytesIO(word(v, ancoragem(v), curta=curto)))
            txt = " ".join(p.text for p in doc.paragraphs)
            assert "Sem aprovação automática" in txt and "ABNT NBR 8800:2024" in txt
            assert "R30" in doc.sections[0].header.paragraphs[0].text
            assert "Usup" not in txt and "Uloc" in txt and status in txt
    app.radio(key="w250_origem").set_value("Nova combinação").run()
    app.radio(key="w250_presets").set_value("B").run()
    app.selectbox(key="w250_tp").select(44.5).run()
    next(b for b in app.button if b.label=="Resolver pelo MEF").click().run()
    assert not app.exception and app.metric[0].value=="1,133"
    app.number_input(key="w250_BN").set_value(-123.).run()
    assert not app.exception and len(app.get("download_button"))==1
    assert any("modificadas" in s.value for s in app.info)
