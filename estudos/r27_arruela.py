"""R27 · Teste cinemático das arruelas soltas do caso Bt44_5.

Executar com Python 3.12 e as dependências do aplicativo, sem -O.
    python estudos/r27_arruela.py

O MEF é o próprio modelo do aplicativo. O teste independente a seguir
usa somente a superfície deformada no topo da chapa, sob cada arruela.
Não reaproveita as reações para inferir o estado cinemático. Não modifica
a solução do MEF, as forças das hastes ou a regra de seleção dos cones.

Para uma arruela rígida, livre para girar e sem protensão, minimizar w
com w + a*X_i + b*Y_i >= uz_i em todos os nós sob a arruela, usando X e Y
relativos ao eixo da haste e normalizados pela meia largura. A existência
de solução com w < 0 permite subir o plano até w = 0 e soltar a arruela sem
alongamento axial. Se w > 0, um plano pelo centro indeformado intercepta
a chapa. w não é o deslocamento calculado da haste nem a folga do MEF.

O certificado dual pondera os deslocamentos por pesos não negativos,
de soma unitária e centro na haste. Qualquer plano admissível tem w ao
menos igual a essa média. A coincidência de mínimo e média certifica o
ótimo para os nós da malha, sem inferir contato entre nós. A verificação
é local e mantém os deslocamentos da chapa. Não equivale a recalcular a
ligação sem a regularização do giro, nem a ensaio físico ou aprovação.
"""
import csv
from io import BytesIO
import os
from pathlib import Path
import sys
from zipfile import ZipFile

for variavel in ('OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[variavel] = '1'
APP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(APP), str(APP / 'w250' / 'modelo')]

import numpy as np
from scipy.optimize import linprog
from junta import montar, resolver
from verificacoes import avaliar
from w250.dados import ler
from w250.modelo.ancoragem import avaliar as avaliar_ancoragem
from w250.modelo.campos import entrada
from w250.modelo.rigidez import estimar

TOL_MM = 1.e-8  # Para os certificados numéricos da programação linear.


def plano(xy, z):
    """Ótimo primal e certificado dual em mm. As três variáveis são livres."""
    matriz = np.column_stack([np.ones(len(xy)), xy])
    custo = np.array([1., 0., 0.])
    lp = linprog(custo, A_ub=-matriz, b_ub=-z, bounds=(None, None),
                 method='highs', options=dict(primal_feasibility_tolerance=1.e-10,
                                              dual_feasibility_tolerance=1.e-10))
    if not lp.success:
        raise RuntimeError(lp.message)
    pesos = -lp.ineqlin.marginals
    assert (matriz @ lp.x - z).min() >= -TOL_MM
    assert pesos.min() >= -1.e-9
    np.testing.assert_allclose(matriz.T @ pesos, custo, atol=1.e-9, rtol=0.)
    np.testing.assert_allclose(lp.fun, pesos @ z, atol=TOL_MM, rtol=0.)
    return lp.x, float(pesos @ z)


def teste_plano():
    xy = np.array([[-1., -1.], [-1., 1.], [1., 1.], [1., -1.]])
    # Inclinação que eleva um canto, mas deixa o centro livre.
    for nivel in (-.07, 0., .04):
        z = nivel + xy @ np.array([-.14, .19])
        val, _ = plano(xy, z)
        np.testing.assert_allclose(val, [nivel, -.14, .19], atol=TOL_MM, rtol=0.)
    # Dois cantos opostos em balanço impõem a média de suas cotas.
    val, _ = plano(xy, np.array([.2, -.4, .4, -.4]))
    np.testing.assert_allclose(val[0], .3, atol=TOL_MM, rtol=0.)


def preparar():
    dados = entrada(ler('Bt44_5'))
    assert dados['i'] == 8 and dados['tipo'] == 'D38' and dados['t'] == 44.5
    assert dados['d'] == 10 and dados.get('alma', 6) == 6 and dados['escala'] == 1.
    assert not dados['curta'] and dados['hef'] == 400.
    q = montar('B', dados['t'], dados['d'], dados['i'], dados['tipo'], 0,
               dados['acoes'], dados['hef'], dados['curta'], alma=6, solda='filetes')
    assert q.g.free and not q.par.soldada
    ref = estimar(t=q.t, tipo=q.tipo, fck=25., h=900.)
    # Mesmos pesos de Winkler que na rotina execucao.calcular de produção.
    n = q.ring.shape[1]
    q.area0[q.ring] -= q.par.rad**2 * (np.pi/n - .5*np.sin(2*np.pi/n))
    np.testing.assert_allclose(q.area0.sum(), ref['A_liq'], rtol=1.e-9)
    assert q.area0.min() > 0.
    with ZipFile(APP / 'w250' / 'resultados.zip') as z:
        with np.load(BytesIO(z.read('inicios/B_D38_8_10.npz')), allow_pickle=False) as f:
            inicio = f['active'].copy()
    return q, inicio, ref['k0']


def ancoragem(q, r, k):
    obj = avaliar(q, r)
    P = r['P']
    obj['apoio'] = dict(C_kN=P.sum()/1.e3, centro_mm=(P @ q.xy / P.sum()).tolist(),
                        area_ativa_mm2=q.area0[P > 1.e-4].sum(),
                        area_bruta_menos_furos_mm2=q.area0.sum(),
                        k_N_mm3=k, pico_MPa=float(max(P/q.area0)))
    obj['resumo']['k_N_mm3'] = k
    p = avaliar_ancoragem(obj, bx=750., by=900., h=900., fck=25., graute=50.)['painel']
    t = p['transicao']
    assert t['significativas'] == [1, 2, 3] and t['incertas'] == [4]
    assert t['muda'] and t['U_ref'] < 1. < t['U_max']
    np.testing.assert_allclose(p['U'], t['U_max'], rtol=1.e-10)
    return dict(fuste_mm='750 x 900 x 900', tol_T_N=t['tol_N'],
                significativas=' '.join(map(str, t['significativas'])),
                incertas=' '.join(map(str, t['incertas'])),
                U_ref=t['U_ref'], U_bruto=t['U_bruto'], U_max=t['U_max'],
                U_ref_sem_subgrupos=t['cenarios'][0]['U_sem_subconjuntos_cone'],
                U_max_sem_subgrupos=p['U_sem_subconjuntos_cone'], decisao='Revisar')


def verificar(q, r, k, origem):
    indices = ancoragem(q, r, k)
    for j, faixa in enumerate(q.g.hw):
        ids = np.unique(q.c[q.pads[j]])
        xy = (q.xy[ids] - q.xyz[j-4, :2]) / q.par.pad
        z = r['U'][ids + q.nn*q.n, 2]
        (w, a, b), dual = plano(xy, z)
        # A rigidez de estabilização dos dois giros reage aos primeiros
        # momentos normalizados das forças de contato. Os giros são
        # parametrizados pelo deslocamento na borda da arruela, em mm.
        F = r['force'][faixa]
        T = r['R'][j, 2]
        giro = r['u'][-8:].reshape(4, 2)[j]
        rig = q.g.diag[-8:].reshape(4, 2)[j]
        assert len(ids) == len(F) and F.min() >= 0.
        np.testing.assert_allclose(F.sum(), T, atol=1.e-6, rtol=1.e-9)
        np.testing.assert_allclose(xy.T @ F, rig*giro, atol=1.e-6, rtol=1.e-9)
        if j == 3:
            assert w < -TOL_MM and 0. <= T <= indices['tol_T_N']
            assert np.min(xy @ [a, b] - z) > 0.
        else:
            assert w > TOL_MM and T > indices['tol_T_N']
        yield dict(caso='Bt44_5', referencia=origem, k_N_mm3=k, haste=j+1,
                   nos=len(ids), nos_com_forca=int(np.count_nonzero(F > 0.)),
                   T_MEF_N=T, soma_contato_N=F.sum(), w_min_mm=w, w_dual_mm=dual,
                   a_mm=a, b_mm=b, giro_MEF_x_mm=giro[0], giro_MEF_y_mm=giro[1],
                   estado='Admite abertura' if w < -TOL_MM else 'Centro requer elevação',
                   **indices, residuo_relativo=r['res'], erro_F_N=r['errF'],
                   erro_M_Nmm=r['errM'])


def guardar(linhas):
    destino = APP / 'docs' / 'Arruela_R27.csv'
    with destino.open('w', encoding='utf-8-sig', newline='') as f:
        tab = csv.DictWriter(f, fieldnames=list(linhas[0]), delimiter=';', lineterminator='\n')
        tab.writeheader()
        for linha in linhas:
            tab.writerow({ch:format(v, '.14g').replace('.', ',') if isinstance(v, (float, np.floating))
                          else v for ch,v in linha.items()})
    print('Verificações registradas em', destino)


def main():
    if not __debug__:
        raise RuntimeError('Manter as asserções ativas. Executar sem -O.')
    teste_plano()
    q, inicio, k0 = preparar()
    linhas = []
    for origem, k in (('R26', 40.), ('R27', k0)):
        print(origem, 'k em N/mm³', k, flush=True)
        r = resolver(q, escala=1., inicio=inicio, log=True, k=k)
        inicio = r['active']
        linhas.extend(verificar(q, r, k, origem))
        print(linhas[-1], flush=True)
    assert len(linhas) == 8
    guardar(linhas)


if __name__ == '__main__':
    main()
