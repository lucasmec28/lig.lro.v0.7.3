"""Regressão das projeções com uma ou mais trações próximas de zero."""
from copy import deepcopy
from itertools import combinations
import json
from math import fsum

import pytest

from w250.modelo.ancoragem import avaliar
from w250.modelo.tracao import cone


def biaxial():
    # Campo de reações de Bt44_5 com k = 40 N/mm³ da campanha R26.
    dados = [
        (120, -185, 61.12886260983204, 2.9882048892598734, -3.993998866350407),
        (-120, -185, 17.589986927192566, 3.0082965995152615, -3.995403992564089),
        (120, 185, 32.2833087206973, 2.9996857596904465, -4.000607543740476),
        (-120, 185, 1.5449849275200276e-7, 3.0038128183439583, -4.009989603098508),
    ]
    hastes = [dict(haste=i, x_mm=x, y_mm=y, T_kN=t, Vx_kN=vx, Vy_kN=vy, raiz_mm2=834.83704)
              for i, (x, y, t, vx, vy) in enumerate(dados, 1)]
    resumo = dict(hef=400., diametro=38.1, furo=50., graute=60., tipo='D38',
                  area_apoio=3.12*645.16, area_efetiva=1.405*645.16,
                  Vx=12., Vy=-16., Vmax=5.0102802381309575, Uel=.6448190019129099,
                  C=11.002158412269198, Tmax=hastes[0]['T_kN'])
    apoio = dict(C_kN=resumo['C'], centro_mm=[-137.05851304734045, 183.23919821173982],
                 area_ativa_mm2=11908.096607402245)
    return dict(hastes=hastes, resumo=resumo, apoio=apoio)


def variar(t4_N):
    """Varia T4 sem alterar os seis esforços globais."""
    obj = biaxial()
    hs = obj['hastes']
    orig = deepcopy(hs)
    delta = t4_N / 1000. - hs[3]['T_kN']
    for h, sinal in zip(hs, (1, -1, -1, 1)):
        h['T_kN'] += sinal * delta
    hs[3]['T_kN'] = t4_N / 1000.
    for eixo in (None, 'x_mm', 'y_mm'):
        assert abs(fsum((h['T_kN']-o['T_kN'])*h.get(eixo, 1.) for h, o in zip(hs, orig))) < 1.e-9
    obj['resumo']['Tmax'] = hs[0]['T_kN']
    return obj


@pytest.mark.parametrize('bx,by,referencia,envoltoria,critico,muda', [
    (700, 800, 1.062968783, 1.393074323, [1, 4], False),
    (750, 900, .920722787, 1.067340515, [1, 4], True),
    (800, 950, .820148028, .941395630, [1, 3, 4], False),
])
def test_transicao_biaxial(bx, by, referencia, envoltoria, critico, muda):
    controle = avaliar(biaxial(), bx, by)
    for obj in [biaxial(), variar(0.), variar(.000001), variar(.001)]:
        bruto = deepcopy(obj)
        a = avaliar(obj, bx, by)
        p = a['painel']
        tr = p['transicao']
        assert obj == bruto and a['corte'] == controle['corte']
        assert tr['significativas'] == p['grupo']['hastes'] == [1, 2, 3]
        assert tr['incertas'] == [4] and tr['tol_N'] == pytest.approx(.00611288626)
        assert p['critico']['hastes'] == critico
        assert tr['U_bruto'] == pytest.approx(envoltoria if obj['hastes'][3]['T_kN'] else referencia)
        assert tr['U_ref'] == tr['U_min'] == pytest.approx(referencia)
        assert p['U'] == tr['U_max'] == pytest.approx(envoltoria, abs=1.e-7)
        assert tr['muda'] is muda
        assert any('próxima de zero' in s for s in p['pendencias']) is muda
        assert [c['incluidas'] for c in tr['cenarios']] == [[], [4]]
        assert p['U_sem_subconjuntos_cone'] == max(c['U_sem_subconjuntos_cone'] for c in tr['cenarios'])
        if muda:
            assert p['U_sem_subconjuntos_cone'] == pytest.approx(1.008379002)
        assert p['critico']['T_kN'] == fsum(h['T_kN'] for h in obj['hastes'] if h['haste'] in critico)
        assert a['Ttotal_kN'] == pytest.approx(111.00215841222, abs=1.e-9)
        assert not a['automatico'] and not p['automatico']
        json.dumps(a, allow_nan=False)


def caso(forcas):
    """Casos sintéticos de seleção geométrica, sem novo MEF."""
    obj = biaxial()
    for h, t in zip(obj['hastes'], forcas):
        h['T_kN'] = t
    obj['resumo']['Tmax'] = max(forcas)
    return obj


def test_momento_forte_mascara_intermediaria():
    # Trações do Mx15 em k = 40. Uma única inclusão governa o grupo
    # principal mesmo sem a triagem de subconjuntos.
    obj = caso((21.10228971792337, 21.10228971792337, 0., 0.))
    for h in obj['hastes']:
        h['Vx_kN'] = h['Vy_kN'] = 0.
    obj['resumo'].update(Vx=0., Vy=0., Vmax=0.)
    p = avaliar(obj, 800, 950)['painel']
    tr = p['transicao']
    assert tr['incertas'] == [3, 4]
    assert [c['U_grupos'] for c in tr['cenarios']] == pytest.approx(
        [.327188432, .364833633, .364833633, .327188432])
    assert tr['U_max'] == p['U_sem_subconjuntos_cone'] == pytest.approx(.364833633)
    assert not tr['muda']


@pytest.mark.parametrize('forcas,incertas', [
    ((50, 5, 0, 1.e-7), [3, 4]),
    ((50, 0, 0, 0), [2, 3, 4]),
    ((50, -10, 0, 1.e-7), [3, 4]),
    ((50, -1.e-7, 0, 1.e-7), [2, 3, 4]),
    ((4, 1, .000001, .000001001), [3]),
    ((50, 5, 10, 20), []),
])
def test_mascaras_e_permutacao(forcas, incertas):
    obj = caso(forcas)
    p = avaliar(obj, 800, 950)['painel']
    tr = p['transicao']
    assert tr['incertas'] == incertas
    assert [tuple(c['incluidas']) for c in tr['cenarios']] == [
        ids for n in range(len(incertas) + 1) for ids in combinations(incertas, n)]
    assert sum(c['bruto'] for c in tr['cenarios']) == 1
    assert tr['U_max'] == p['U'] >= tr['U_bruto']
    assert p['U'] >= p['U_sem_subconjuntos_cone']
    # Com h_ef = 400 mm, toda seleção é conexa. Atribuir pesos infinitesimais
    # somente na verificação independente reproduz o limite de cada inclusão.
    for c in tr['cenarios']:
        hs = [dict(h, T_kN=max(1.e-16, h['T_kN'])) for h in obj['hastes'] if h['haste'] in c['ativas']]
        assert c['U_grupos'] == pytest.approx(cone(hs, 800, 950, 400, 25)['U'])
        valores = [cone(sub, 800, 950, 400, 25)['U'] for n in range(1, len(hs)+1)
                   for sub in combinations(hs, n)]
        assert c['U_cone'] == pytest.approx(max(valores))
    obj['hastes'].reverse()
    assert avaliar(obj, 800, 950)['painel']['transicao'] == tr


def test_sem_forca_relevante_e_blocos_separados():
    for t in (0., 1.e-8):
        p = avaliar(caso((t, 0., 0., 0.)), 800, 950)['painel']
        tr = p['transicao']
        assert tr['incertas'] == tr['significativas'] == []
        assert not tr['muda'] and tr['U_bruto'] == tr['U_max'] == p['U']
        assert (p['grupo'] is None) == (t == 0.)
        assert (p['modos']['cone'] == 0.) == (t == 0.)
        assert not any('próxima de zero' in s for s in p['pendencias'])
    # Com 100 mm de embutimento, as fileiras a 370 mm se separam.
    obj = caso((20., 0., 0., 0.))
    obj['resumo']['hef'] = 100.
    p = avaliar(obj, 800, 950)['painel']
    for c in p['transicao']['cenarios']:
        assert 1 in c['critico'] and set(c['critico']) <= {1, 2}
