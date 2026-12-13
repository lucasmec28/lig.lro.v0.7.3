"""Sensibilidade local da diagonal W. Não altera parâmetros ou resultados do app.

Rodar com Python e as dependências do aplicativo. Para uma faixa prismática
equivalente, a unidade de comprimento é L e a unidade de força é EI/L².
"""

from math import inf, isfinite, pi, sqrt
import numpy as np
from scipy.linalg import eigvalsh

BOLT_X = (50 / 230, 120 / 230, 190 / 230)


def k_local(
    root=inf, end=0.0, tip_rotation=0.0, root_trans=inf, bolts=(), group=0.0, n=46
):
    """Menor força crítica por flexão, expressa como K equivalente sobre L total.

    root e tip_rotation são molas de giro normalizadas por EI/L.
    root_trans, end e group são translações normalizadas por EI/L³.
    inf fixa o respectivo grau de liberdade. bolts contém as coordenadas x/L
    das estações que descarregam frações iguais de N, medidas a partir da raiz.
    group é a rigidez transversal conjunta aplicada no centro dessas estações.
    """
    if not isinstance(n, int) or n < 2:
        raise ValueError("Use ao menos dois elementos.")
    if any(not (0 < x <= 1) for x in bolts) or (not bolts and group):
        raise ValueError("Estações de transferência inconsistentes.")
    # A malha inclui todos os saltos de força, mesmo no estudo de convergência.
    bolt_nodes = [round(float(x), 12) for x in bolts]
    center = round(float(np.mean(bolt_nodes)), 12) if bolt_nodes else 1.0
    xs = sorted({round(i / n, 12) for i in range(n + 1)} | set(bolt_nodes) | {center})
    dim = 2 * len(xs)
    elastic = np.zeros((dim, dim))
    geometric = np.zeros((dim, dim))
    for i, (x, y) in enumerate(zip(xs, xs[1:])):
        h = y - x
        if h < 1e-8:
            raise ValueError("Estações demasiado próximas.")
        ratio = sum(b > x for b in bolt_nodes) / len(bolt_nodes) if bolt_nodes else 1.0
        s = slice(2 * i, 2 * i + 4)
        elastic[s, s] += (
            np.array(
                [
                    [12, 6 * h, -12, 6 * h],
                    [6 * h, 4 * h * h, -6 * h, 2 * h * h],
                    [-12, -6 * h, 12, -6 * h],
                    [6 * h, 2 * h * h, -6 * h, 4 * h * h],
                ]
            )
            / h**3
        )
        geometric[s, s] += (
            ratio
            * np.array(
                [
                    [36, 3 * h, -36, 3 * h],
                    [3 * h, 4 * h * h, -3 * h, -h * h],
                    [-36, -3 * h, 36, -3 * h],
                    [3 * h, -h * h, -3 * h, 4 * h * h],
                ]
            )
            / (30 * h)
        )
    free = np.ones(dim, dtype=bool)
    for dof, k in [
        (0, root_trans),
        (1, root),
        (-2, end),
        (-1, tip_rotation),
        (2 * xs.index(center), group),
    ]:
        if k == inf:
            free[dof] = False
        elif isfinite(k) and k >= 0:
            elastic[dof, dof] += k
        else:
            raise ValueError("Rigidez inválida.")
    if root_trans == end == group == 0 or (
        root == tip_rotation == 0 and sum(x > 0 for x in (root_trans, end, group)) < 2
    ):
        raise ValueError("Mecanismo de corpo rígido.")
    ix = np.ix_(free, free)
    # Autovalor recíproco para admitir trecho final com N = 0.
    last = int(free.sum()) - 1
    inverse = eigvalsh(geometric[ix], elastic[ix], subset_by_index=[last, last])[0]
    if not isfinite(inverse) or inverse <= 0:
        raise ValueError("Sem modo positivo de flexão.")
    return pi * sqrt(inverse)


def scenarios():
    return [
        ("Balanço ideal", {}),
        ("Raiz semirrígida", dict(root=10)),
        ("Raiz mais flexível", dict(root=3)),
        ("Raiz semirrígida e apoio na ponta", dict(root=10, end=1)),
        ("Três estações, raiz fixa", dict(bolts=BOLT_X)),
        ("Três estações, raiz semirrígida", dict(bolts=BOLT_X, root=10)),
        ("Três estações, mola no grupo", dict(bolts=BOLT_X, root=10, group=1)),
        (
            "Três estações, raiz móvel",
            dict(bolts=BOLT_X, root=10, group=1, root_trans=1),
        ),
        ("Três estações, pequena rigidez de giro", dict(bolts=BOLT_X, root=1)),
    ]


def app_reference(k):
    """Reprodução só do ramo flexional que governa a tabela da nota técnica."""
    if not 1 <= k <= 3:
        raise ValueError("Intervalo do estudo de sensibilidade entre 1 e 3.")
    width, t, length = 206.0, 7.9, 230.0
    ne = pi**2 * 200000 * (width * t**3 / 12) / (k * length) ** 2
    fy_area = 345.0 * width * t
    lam2 = fy_area / ne
    chi = 0.658**lam2 if lam2 <= 2.25 else 0.877 / lam2
    rd = chi * fy_area / 1.10 / 1000
    return ne / 1000, rd, 45 / rd


if __name__ == "__main__":
    print("Hipóteses normalizadas para a faixa de alma. K sobre o comprimento total.")
    for name, kwargs in scenarios():
        print(f"{name:50s} K = {k_local(**kwargs):.4f}")
    print("K      Le (mm)   Ne (kN)   NRd (kN)    índice a 45 kN")
    for k in (1.0, 1.5, 2.0, 2.1, 2.2, 2.4, 2.5, 3.0):
        ne, rd, eta = app_reference(k)
        print(f"{k:3.1f}    {230 * k:6.1f}    {ne:7.2f}   {rd:7.2f}     {eta:6.3f}")
