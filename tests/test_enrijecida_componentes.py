"""Regressões independentes da placa W com duas laterais contínuas."""

import json
import sys
from importlib import import_module
from math import hypot, isfinite, pi, sqrt
from pathlib import Path
from types import ModuleType
from zipfile import ZipFile

import pytest


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    root = Path(__file__).resolve().parents[1]
    temp = tmp_path_factory.mktemp("duas_laterais")
    with ZipFile(root / "codigo_lro.zip") as package:
        for name in package.namelist():
            if name == "data/profiles.json" or (name.startswith("lro/") and name.endswith(".py")):
                package.extract(name, temp)
    module = ModuleType("_base_w_continua")
    module.__path__ = [str(root / "base_analitica_overlay" / "lro"), str(temp / "lro")]
    sys.modules[module.__name__] = module
    try:
        yield import_module(module.__name__ + ".base_analitica")
    finally:
        for key in list(sys.modules):
            if key == module.__name__ or key.startswith(module.__name__ + "."):
                del sys.modules[key]


def case(model, **params):
    c = {**model.DEFAULTS, **params}
    result = model.calculate(c)
    assert result["c"] == c
    assert result["extra"]["issues"]
    assert not result["extra"]["env"]["passes"]
    for _, sd, rd, _, index in model.checks(result):
        if index is not None:
            assert isfinite(index) and index == pytest.approx(sd / rd)
    return result


@pytest.mark.parametrize("n", [4, 6, 8])
def test_uniform_pressure_and_reactions(model, n):
    s = case(model, n=n, N=75.0, Mx=0.0, My=0.0, Vx=0.0, Vy=0.0)
    q = 75000 / (320 * 480 - n * pi * 33**2 / 4)
    assert s["r"]["qmax"] == pytest.approx(q)
    assert s["r"]["cone"]["worst"] is None
    assert not s["extra"]["critical"]
    assert [v["m"] for v in s["extra"]["panels"]] == pytest.approx(
        [q * 240**2 / 8, q * 158**2 / 8, q * 81**2 / 2]
    )
    assert [v["V"] for v in s["extra"]["ends"]] == pytest.approx([18750.0] * 4)
    group = s["extra"]["group"]
    area = (2 * 136 * 8 + 2 * 220 * 6) / sqrt(2)
    assert group["area_mm2"] == pytest.approx(area)
    assert group["max_stress_MPa"] == pytest.approx(75000 / area)


@pytest.mark.parametrize(
    "n,layout,profile,factor",
    [
        (4, 0, "W 150 x 13,0", 0.2),
        (6, 0, "W 250 x 44,8", 1.0),
        (8, 0, "W 310 x 97,0 (H)", 3.0),
        (4, 1, "W 360 x 51,0", -1.0),
        (6, 1, "W 410 x 53,0", 0.25),
        (8, 1, "W 530 x 138,0*", -2.0),
    ],
)
def test_support_equilibrium_and_axis_reversal(model, n, layout, profile, factor):
    g = model.w_profiles()[profile]
    values = {
        "profile": profile,
        "B": g.bf + 240,
        "L": g.d + 240,
        "block_x": g.bf + 700,
        "block_y": g.d + 700,
        "depth": g.d + 800,
        "N": 84 * factor,
        "My": 0,
        "Vx": 0,
        "Vy": -36 * factor,
        "n": n,
        "layout": layout,
    }
    pos = case(model, **values, Mx=44 * factor)
    neg = case(model, **values, Mx=-44 * factor)
    for s in (pos, neg):
        p = s["p"]
        ends = s["extra"]["ends"]
        assert sum(a["V"] for a in ends) == pytest.approx(p["N"] * 1e3)
        assert sum(a["V"] * a["sign"] * (g.d - g.tf) / 2 for a in ends) == pytest.approx(p["Mx"] * 1e6)
        assert sum(a["V"] * a["line"] for a in ends) == pytest.approx(0, abs=1e-5)
        assert max(abs(x) for x in s["r"]["residual"]) < 1e-5
    assert pos["r"]["qmax"] == pytest.approx(neg["r"]["qmax"])
    for i, key in enumerate(("sigma", "tau", "ratio")):
        assert pos["extra"]["cuts"][i][key] == pytest.approx(neg["extra"]["cuts"][i][key])


def test_biaxial_eccentric_shear_group_includes_full_transfer(model):
    s = case(model, Mz=2.0, My=-17.0)
    out = s["extra"]
    group = out["group"]
    assert group["moment_about_centroid_Nmm"] == pytest.approx([-44e6 - 36e3 * 25, -17e6 - 48e3 * 25, 2e6])
    assert max(abs(x) for x in group["equilibrium"]["moment_origin_residual_Nmm"]) < 1e-6
    assert sum(a["line"] * a["V"] for a in out["ends"]) == pytest.approx(-17e6)
    assert any("torção" in t for t in out["issues"])


def test_plate_lever_elastic_compatibility_and_anchor_force(model):
    base = {"N": -84.0, "Mx": 0.0, "My": 0.0, "Vx": 0.0, "Vy": 0.0}
    thick = case(model, **base)
    thin = case(model, **base, tp=8.0)
    assert thick["r"]["rods"] == thin["r"]["rods"]
    assert all(not a["Q"] for a in thick["extra"]["lever"])
    lever = thin["extra"]["lever"][0]
    assert lever["Q"] > 0
    m, n, q, t = 41.0, 40.0, lever["Q"], 14000.0
    assert lever["b"] == pytest.approx(40 + 1.75 * m)
    inertia = (lever["b"] - 33) * 8**3 / 12
    # Zero end displacement of the cantilever under opposed actions.
    elongation = (t + q) / thin["p"]["ki"]
    beam = (t * m * m * n / 2 - q * (m * n * n + n**3 / 3)) / (2e5 * inertia)
    assert elongation == pytest.approx(beam)
    assert thin["extra"]["critical"]["nsteel"]["demand"] == pytest.approx(t + q)
    assert thin["extra"]["critical"]["pull"]["demand"] == pytest.approx(t + q)
    assert thin["extra"]["critical"]["cone"]["ratio"] > thick["extra"]["critical"]["cone"]["ratio"]
    assert any("Alavanca ativa" in issue for issue in thin["extra"]["issues"])


def test_fillet_limits_and_taper_peak(model):
    s = case(model, leg_web=9.0, leg_side=4.0, flat=4.0, grout_fc=30.0)
    legs = s["extra"]["legs"]
    assert legs[1]["used"] == pytest.approx(6.1)
    assert legs[3]["lo"] == 5.0
    assert any("2 fck" in t for t in s["extra"]["issues"])
    assert any("chanfro" in t for t in s["extra"]["issues"])
    assert s["extra"]["local_cr"] == pytest.approx(
        0.43 * pi**2 * 200000 / (12 * (1 - 0.3**2)) * (10 / 120) ** 2
    )
    st = s["extra"]["cuts"][0]
    assert st["sigma"] == pytest.approx(6 * abs(st["M"]) / (10 * st["height"] ** 2))
    for j in s["extra"]["ends"]:
        assert j["stress"] == pytest.approx(hypot(j["qz"], j["qx"]) / (sqrt(2) * 4))


def test_ligament_pullout_and_steel_factors(model):
    s = case(model, n=8, Vx=80.0, Vy=0.0)
    critical = s["extra"]["critical"]
    assert critical["bearing"]["lf"] == pytest.approx(40 - 33 / 2)
    assert critical["bearing"]["resistance"] == pytest.approx(1.2 * 23.5 * 25 * 400 / 1.35)
    assert critical["vsteel"]["resistance"] == pytest.approx(0.6 * 0.6 * 0.8 * s["at"] * 400)
    assert critical["pull"]["resistance"] == pytest.approx(0.7 * 8 * s["extra"]["nut"]["area"] * 30)
    assert critical["edge"]["face"] in ("+x", "+y", "−y")
    assert s["extra"]["fit"]["joint"] == pytest.approx(-2.725)


def test_zero_actions(model):
    s = case(model, N=0, Mx=0, My=0, Vx=0, Vy=0, Mz=0)
    assert all(j[-1] in (None, 0.0) for j in model.checks(s))


def test_json_restore_and_validation(model):
    c = {**model.DEFAULTS, "project": "Pé do pilar A-12", "Mx": -16.0, "core": 15.0, "arm": 22.0}
    raw = model.dump_case(c)
    assert model.load_case(raw) == c
    for payload in [b"{}", b"!" * 64001, raw.replace(b'"leg_web"', b'"abc"'), raw.replace(b"6.0", b"NaN")]:
        with pytest.raises(ValueError):
            model.load_case(payload)
    malformed = json.loads(raw)
    malformed["dados"]["profile"] = False
    with pytest.raises(ValueError):
        model.load_case(json.dumps(malformed).encode())


@pytest.mark.parametrize(
    "bad",
    [
        {"leg_side": 0},
        {"tp": 0},
        {"h": 5, "flat": 0},
        {"steel": "?"},
        {"n": True},
        {"N": float("inf")},
        {"plate_grade": "USI-CIVIL 350", "tp": 2},
    ],
)
def test_invalid_inputs(model, bad):
    with pytest.raises(ValueError):
        model.calculate(bad)
