"""Verificações sem acesso à rede, com equilíbrios por bisseção e valores de referência."""

import json
import sys
from importlib import import_module
from math import isfinite, pi, sqrt
from pathlib import Path
from types import ModuleType
from zipfile import ZipFile

import pytest


@pytest.fixture(scope="module")
def u(tmp_path_factory):
    """Carrega o motor da revisão e os catálogos históricos sem iniciar o Streamlit."""
    root = Path(__file__).resolve().parents[1]
    temp = tmp_path_factory.mktemp("uniaxial")
    with ZipFile(root / "codigo_lro.zip") as package:
        for name in package.namelist():
            if name == "data/profiles.json" or (name.startswith("lro/") and name.endswith(".py")):
                package.extract(name, temp)
    module = ModuleType("_base_tipo_1")
    module.__path__ = [str(root / "base_analitica_overlay" / "lro"), str(temp / "lro")]
    sys.modules[module.__name__] = module
    try:
        yield import_module("_base_tipo_1.base_uniaxial")
    finally:
        for key in list(sys.modules):
            if key == module.__name__ or key.startswith(module.__name__ + "."):
                del sys.modules[key]


def run(u, **changes):
    data = {**u.DEFAULTS, **changes}
    before = data.copy()
    result = u.calculate(data)
    assert data == before == result["data"]
    assert result["equations"] and all(len(row) == 4 and all(row) for row in result["equations"])
    assert len({c["id"] for c in result["checks"]}) == len(result["checks"])
    json.dumps(result, allow_nan=False)
    return result


def check(r, key):
    return next(c for c in r["checks"] if c["id"] == key)


def test_reference_by_bisection(u):
    r = run(u)
    assert r["status"] == "Atende no escopo verificado"
    assert r["case"] == "C3"
    g = r["geometry"]
    assert (g["L"], g["B"], g["a"], g["m"], g["n"]) == pytest.approx((517, 300, 208.5, 107.925, 83.2))
    # Resolver diretamente C × braço = M + N a, sem usar o discriminante do motor.
    lo, hi = 0.0, 467.0
    for _ in range(80):
        x = (lo + hi) / 2
        if (0.85 * 30 / 1.4 * 300 * x) * (467 - x / 2) < 100e6 + 400000 * 208.5:
            lo = x
        else:
            hi = x
    assert g["lc"] == pytest.approx(x)
    compression = 0.85 * 30 / 1.4 * 300 * x / 1000
    rod = (compression - 400) / 3
    assert g["C"] == pytest.approx(compression)
    assert g["ft"] == pytest.approx(rod)
    assert g["vr"] == pytest.approx(compression / 3)
    assert g["tp_min"] == pytest.approx(sqrt(x * (215.85 - x) * 2 * 0.85 * 30 / 1.4 * 1.1 / 345))
    assert g["db_min"] == pytest.approx(sqrt(4000 * rod * 1.35 / (300 * pi)))
    assert g["ft_rd"] == pytest.approx(112.601662)
    assert check(r, "flange_cjp")["sd"] == pytest.approx(200 + 100000 / 303.8)
    assert check(r, "web_cjp")["sd"] == pytest.approx(52500 / (271 * 7.6))


@pytest.mark.parametrize(
    ("n", "m", "case"),
    [
        (400.0, 0.0, "C1"),
        (400.0, 55.0, "C2"),
        (400.0, 100.0, "C3"),
        (-170.0, 0.0, "T1"),
        (-250.0, 40.0, "T2"),
        (-250.0, 60.0, "T3"),
        (0.0, 15.0, "M0"),
        (0.0, 0.0, "V"),
    ],
)
@pytest.mark.parametrize("nb", [4, 6, 8])
def test_equilibrium_both_signs_and_line_counts(u, n, m, case, nb):
    results = []
    for sign in (1, -1):
        result = run(u, nb=nb, axial=n, moment=sign * m, shear=0.0)
        assert result["case"] == case
        g = result["geometry"]
        rods = g["anchors"]
        assert len(rods) == len({(a["x"], a["y"]) for a in rods}) == nb
        assert all(a["ft"] >= 0 for a in rods)
        assert 0 <= g["lc"] <= g["L"]
        assert g["sigma_sd"] * g["B"] * g["lc"] == pytest.approx(1000 * g["C"])
        assert g["C"] - sum(a["ft"] for a in rods) == pytest.approx(n, abs=1e-8)
        moment = g["C"] * sign * (g["L"] - g["lc"]) / 2 - sum(a["ft"] * a["x"] for a in rods)
        assert moment == pytest.approx(1000 * sign * m, abs=1e-7)
        if case in ("T1", "T2"):
            assert g["ft"] == pytest.approx((-n + m * 1000 / 208.5) / nb)
            assert g["vr"] == g["sigma_sd"] == 0
            assert g["tp_min"] == pytest.approx(sqrt(2 * nb * g["ft"] * 1000 * 57.925 * 1.1 / (g["B"] * 345)))
        if case == "M0":
            assert g["e"] is None and g["C"] == pytest.approx(g["T"])
            assert any("extensão" in text for text in result["notes"])
        if case == "V":
            assert result["status"] == "Sem solicitação"
        results.append(g)
    plus, minus = results
    assert plus["tp_min"] == pytest.approx(minus["tp_min"])
    assert [a["ft"] for a in plus["anchors"]] == pytest.approx([a["ft"] for a in reversed(minus["anchors"])])


def test_boundaries_and_tiny_contact(u):
    limit = (517 - 400000 / (0.85 * 30 / 1.4 * 300)) * 400 / 2000
    assert run(u, moment=limit)["case"] == "C2"
    assert run(u, moment=limit + 1e-7)["case"] == "C3"
    limit = 250 * 208.5 / 1000
    t2 = run(u, axial=-250.0, moment=limit)
    assert t2["case"] == "T2" and t2["geometry"]["ft_min"] == pytest.approx(0.0)
    t3 = run(u, axial=-250.0, moment=limit + 1e-8)
    assert t3["case"] == "T3" and 0 < t3["geometry"]["lc"] < 1e-6
    for n in (-1e-9, 1e-9):
        assert run(u, axial=n, moment=55.0)["geometry"]["lc"] == pytest.approx(
            run(u, axial=0.0, moment=55.0)["geometry"]["lc"]
        )
    assert run(u, axial=2000.0, moment=0.0)["geometry"]["vr"] == pytest.approx(4 * 517 * 300 / 1000)
    c3 = run(u, axial=800.0, moment=200.0)
    assert c3["case"] == "C3" and c3["geometry"]["lc"] >= 107.925
    assert c3["geometry"]["lmax"] == pytest.approx(107.925)


@pytest.mark.parametrize(
    "changes",
    [
        {"axial": 1.0e5},
        {"moment": 10000.0},
        {"axial": -100.0, "moment": -10000.0},
        {"fc": 19.0},
        {"fc": 51.0},
        {"path": "Chave de cisalhamento", "lug_bv": 60.0},
    ],
)
def test_blocked_actions_not_zeroed(u, changes):
    r = run(u, **changes)
    assert r["status"] == "Fora do domínio" and r["issues"]
    g = r["geometry"]
    assert all(g[k] is None for k in ("ft", "tp_min", "lc", "C", "T", "vr"))
    assert all(a["ft"] is a["vr"] is None for a in g["anchors"])


def test_errata_geometry_and_sizes(u):
    minima = [900, 900, 900, 1100, 1300, 1600, 1800]
    for label, dim in zip(u.ANCHORS, minima, strict=True):
        info = u.geometry({**u.DEFAULTS, "bolt": label, "block_l": dim, "nb": 8})
        assert info["Nb_min"] == dim
        assert info["block_h_min"] == max(info["h1"] + 100, info["block_l_min"])
        assert info["B"] == 3 * info["a2"] + 2 * info["a1"]
        assert info["block_b_min"] == info["B"] + 2 * max(info["en"], info["a3"] - info["a1"])
    g = run(u, block_l=1200.0)["geometry"]
    assert (g["block_l_min"], g["block_b_min"], g["block_h_min"]) == (900, 520, 1200)
    assert (g["da_max"], g["washer_hole"], g["S"], g["rebar_diameter"]) == pytest.approx(
        (213.65, 26.9, 125, 12.5)
    )
    r = run(u, bolt='3/4"', nb=4, block_l=800.0, block_b=200.0, block_h=800.0, grout_fc=50.0, plate='1/4"')
    assert r["status"] == "Não atende à combinação"
    for k in ("width", "block_l", "block_b", "block_h", "grout", "plate"):
        assert not check(r, k)["ok"]


def test_exclusive_paths_and_washer_weld(u):
    r = run(u, axial=-250.0, moment=40.0)
    assert not check(r, "shear")["ok"] and check(r, "shear")["ratio"] is None
    assert r["geometry"]["vr"] == 0.0
    r = run(u, path=u.PATHS[1])
    g = r["geometry"]
    fv = 0.45 * pi * 25.4**2 / 4 * 400 / 1.35 / 1000
    alpha = 1.45 * (38.1 + 4) / 25.4 * 400 / 250 * 1.1 / 1.35
    for rod in g["anchors"]:
        expected = (sqrt((1 + alpha**2) * fv**2 - (0.533 * rod["ft"]) ** 2) - alpha * 0.533 * g["ft"]) / (
            1 + alpha**2
        )
        assert rod["vr"] == pytest.approx(expected)
    assert g["vr"] == pytest.approx(sum(a["vr"] for a in g["anchors"]))
    assert g["vr"] != pytest.approx(g["vr_friction"])
    assert check(r, "washer_hole")["sd"] == pytest.approx(fv)
    assert check(r, "washer_hole")["rd"] == pytest.approx(1.2 * (75 - 26.9) / 2 * 8 * 450 / 1350)
    assert check(r, "weld_metal")["rd"] == pytest.approx(0.6 * 485 * 6 / sqrt(2) / 1.35)
    assert not check(run(u, path=u.PATHS[1], weld=7.0), "weld_max")["ok"]
    assert not check(run(u, path=u.PATHS[1], weld=2.0), "weld_min")["ok"]
    r = run(u, axial=-1100.0, moment=0.0, path=u.PATHS[1])
    assert not check(r, "tension")["ok"]
    assert r["geometry"]["vr"] == 0.0


def test_lug_moment_correction_can_reverse_compression(u):
    r = run(u, path=u.PATHS[2], moment=1.0, shear=-35.0)
    g = r["geometry"]
    assert g["ME"] == pytest.approx(1 - 35 * 0.1581)
    assert g["xc"] < 0
    assert g["vr"] == pytest.approx(1.7 * 30 / 1.4 * 120 * 150 / 1000)
    assert check(r, "lug_plate")["sd"] == pytest.approx(sqrt(2 * 35000 * 240 * 1.1 / (150 * 345)))
    r = run(u, path=u.PATHS[2], lug_plate='2"', lug_bh=320.0, lug_bv=1100.0)
    assert all(not check(r, k)["ok"] for k in ("lug_width", "lug_tmax", "lug_depth"))


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("axial", True),
        ("moment", float("nan")),
        ("shear", float("-inf")),
        ("nb", 4.0),
        ("nb", 5),
        ("project", "abc\x00"),
        ("bolt", "M24"),
        ("profile", "não consta"),
        ("plate", ""),
        ("block_h", 0.0),
        ("block_b", -5.0),
        ("steel", "ASTM A992"),
        ("path", "somar"),
    ],
)
def test_bad_data_and_unmapped_weak_axis(u, key, value):
    with pytest.raises(ValueError):
        u.calculate({**u.DEFAULTS, key: value})
    with pytest.raises(ValueError):
        u.calculate({**u.DEFAULTS, "My": 30.0})


def test_catalogue_and_reversals(u):
    # Percorre o catálogo todo com esforços pequenos e grandes, ambos os sinais e cada dispositivo.
    names = list(u.w_profiles())
    assert len(names) >= 95
    for i, name in enumerate(names):
        for j, (n, m, v) in enumerate(((30.0, -2.0, 3.0), (-90.0, 20.0, -10.0), (600.0, -140.0, 80.0))):
            r = run(
                u,
                profile=name,
                axial=n,
                moment=m,
                shear=v,
                nb=(4, 6, 8)[j],
                path=u.PATHS[j],
                bolt=list(u.ANCHORS)[i % 7],
                block_l=2000.0,
                block_b=1500.0,
                block_h=2200.0,
            )
            g = r["geometry"]
            if r["status"] == "Fora do domínio":
                assert r["issues"] and g["lc"] is None
                continue
            assert all(
                isfinite(g[key]) and g[key] >= 0 for key in ("vr", "lc", "C", "T", "ft", "db_min", "tp_min")
            )
            assert g["residual_n"] == pytest.approx(0.0, abs=1e-7)
            assert g["residual_m"] == pytest.approx(0.0, abs=1e-7)
            if r["status"] == "Atende no escopo verificado":
                assert all(row["ok"] for row in r["checks"]) and not r["issues"]


def test_only_active_path_requires_dimensions(u):
    inactive = run(u, weld=0.0, lug_bh=0.0, lug_bv=0.0)
    assert inactive["status"] == "Atende no escopo verificado"
    for key, path in (("weld", u.PATHS[1]), ("lug_bh", u.PATHS[2]), ("lug_bv", u.PATHS[2])):
        with pytest.raises(ValueError):
            run(u, **{key: 0.0, "path": path})
    r = run(u, path=u.PATHS[2], lug_bv=1010.0)
    assert r["status"] == "Não atende à combinação"
    assert any("fundo do bloco" in item for item in r["issues"])
    assert not any(c["id"] == "lug_depth" and c["ok"] for c in r["checks"])


def test_four_external_rods_match_legacy_equilibrium(u):
    """Compara os motores no domínio comum, inclusive quando o detalhe é reprovado."""
    legacy = import_module("_base_tipo_1.base_plate")
    loads = [
        (400.0, 0.0),
        (150.0, 12.0),
        (150.0, 42.0),
        (-120.0, 0.0),
        (-100.0, 12.0),
        (-100.0, 62.0),
        (0.0, -50.0),
    ]
    for name, profile in u.w_profiles().items():
        for bolt, db in u.ANCHORS.items():
            for axial, moment in loads:
                data = {**u.DEFAULTS, "profile": name, "bolt": bolt, "nb": 4, "axial": axial, "moment": moment}
                r = u.calculate(data)
                g = r["geometry"]
                c = legacy.BasePlate(
                    profile,
                    tp=g["tp"],
                    db=db,
                    a1=g["a1"],
                    a2=g["a2"],
                    plate_steel=data["steel"],
                    N=axial * 1000,
                    M=moment * 1e6,
                )
                ref = legacy.reactions(c)
                assert ref["case"] == r["case"]
                fields = (
                    ("lc", "lc", 1.0),
                    ("Ft_max", "ft", 1000.0),
                    ("C", "C", 1000.0),
                    ("T_total", "T", 1000.0),
                    ("t_required", "tp_min", 1.0),
                    ("db_required", "db_min", 1.0),
                    ("sigma", "sigma_sd", 1.0),
                )
                for before, after, scale in fields:
                    assert g[after] * scale == pytest.approx(ref[before], abs=1e-7, rel=1e-10)


def test_internal_type1_reader_preserves_historical_projects(u):
    """Hiding the old form must not convert external anchors to another model."""
    catalog = import_module("_base_tipo_1.base_plate_catalog")
    versions = set()
    with ZipFile(Path(__file__).resolve().parents[1] / "codigo_lro.zip") as package:
        for name in package.namelist():
            if not name.startswith("examples/") or not name.endswith(".json"):
                continue
            data = json.loads(package.read(name))
            if not isinstance(data, dict) or data.get("connection_type") not in {
                "base_plate", "base_plate_fixed", "base_plate_type1_legacy"
            }:
                continue
            versions.add(data["schema_version"])
            before = catalog.load_project(data)
            after = catalog.load_project(before.to_dict())
            assert catalog.catalog_family(after) == catalog.FIXED
            assert after.model_type == before.model_type == 1
            assert (after.base_fixity, after.N, after.M, after.V) == (
                before.base_fixity, before.N, before.M, before.V)
    assert {1, 2} <= versions
