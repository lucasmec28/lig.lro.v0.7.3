"""Controles independentes da flexão, do contato e das reações na base W."""

from dataclasses import replace

import numpy as np
import pytest

from base_analitica_overlay.lro import base_biaxial_placa as plate
from base_analitica_overlay.lro.base_biaxial import Base


def test_abaqus_plate_bending_patch(monkeypatch):
    """Abaqus Verification Guide 2025, “Patch test for plate bending”.

    https://docs.software.vt.edu/abaqusv2025/English/SIMACAEVERRefMap/simaver-c-platebendpatch.htm
    Geometria de ese4sxp3.inp. Usamos a solução analítica publicada.
    O Abaqus não é necessário para este teste.
    """
    monkeypatch.setattr(plate, "E", 1.0e6)
    monkeypatch.setattr(plate, "NU", 0.25)
    thickness = 0.001
    xy = (
        np.array([[4, 2], [18, 3], [16, 8], [8, 8], [0, 0], [24, 0], [24, 12], [0, 12]])
        / 100.0
    )
    cells = np.array(
        [[0, 1, 2, 3], [0, 4, 5, 1], [1, 5, 6, 2], [7, 3, 2, 6], [4, 0, 3, 7]]
    )
    # Só as matrizes por elemento vêm do motor. Montagem densa independente.
    ke, _, points = plate._elements(xy[cells], thickness)
    dofs = (3 * cells[:, :, None] + np.arange(3)).reshape(-1, 12)
    matrix = np.zeros((24, 24))
    for ids, element in zip(dofs, ke):
        matrix[np.ix_(ids, ids)] += element

    # w, dw/dx, dw/dy correspondem a uz, −θy, θx no exemplo publicado.
    # Prescrever só os quatro cantos e resolver os 12 graus internos livres.
    x, y = xy.T
    exact = (
        1.0e-3
        * np.column_stack([(x * x + x * y + y * y) / 2, x + y / 2, y + x / 2]).ravel()
    )
    u = np.zeros(24)
    u[12:] = exact[12:]
    u[:12] = np.linalg.solve(matrix[:12, :12], -matrix[:12, 12:] @ u[12:])
    np.testing.assert_allclose(u[:12], exact[:12], rtol=0, atol=1e-13)

    # Uma face em 5 elementos × 4 pontos, com sinal da torção preservado.
    target = np.tile([2 / 3, 2 / 3, 0.20], (len(cells), 1))
    assert len(points) == 4
    for _, moment_matrix in points:
        moments = np.einsum("eij,ej->ei", moment_matrix, u[dofs])
        stress = 6.0 * moments / thickness**2
        np.testing.assert_allclose(stress, target, rtol=0, atol=1e-9)


BASE = Base(
    length=470,
    width=340,
    depth=250,
    flange_width=180,
    flange_t=12,
    plate_t=19,
    fy=250,
    edge_y=50,
    edge_x=50,
    fc=30,
    grout_fc=60,
    support_area_ratio=4,
    rod_rd=112602,
    ka=107500,
    kc=20,
)

# Memória analítica R01, §§35–36. Ordem física H1 a H4 da memória.
R01_XY = np.array([[-120, 185], [120, 185], [-120, -185], [120, -185]])


def _nodal_areas(xy, cells):
    """Integração exata de N_i det(J) sem chamar a quadratura de produção.

    Em um quadrilátero bilinear o determinante é afim em r e s. A área
    tributária é (2 A + P_i)/12, com P_i igual ao dobro da área do
    triângulo formado pelo vértice i e pelos dois vértices vizinhos.
    """
    corners = xy[cells]
    to_next = np.roll(corners, -1, axis=1) - corners
    to_prev = np.roll(corners, 1, axis=1) - corners
    p = to_next[:, :, 0] * to_prev[:, :, 1] - to_next[:, :, 1] * to_prev[:, :, 0]
    assert np.all(p > 0)
    twice_area = p[:, 0] + p[:, 2]
    result = np.zeros(len(xy))
    np.add.at(result, cells, (twice_area[:, None] + p) / 12)
    return result


@pytest.mark.parametrize(
    "load, rigid, ritz, redistributed",
    [
        ((-5, 0.30, 0.20), [428, 1261, 1239, 2072], [470, 1261, 1246, 2067], False),
        ((5, 1.10, 0.75), [0, 50, 186, 1421], [0, 118, 366, 1550], True),
        ((-5, 1.10, 0.75), [0, 1548, 1566, 4005], [0, 1495, 1594, 4101], False),
    ],
    ids=["B1", "B2", "B3"],
)
def test_r01_anchors_and_independent_contact_balance(load, rigid, ritz, redistributed):
    """Ações da série B a 5%. O contato é parcial mesmo na flexotração."""
    demand = np.array(load) * [1e3, 1e6, 1e6]  # kN, kN·m → N, N·mm
    result = plate.flexible_plate(
        BASE, *demand, web_t=8, hole=45, washer=75, primary=True
    )
    assert result["converged"]
    field = result["field"]
    xy, cells = field["coords"], field["cells"]
    w, q = field["disp"], field["pressure"]
    weights = _nodal_areas(xy, cells)
    np.testing.assert_allclose(weights, field["weights"], atol=1e-9)
    np.testing.assert_allclose(q, BASE.kc * np.maximum(w, 0), atol=1e-12)
    assert np.any(w < 0) and np.any(w > 0)
    reaction = weights * q
    assert reaction.sum() == pytest.approx(result["contact"], abs=1e-6)
    assert weights[w > 0].sum() == pytest.approx(result["area"], abs=1e-6)

    # Compatibilizar a numeração pela posição em planta, sem ordenar forças.
    match = np.linalg.norm(field["anchors"][None, :, :] - R01_XY[:, None, :], axis=2)
    ids = match.argmin(axis=1)
    np.testing.assert_allclose(field["anchors"][ids], R01_XY, atol=1e-9)
    t = np.array(result["tensions"])[ids]
    assert np.all(t >= 0)
    x, y = xy.T
    xa, ya = R01_XY.T
    recovered = [reaction.sum() - t.sum(), y @ reaction - ya @ t, xa @ t - x @ reaction]
    np.testing.assert_allclose(recovered, demand, rtol=2e-7, atol=1e-5)
    np.testing.assert_allclose(
        result["contact_resultant"],
        [reaction.sum(), y @ reaction, -x @ reaction],
        atol=1e-6,
    )
    # Os cortes y = ±125 passam entre a mesa e a arruela inteira. A força
    # de cada haste nessa faixa pode ser concentrada no centro para o momento.
    for axis, side, moment, capacity in result["sections"]:
        if axis == 0:
            outside = side * y > 125
            bearing = (side * y[outside] - 125) @ reaction[outside]
            uplift = (185 - 125) * t[side * ya > 125].sum()
            assert moment == pytest.approx(bearing - uplift, abs=1e-5)
            assert capacity == pytest.approx(340 * 19**2 / 6 * 250 / 1.1)

    # Rígida com furos poligonais e molas nodais versus integração polar R01.
    np.testing.assert_allclose(np.array(result["rigid_tensions"])[ids], rigid, atol=3)
    # Comparação de regressão, sem inferir uma tolerância de projeto. Ritz
    # usa núcleo retangular e coroa circular. Aqui há seção I e arruela
    # quadrada. Em B2, conferir apenas soma e máximo ocultaria a redistribuição.
    assert t.argmax() == np.argmax(ritz)
    assert t.max() == pytest.approx(max(ritz), rel=0.02)
    assert t.sum() == pytest.approx(sum(ritz), rel=0.03)
    assert bool(max(abs(t - ritz)) > 0.05 * max(ritz)) == redistributed


def test_direct_uplift_convergence_and_prying_after_refinement():
    # Nesta chapa, a pequena reação de contato exige uma terceira malha.
    result = plate.flexible_plate(
        BASE, -5000, 0, 0, web_t=8, hole=45, washer=75, primary=True
    )
    assert result["converged"]
    assert result["previous_mesh"] == (40, 48)
    assert result["mesh"] == (56, 70)
    assert result["contact"] == pytest.approx(53.53, abs=0.01)
    np.testing.assert_allclose(result["tensions"], (5000 + result["contact"]) / 4)
    np.testing.assert_allclose(result["extra_tensions"], result["contact"] / 4)


def test_net_section_through_both_hole_centres():
    # Com ex = 80 mm, as retas x = ±90 mm contêm os centros dos furos.
    # Cada seção perde dois diâmetros. Os cortes paralelos às mesas ficam íntegros.
    result = plate.flexible_plate(
        replace(BASE, edge_x=80), 5000, 0, 0, web_t=8, hole=45, washer=75, primary=True
    )
    widths = {0: 340, 1: 470 - 2 * 45}
    assert len(result["sections"]) == 4
    for axis, _, _, capacity in result["sections"]:
        assert capacity == pytest.approx(widths[axis] * 19**2 / 6 * 250 / 1.1)
