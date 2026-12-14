"""Flexão das hastes e metal-base sob corte e torção. Unidades N e mm."""

from math import hypot, pi, sqrt
from pathlib import Path
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture(scope="module")
def assembly():
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60
    ).run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert not app.error and not app.exception
    from lro import base_biaxial_mc as mc
    from lro.base_biaxial_hastes import hardware_checks

    base = mc.Base(
        470, 340, 250, 180, 12, 19, 250, 50, 50, 30, 60, 4, 60000, 107500, 20
    )
    profile = SimpleNamespace(d=250, bf=180, tf=12, tw=8, clear=205)
    values = dict(
        mc.DATA, db='1"', at=390.97, h_grout=60, model="mitc4", path=mc.PATHS[2]
    )

    def run(rods, weld=None, **changes):
        return hardware_checks(
            base, profile, values | changes, mc.DETAIL['1"'], 25.4, rods, weld
        )

    return base, profile, mc, run


def _index(t, v, arm):
    area = pi * 25.4**2 / 4
    a = (t / area + v * arm / (25.4**3 / 6)) / 225
    b = v / area / 135
    return max(hypot(a, b), (a + b) / 1.3)


def test_graute_sem_apoio_nao_acumula_bracos(assembly):
    base, _, mc, run = assembly
    rods = mc.anchor_forces(base, [0, 5000, 15000, 10000], 30000, -40000, "equal_four")
    hw = run(rods)
    free = hw["free_arm"]
    assert free["arm_mm"] == pytest.approx(82.2)
    assert free["critical"]["id"] == "H3"
    assert any("H3" in s and "excede" in s for s in hw["warnings"])
    assert any("ABECE" in s and "1,0275" in s and "H3" in s for s in hw["notes"])
    assert all("após deslizamento" not in s for s in hw["notes"])
    gov = {c["id"]: c["ratio"] for c in hw["checks"]}
    for r, q in zip(rods, free["rows"], strict=True):
        assert r["id"] == q["id"]
        assert q["moment_Nmm"] == pytest.approx(1027500)
        assert q["ratio"] == pytest.approx(_index(r["tension"], 12500, 82.2))
        assert gov["rod_bending_" + r["id"]] == pytest.approx(
            _index(r["tension"], 12500, 19)
        )
    classic = run(rods, model="classic")
    assert "free_arm" not in classic
    assert classic["checks"] == hw["checks"]
    assert any("após deslizamento" in s for s in classic["notes"])
    assert "free_arm" not in run(mc.anchor_forces(base, [2000] * 4, 0, 0, "equal_four"))


def test_mesma_haste_sob_torcao_e_tracao(assembly):
    base, _, mc, run = assembly
    rods = mc.anchor_forces(base, [9000, 0, 0, 0], 3000, -4000, "equal_four", mz=200000)
    hw = run(rods)
    rows = hw["free_arm"]["rows"]
    for r, q in zip(rods, rows, strict=True):
        v = hypot(750 - 200000 * r["y"] / 194500, -1000 + 200000 * r["x"] / 194500)
        assert q["ratio"] == pytest.approx(_index(r["tension"], v, 82.2))
    assert not any("excede o limite" in s for s in hw["warnings"])


@pytest.mark.parametrize("mz", [-2e6, 2e6])
def test_metal_base_recebe_o_torsor(assembly, mz):
    base, profile, mc, run = assembly
    rods = mc.anchor_forces(base, [0] * 4, 0, 0, "equal_four", mz=mz)
    weld = mc.column_weld(base, profile, 0, 0, 0, 0, 0, 6, 5, 10, 5, 75, mz=mz)
    hw = run(rods, weld)
    force = {q["id"]: q["sd"] for q in hw["checks"]}
    # Duas linhas de 160 mm a y = ±125 e duas de 195 mm a x = ±4.
    af, aw = 6 / sqrt(2), 5 / sqrt(2)
    j = 2 * (af * 160 * (125**2 + 160**2 / 12) + aw * 195 * (4**2 + 195**2 / 12))
    for side in ("perfil", "placa"):
        assert force[f"metal_{side}_mesa"] == pytest.approx(
            abs(mz) * af * hypot(125, 80) / j
        )
        assert force[f"metal_{side}_alma"] == pytest.approx(
            2 * abs(mz) * aw * hypot(4, 97.5) / j
        )
