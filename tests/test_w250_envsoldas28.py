"""A rigidez de referência não pode ocultar excesso em outro apoio deformável."""
from io import BytesIO
import json

from docx import Document
import pytest

from base_analitica_overlay.lro.base_w250_mc import word
from w250.dados import ler
from w250.figuras import gerar
from w250.modelo.ancoragem import avaliar
from w250.modelo.premissas import memoria
from w250.sensibilidade import integrar, salvo


FUSTE = dict(bx=750., by=900., h=900., fck=25.)


def _caso(nome):
    rigido = ler(nome)
    return integrar(rigido, salvo(rigido, FUSTE), FUSTE)


def test_excesso_fora_da_rigidez_nominal_nas_memorias():
    caso = _caso('C400_11_6')
    sol = caso['soldas']
    assert sol['Uloc'] == caso['resumo']['Utr'] == pytest.approx(.97435, abs=1.e-5)
    assert sol['rever_envoltoria'] and sol['grupos_rever'] == ['mesas']
    assert 'Uloc 1,125 em 0,5 k₀' in sol['status']
    assert 'Rever mesas' in sol['orientacao']
    assert json.loads(json.dumps(caso, allow_nan=False))['soldas'] == sol
    anc = avaliar(caso, **FUSTE)
    figuras = gerar(caso, anc)
    textos = [memoria(caso, anc)]
    for curto in (True, False):
        doc = Document(BytesIO(word(caso, anc, curta=curto, figuras=figuras)))
        textos.append(' '.join(p.text for p in doc.paragraphs))
    for texto in textos:
        assert sol['status'] in texto and sol['orientacao'] in texto
        assert 'Filetes sem excesso' not in texto


def test_criterios_independentes_e_apoio_rigido_separado():
    # No apoio rígido a alma governa. Os quatro deformáveis exigem rever só as mesas.
    assert ler('C1_10_8')['soldas']['grupos_rever'] == ['alma']
    sol = _caso('C1_10_8')['soldas']
    assert sol['grupos_rever'] == ['mesas']
    assert 'Uq 1,308' in sol['status'] and 'Uloc 1,873' in sol['status']
    pt = _caso('C1_Mista')['soldas']
    assert pt['rever_envoltoria'] and 'UPT 1,346 em 0,5 k₀' in pt['status']
    assert not pt['grupos_rever'] and 'Penetração total em revisão' in pt['status']
    sem_excesso = _caso('C400_44_11_6')['soldas']
    assert not sem_excesso.get('rever_envoltoria') and not sem_excesso['grupos_rever']
    assert 'Filetes sem excesso' in sem_excesso['status']


def test_mapa_nominal_nao_esconde_os_demais_controles():
    from w250.modelo.premissas import excessos_fora_do_nominal
    # Índices aproximados de A4. O valor rígido não integra a envoltória.
    estudo = dict(linhas=[
        dict(fator=None, VM=2., Umetal=2., Uel=2.),
        dict(fator=.5, VM=1.1474, Umetal=1.05351, Uel=.0286),
        dict(fator=1., VM=.871, Umetal=.911, Uel=.02),
        dict(fator=2., VM=.647, Umetal=.795, Uel=.023),
        dict(fator=4., VM=.484, Umetal=.713, Uel=.026),
    ])
    txt = excessos_fora_do_nominal(estudo)
    assert "chapa 1,147 em 0,5 k₀ e metal-base 1,054 em 0,5 k₀" in txt
    assert "haste" not in txt
    estudo["linhas"][1].update(VM=1., Umetal=1.)
    assert not excessos_fora_do_nominal(estudo)
    estudo["linhas"][-1]["Uel"] = 1.0001
    assert "haste > 1,000 em 4 k₀" in excessos_fora_do_nominal(estudo)
