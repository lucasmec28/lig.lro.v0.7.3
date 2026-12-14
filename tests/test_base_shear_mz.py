"""Torção na base W. Conferências por equilíbrio e fórmulas independentes, N e mm."""

from math import hypot, sqrt
from pathlib import Path
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture(scope="module")
def group():
    path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(path), default_timeout=60).run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert not app.error and not app.exception
    from lro import base_biaxial_componentes as c
    from lro.base_biaxial import Base

    b = Base(470, 340, 250, 180, 12, 19, 250, 50, 50, 30, 60, 4, 60000, 107500, 20)
    return c, b, c.Foundation((330, 265, 330, 265), 1100, 500, 60)


@pytest.mark.parametrize(
    "vx,vy,mz",
    [
        (30000.0, -40000.0, 2.0e6),
        (-30000.0, 40000.0, -2.0e6),
        (0.0, 0.0, 2.0e6),
        (0.0, 0.0, -2.0e6),
        (30000.0, 0.0, -2.0e6),
    ],
)
def test_vetores_e_equilibrio(group, vx, vy, mz):
    c, b, _ = group
    t = [5e3, 10e3, 0.0, 8e3]
    rods = c.anchor_forces(b, t, vx, vy, "equal_four", mz=mz)
    assert [r["tension"] for r in rods] == t
    assert sum(r["vx"] for r in rods) == pytest.approx(vx)
    assert sum(r["vy"] for r in rods) == pytest.approx(vy)
    assert sum(r["x"] * r["vy"] - r["y"] * r["vx"] for r in rods) == pytest.approx(mz)
    for r in rods:
        assert r["polar_mm2"] == pytest.approx(240**2 + 370**2)
        assert r["vx"] == pytest.approx(vx / 4 - mz * r["y"] / 194500)
        assert r["vy"] == pytest.approx(vy / 4 + mz * r["x"] / 194500)
        assert r["shear"] == pytest.approx(hypot(r["vx"], r["vy"]))
        if not (vx or vy):
            assert r["shear"] == pytest.approx(abs(mz) / (4 * hypot(120, 185)))
    if vx > 0 and vy < 0:
        # Série B da R01, ordenada pelas posições físicas do aplicativo.
        assert [r["shear"] for r in rods] == pytest.approx(
            [12854.860, 14649.394, 10400.866, 12551.309], abs=0.001
        )
    bearing = c.plate_bearing(b, rods, 25.4, 45, 400, 75)
    assert [q["demand"] for q in bearing["checks"]] == [r["shear"] for r in rods]
    assert all(q["lf"] >= 50 - 45 / 2 for q in bearing["checks"])


def test_torcao_pura_nao_anula_concreto(group):
    c, b, f = group
    # |Mx tangencial em força| = 1850 N, |My tangencial| = 1200 N.
    rods = c.anchor_forces(b, [0.0] * 4, 0.0, 0.0, "equal_four", 1945000.0)
    con = c.anchor_concrete(b, rods, 25.4, f, "equal_four", 6e4, 2e4)
    assert con["pending"] and con["envelope"]["passes"] is None
    assert con["pryout"]["status"] == "partial"
    po = con["pryout"]["checks"]
    assert len(po) == 4
    assert all(q["demand"] == pytest.approx(hypot(1850, 1200)) for q in po)
    # Quatro regiões iguais, limitadas pela borda e pelos eixos de simetria.
    assert all(q["area"] == pytest.approx(500**2) for q in po)
    edge = [q for q in con["checks"] if q.get("virtual_perpendicular") is False]
    assert {q["edge"] for q in edge} == {"+x", "−x", "+y", "−y"}
    assert all(q["demand"] > 0 for q in edge)
    # 240 < 380 mm. Para +x, acumulam-se as duas hastes da linha y < 0.
    assert [q["demand"] for q in edge if q["edge"] == "+x"] == pytest.approx([3700.0])
    # 370 > 315 mm. Em +y, conferem-se separadamente frente e fundo.
    assert sorted(q["demand"] for q in edge if q["edge"] == "+y") == pytest.approx(
        [1200.0, 2400.0]
    )


def test_combinacao_sem_cancelamento_de_borda(group):
    c, b, f = group
    t = [5000.0, 0.0, 15000.0, 3000.0]
    rods = c.anchor_forces(b, t, 4000.0, 0.0, "equal_four", 1945000.0)
    z = c.anchor_concrete(b, rods, 25.4, f, "equal_four", 6e4, 2e4)
    edge = [q for q in z["checks"] if q.get("virtual_perpendicular") is False]
    # Vx = 1000 ± 1850 N em cada haste, com contribuição nas duas faces.
    assert sum(q["demand"] for q in edge if q["edge"] == "+x") == pytest.approx(5700.0)
    assert sum(q["demand"] for q in edge if q["edge"] == "−x") == pytest.approx(1700.0)
    assert any(
        q["label"] == "Cone de tração" and q["demand"] == sum(t) for q in z["checks"]
    )
    assert all(q["ratio"] > 0 for q in z["checks"])
    assert z["envelope"]["beta_V"] >= max(r["shear"] for r in rods) / 2e4
    rods[-1]["mz"] = 0.0
    with pytest.raises(ValueError, match="torsor"):
        c.anchor_concrete(b, rods, 25.4, f, "equal_four", 6e4, 2e4)


def test_rejeita_torcao_invalida_e_preserva_legado(group):
    c, b, _ = group
    for mode in ("near_row", "equal_four"):
        args = b, [0.0] * 4, -13000.0, 5000.0, mode
        assert c.anchor_forces(*args) == c.anchor_forces(*args, mz=0.0)
        with pytest.raises(ValueError):
            c.anchor_forces(*args, mz=float("nan"))
    with pytest.raises(ValueError, match="quatro hastes"):
        c.anchor_forces(b, [0.0] * 4, -13000.0, 5000.0, "near_row", mz=1.0e6)


@pytest.mark.parametrize("mz", [-2.0e6, 2.0e6])
def test_solda_polar_e_seis_esforcos(group, mz):
    c, b, _ = group
    p = SimpleNamespace(d=250.0, bf=180.0, tf=12.0, tw=8.0, clear=205.0)
    n, mx, my, vx, vy = 1e5, 32e6, -4e6, 13e3, -8e3
    w = c.column_weld(b, p, n, mx, my, vx, vy, 6.0, 5.0, 10.0, 5.0, 75.0, mz=mz)
    lf, lw = 160.0, 195.0
    af, aw = 6.0 / sqrt(2), 5.0 / sqrt(2)
    a = 2 * (af * lf + aw * lw)
    ix = 2 * (af * lf * 125**2 + aw * lw**3 / 12)
    iy = 2 * (af * lf**3 / 12 + aw * lw * 4**2)
    assert w["inertia_tensor_mm4"][2][2] == pytest.approx(ix + iy)
    assert w["equilibrium"]["integrated_force_N"] == pytest.approx((vx, vy, -n))
    assert w["equilibrium"]["integrated_moment_about_origin_Nmm"] == pytest.approx(
        (-mx, -my, mz)
    )
    for s in w["segments"]:
        for end in s["endpoint_stresses"]:
            x, y, _ = end["point_mm"]
            assert end["sx_MPa"] == pytest.approx(vx / a - mz * y / (ix + iy))
            assert end["sy_MPa"] == pytest.approx(vy / a + mz * x / (ix + iy))
            assert end["sz_MPa"] == pytest.approx(-n / a - mx * y / ix + my * x / iy)
