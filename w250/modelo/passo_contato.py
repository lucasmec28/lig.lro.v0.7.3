"""Busca unidimensional para molas unilaterais, sem alteração das constantes."""
import numpy as np


def passo(u, tentativa, K, F, contatos):
    """Minimiza a energia potencial ao longo do incremento até a solução tentativa.

    O termo elástico é quadrático. Cada mola contribui com
    k * max(g, 0) ** 2 / 2. A derivada na direção do passo é contínua e
    não decrescente. A bisseção encontra o mínimo no segmento [0, 1].
    """
    du = tentativa - u
    c0, c1 = du @ (K @ u - F), du @ (K @ du)
    trechos = []
    for C, k in contatos:
        dg = C @ du
        trechos.append((C @ u, dg, k * dg))

    def derivada(s):
        return c0 + s * c1 + sum(p @ np.maximum(g + s * dg, 0.)
                                 for g, dg, p in trechos)

    if derivada(1.) <= 0 or derivada(0.) >= 0:
        return 1.
    lo, hi = 0., 1.
    for _ in range(50):
        mid = (lo + hi) * .5
        if derivada(mid) > 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) * .5
