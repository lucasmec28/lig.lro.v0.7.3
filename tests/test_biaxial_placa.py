"""Placa perfurada. Verificação analítica do elemento e testes de contato."""

from dataclasses import replace
from math import pi, sqrt

import numpy as np
import pytest
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from base_analitica_overlay.lro.base_biaxial import Base
from base_analitica_overlay.lro.base_biaxial_placa import (
    _analysis,
    _b_matrices,
    _compare,
    _distribution,
    _elements,
    _mesh,
    flexible_plate,
)

BASE = Base(
    length=450,
    width=320,
    depth=266,
    flange_width=148,
    flange_t=13,
    plate_t=25,
    fy=250,
    edge_y=40,
    edge_x=40,
    fc=30,
    grout_fc=60,
    support_area_ratio=1,
    rod_rd=60000,
    ka=107500,
    kc=20,
)
GEOM = {"web_t": 7.6, "hole": 33, "washer": 50}


def _navier(nx, ny, t):
    """Solução fechada de Mindlin simplesmente apoiada sob pressão senoidal.

    Montagem, vínculos e cargas próprios deste ensaio. O código de produção
    fornece somente o elemento e seus operadores de momento.
    """
    B, L, p0 = 360, 300, 0.1
    x = np.linspace(0, B, nx + 1)
    y = np.linspace(0, L, ny + 1)
    xy = np.stack(np.meshgrid(x, y), axis=-1).reshape(-1, 2)
    ids = np.arange(len(xy)).reshape(ny + 1, nx + 1)
    cells = np.column_stack(
        [v.ravel() for v in (ids[:-1, :-1], ids[:-1, 1:], ids[1:, 1:], ids[1:, :-1])]
    )
    ke, _, pts = _elements(xy[cells], t)
    dofs = (3 * cells[:, :, None] + np.arange(3)).reshape(-1, 12)
    i = np.repeat(dofs, 12, axis=1).ravel()
    j = np.tile(dofs, (1, 12)).ravel()
    nf = 3 * len(xy)
    mat = coo_matrix((ke.ravel(), (i, j)), shape=(nf, nf)).tocsr()
    fx = pi / B
    fy = pi / L
    dx = B / nx
    dy = L / ny
    # Integral exata da função chapéu contra o seno nos nós interiores.
    px = 2 * (1 - np.cos(fx * dx)) / (fx**2 * dx)
    py = 2 * (1 - np.cos(fy * dy)) / (fy**2 * dy)
    load = np.zeros(nf)
    load[::3] = p0 * np.sin(fx * xy[:, 0]) * np.sin(fy * xy[:, 1]) * px * py
    free = np.ones(nf, dtype=bool)
    for k in (0, 1):
        fixed = (xy[:, k] == 0) | (xy[:, k] == (L if k else B))
        free[3 * np.where(fixed)[0]] = False
        free[3 * np.where(fixed)[0] + (1 if k else 2)] = False
    out = np.zeros(nf)
    out[free] = spsolve(mat[free][:, free], load[free])
    w = out[3 * ids[ny // 2, nx // 2]]
    alpha = fx**2 + fy**2
    E, nu = 200000.0, 0.30
    D = E * t**3 / (12 * (1 - nu**2))
    shear = E * t * (5 / 6) / (2 * (1 + nu))
    wex = p0 / (D * alpha**2) + p0 / (shear * alpha)
    # Momentos no centro de um único elemento retangular.
    mid = (ny // 2) * nx + nx // 2
    flex = sum((mb[mid] @ out[dofs[mid]])[:2] for _, mb in pts) / 4
    exact = -p0 / alpha**2 * np.array([fx**2 + nu * fy**2, fy**2 + nu * fx**2])
    exact *= np.sin(fx * (B + dx) / 2) * np.sin(fy * (L + dy) / 2)
    return np.abs(np.r_[w / wex - 1, flex / exact - 1])


@pytest.mark.parametrize("t", [5.0, 30.0])
def test_plate_displacement_and_moments_against_navier(t):
    coarse = _navier(12, 10, t)
    fine = _navier(24, 20, t)
    assert np.all(fine < coarse)
    assert fine[0] < 0.0014
    assert max(fine[1:]) < 0.0034


@pytest.mark.parametrize("hx,hy,hxy", [(0.0, 0.0, 0.0), (0.02, -0.04, 0.015)])
def test_distorted_cell_rigid_motion_and_constant_twist(hx, hy, hxy):
    # Campo quadrático. O corte transversal deve desaparecer em qualquer ponto.
    cell = np.array([[[0.0, 1.0], [7.0, 0.0], [9.0, 5.0], [1.0, 6.0]]])
    x, y = cell[0].T
    u = 3 + 2 * x - y + (hx * x**2 + hy * y**2) / 2 + hxy * x * y
    state = np.column_stack([u, 2 + hx * x + hxy * y, -1 + hy * y + hxy * x]).ravel()
    for r, s in ((-0.8, 0.9), (0.1, -0.3), (0.6, 0.6)):
        _, _, bb, bs = _b_matrices(cell, r, s)
        np.testing.assert_allclose(bb[0] @ state, [hx, hy, 2 * hxy], atol=1.0e-13)
        np.testing.assert_allclose(bs[0] @ state, [0.0, 0.0], atol=1.0e-13)


def test_holes_and_centred_washer_load_even_with_asymmetric_mesh():
    # O corte da mesa em x=115 mm atravessa a projeção de uma arruela.
    b = replace(BASE, flange_width=230)
    coords, cells, _, anchors, regions, _ = _mesh(b, **GEOM, sub=4)
    _, areas, _ = _elements(coords[cells], b.plate_t)
    assert 4 * pi * (GEOM["hole"] / 2) ** 2 == pytest.approx(
        b.width * b.length - areas.sum(), rel=0.01
    )
    rod = _distribution(
        coords, cells, areas, anchors, regions, GEOM["washer"]
    ).toarray()
    assert np.min(rod) >= 0.0
    np.testing.assert_allclose(rod.sum(axis=1), 1.0, atol=1.0e-12)
    np.testing.assert_allclose(
        rod @ coords, [[120, -185], [-120, -185], [120, 185], [-120, 185]], atol=1.0e-9
    )
    for row, anchor in zip(rod, anchors):
        offsets = coords[row > 0] - anchor
        assert min(np.linalg.norm(offsets, axis=1)) >= 16.5 - 1.0e-8
        assert np.max(abs(offsets)) <= 25.0 + 1.0e-8


def test_biaxial_pressure_rod_forces_and_critical_point():
    r = flexible_plate(BASE, 100e3, 22e6, 15e6, **GEOM)
    np.testing.assert_allclose(r["tensions"], [32810, 2273, 4176, 0], atol=1.0)
    assert r["contact"] - sum(r["tensions"]) == pytest.approx(100e3)
    assert 0.0 < r["area"] < r["plate_area"]
    assert r["qmax"] == pytest.approx(5.1834, rel=0.001)
    np.testing.assert_allclose(r["residual"], 0, atol=0.01)
    assert r["mesh_delta"] < 0.01 and r["converged"]
    assert r["pressure_delta"] < 0.05
    assert r["stress_delta"] > 0.10 and not r["local_converged"]
    x, y, xx, yy, xy = r["critical"]
    assert abs(x) > BASE.flange_width / 2 and abs(y) > BASE.depth / 2
    assert r["sigma_vm"] == pytest.approx(
        6 / BASE.plate_t**2 * sqrt(xx**2 + yy**2 - xx * yy + 3 * xy**2)
    )
    assert r["sigma_vm"] > r["stress_rd"]
    assert any("pico" in m for m in r["notes"])


def test_pure_tension_prying_against_uniform_rigid_uplift():
    b = replace(
        BASE,
        length=600,
        edge_x=60,
        edge_y=80,
        depth=250,
        flange_width=180,
        flange_t=12,
        plate_t=18,
        ka=215000,
    )
    r = flexible_plate(b, -15000, 0, 0, web_t=8, hole=33, washer=50)
    assert r["converged"]
    assert r["contact"] == pytest.approx(4603.43, abs=0.1)
    np.testing.assert_allclose(r["rigid_tensions"], 3750.0)
    np.testing.assert_allclose(r["extra_tensions"], r["contact"] / 4)
    np.testing.assert_allclose(r["tensions"], (15000 + r["contact"]) / 4)
    assert r["sigma_vm"] < r["stress_rd"]
    assert not r["local_converged"]


def test_full_uplift_and_full_bearing():
    uplift = _analysis(BASE, -100e3, 0, 0, **GEOM, sub=2)
    np.testing.assert_allclose(uplift["tensions"], 25000.0)
    assert uplift["area"] == uplift["contact"] == uplift["qmax"] == 0.0
    seated = _analysis(BASE, 100e3, 0, 0, **GEOM, sub=2)
    np.testing.assert_allclose(seated["tensions"], 0.0)
    assert seated["contact"] == pytest.approx(100e3)
    assert seated["area"] == pytest.approx(seated["plate_area"])
    assert seated["qmax"] > 100e3 / seated["area"]


def test_biaxial_tension_equilibrium_without_contact():
    n, mx, my = -100e3, 3.7e6, 2.4e6
    r = _analysis(BASE, n, mx, my, **GEOM, sub=2)
    assert r["contact"] == 0.0
    # Dupla simetria, sem apoio. A solução linear preserva a distribuição
    # antissimétrica da parcela de momento mesmo com a placa flexível.
    x, y = np.array([[120, -185], [-120, -185], [120, 185], [-120, 185]]).T
    expected = (-n - mx / y + my / x) / 4
    for field in ("tensions", "rigid_tensions"):
        np.testing.assert_allclose(r[field], expected, atol=1.0e-4)
        np.testing.assert_allclose(
            [-sum(r[field]), -y @ r[field], x @ r[field]], [n, mx, my], rtol=1.0e-9
        )


def test_reflection_and_positive_homogeneity():
    r = _analysis(BASE, -80e3, 22e6, 15e6, **GEOM, sub=2)
    s = _analysis(BASE, -40e3, -11e6, 7.5e6, **GEOM, sub=2)
    for field in ("tensions", "rigid_tensions", "extra_tensions"):
        np.testing.assert_allclose(
            np.array(r[field])[[2, 3, 0, 1]], 2 * np.array(s[field]), atol=1.0e-5
        )
    for field in ("qmax", "contact", "sigma_vm", "deflection"):
        assert r[field] == pytest.approx(2 * s[field])


@pytest.mark.parametrize(
    "change,glob,local",
    [
        ({}, True, True),
        ({"tensions": [10, 100, 0, 0]}, False, False),
        ({"contact": 104}, False, False),
        ({"qmax": 106}, True, False),
        ({"sigma_vm": 112}, True, False),
    ],
)
def test_force_and_local_convergence_independent(change, glob, local):
    a = {
        "tensions": [0, 100, 0, 0],
        "contact": 100.0,
        "qmax": 100.0,
        "sigma_vm": 100.0,
        "mesh": (16, 16),
        "deflection": 0.1,
        "slope": 0.01,
        "stress_rd": 250.0,
    }
    b = _compare(BASE, a, dict(a, **change))
    assert b["converged"] is glob
    assert b["local_converged"] is local


@pytest.mark.parametrize(
    "n,override",
    [
        (0, {}),
        (float("nan"), {}),
        (1, {"hole": 50}),
        (1, {"washer": 90}),
        (1, {"web_t": 160}),
    ],
)
def test_invalid_inputs(n, override):
    with pytest.raises(ValueError):
        flexible_plate(BASE, n, 0, 0, **dict(GEOM, **override))
