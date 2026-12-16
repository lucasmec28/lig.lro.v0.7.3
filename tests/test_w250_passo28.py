"""Busca de energia para contatos unilaterais. Problemas com solução conhecida."""
import numpy as np
from numpy.testing import assert_allclose
from scipy.sparse import csr_matrix
from w250.modelo.passo_contato import passo


def test_abertura_e_fechamento():
    # K=1, F=2, contato em u>0 com k=3. A solução é u=0,5.
    for sinal in (1., -1.):
        c = csr_matrix([[sinal]])
        u, v = sinal*np.array([-1.]), sinal*np.array([2.])
        alfa = passo(u, v, csr_matrix([[1.]]), v, [(c, np.array([3.]))])
        assert_allclose(alfa, .5, atol=1e-13)
        assert_allclose(u + alfa*(v-u), [sinal*.5], atol=1e-13)
    # Sem ativação, o passo integral leva diretamente à solução.
    assert passo(np.zeros(1), v, csr_matrix([[1.]]), v,
                 [(csr_matrix([[1.]]), np.array([3.]))]) == 1.


def test_comparar_com_minimo_por_intervalos():
    # Referência por dedução explícita de todos os pontos de quebra.
    gen = np.random.default_rng(2816)
    for _ in range(64):
        A = gen.normal(size=(4,4))
        K = A.T@A + np.eye(4)
        F, u = gen.normal(size=(2,4))
        C = gen.normal(size=(10,4))
        k = 10.**gen.uniform(-2,4,10)
        H = K + C.T @ ((k*(C@u > 0))[:,None]*C)
        v = np.linalg.solve(H,F)
        d = v-u
        s = passo(u,v,csr_matrix(K),F,[(csr_matrix(C[:6]),k[:6]),
                                        (csr_matrix(C[6:]),k[6:])])
        def energia(t):
            z = u+t*d
            return z@K@z*.5-F@z + .5*k@np.maximum(0.,C@z)**2
        cortes = sorted({0.,1.,*np.clip(-(C@u)/(C@d),0.,1.)})
        candidatos = cortes.copy()
        for a,b in zip(cortes,cortes[1:]):
            ativo = (C@(u+.5*(a+b)*d)) > 0
            M = K+C.T@((k*ativo)[:,None]*C)
            candidatos.append(np.clip((d@(F-M@u))/(d@M@d), a, b))
        assert 0 < s <= 1.
        assert_allclose(energia(s), min(map(energia,candidatos)), atol=1.e-9,rtol=1.e-10)
