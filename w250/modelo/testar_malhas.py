"""Verificações geométricas e teste de solução manufaturada, sem resolver cargas.

Executar com os módulos de modelo no PYTHONPATH e assertivas habilitadas.
O ensaio independe das execuções de equilíbrio dos casos de dimensionamento.
"""
import numpy as np
import metal_base as mb
from junta import cortar, detalhes
from penetracao import _parte
from solidos import DNS, mesh, sgn


def _campo_exato(q, parte, elementos):
    # Trações afins independentes em x, y, z. Carga nodal consistente calculada
    # com a matriz fechada de um retângulo Q4, sem a quadratura do recuperador.
    h = q.c[elementos]
    xy = q.xy[h]
    lados = np.ptp(xy, axis=1)
    s = sgn[:4, :2]
    assert np.allclose(xy, xy.mean(1)[:, None] + s*lados[:, None]/2)
    matriz = np.array([[4, 2, 1, 2], [2, 4, 2, 1], [1, 2, 4, 2], [2, 1, 2, 4]]) / 36.
    tr = np.column_stack((np.ones(q.nn), q.xy)) @ np.asarray([
        [30., -12., 5.], [.2, -.21, .45], [1., .2, .36]])
    f = np.zeros_like(tr)
    np.add.at(f, h, (matriz @ tr[h])*lados.prod(axis=1)[:, None, None])
    p = _parte(q, parte, elementos, f)
    assert abs(p['Umax']-p['U_pico_pt']) < 1.e-9
    recuperado = [[x['tx_MPa'], x['ty_MPa'], x['sigma_MPa']] for x in p['estacoes']]
    np.testing.assert_allclose(recuperado, tr[np.unique(h)], rtol=0., atol=1.e-8)


def verificar(t, tipo, i, modo, d, a):
    det = detalhes(tipo, t)
    q = mesh('T1', i, t, d, pad=det.pad, rad=det.rad, alma=a, solda=modo)
    cortar(q)
    assert (q.solda, q.alma, q.leg) == (modo, a, d)
    assert len(q.gargantas) == dict(filetes=8, mista=2, total=0)[modo]
    assert np.isfinite(q.xyz).all()
    minimo = np.inf
    for j in range(0, len(q.hexes), 512):
        x = q.xyz[q.hexes[j:j+512]]
        minimo = min(minimo, np.linalg.det(DNS.transpose(0, 2, 1) @ x[:, None]).min())
    assert minimo > 1.e-7
    # Esforços nulos somente para conferir comprimentos, espessuras e fileiras.
    u = np.zeros_like(q.xyz)
    mb._locais_perfil(q, u, mb.PERFIL)
    for (nome, perna), ids in zip(q.trechos, q.gargantas):
        mb._faixa(q, u, mb.CHAPA, nome, perna, ids)
    if q.solda != 'filetes':
        for sig, ponta in ((-1, "S"), (1, "N")):
            mb._faixa_plana(q, u, mb.CHAPA, "Ext"+ponta, 0, 1, sig, 133.*sig, -74., 74.)
            for lado, lo, hi in (("E", -74., -14.8), ("D", 14.8, 74.)):
                mb._faixa_plana(q, u, mb.CHAPA, "Int"+ponta+lado, 0, 1, -sig, 120.*sig, lo, hi)
    if q.solda == 'total':
        for sig, lado in ((-1, "E"), (1, "D")):
            mb._faixa_plana(q, u, mb.CHAPA, "Alma"+lado, 1, 0, sig, 3.8*sig, -109., 109.)
    for parte, elementos in q.pt.items():
        _campo_exato(q, parte, elementos)
    return minimo


def rodar():
    if not __debug__:
        raise RuntimeError('Ative as assertivas para os testes.')
    detalhes_ativos = [(i, 'total', 0, 0) for i in (8, 9)]
    detalhes_ativos += [(i, 'mista', 0, a) for i in (8, 9) for a in (6, 7, 8)]
    detalhes_ativos += [(i, 'filetes', d, a) for i in (8, 9, 10, 13)
                        for d in ((6, 8, 9) if i == 13 else (10, 11, 12)) for a in (6, 7, 8)]
    for tipo, t in [('D32', 19.), ('D44', 63.)]:
        j = min(verificar(t, tipo, *detalhe) for detalhe in detalhes_ativos)
        print(f'{tipo}, t={t:g} mm, {len(detalhes_ativos)} geometrias, menor jacobiano {j:.9g} mm³.')


if __name__ == '__main__':
    rodar()
