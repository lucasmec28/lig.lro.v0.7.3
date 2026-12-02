import json
from pathlib import Path

import numpy as np
import pytest

from tools.base_cfe.bearing_balance import summarize
from tools.base_cfe.rigid_bed import reference
from tools.base_cfe.stiffened_test1 import specimen
from tools.base_cfe.twist_benchmark import exact_displacement


def test_bed_at_kern_continuity_and_opposite_edges():
    assert reference(1.2e6) == pytest.approx((180.0, 2 * 40000 / (180 * 140), 30.0))
    assert reference(-3e6) == pytest.approx((45.0, 2 * 40000 / (45 * 140), -75.0))
    with pytest.raises(ValueError):
        reference(3.6e6)


def test_face_balance_rejects_missing_washer_and_recovers_moment_reference():
    path = (
        Path(__file__).resolve().parents[1] / "docs" / "BASE_SECOES_ALINHADAS_R09.json"
    )
    faces = json.loads(path.read_text())["global_models"]["E"]["contact_N_Nmm"]
    expected = np.array([1000.0, -20000.0, 1500000.0])
    r = summarize(faces, 25.0, expected)
    assert abs(r["sum_contact_and_load_Fx_Fz_My"][2]) < 20.0
    assert r["faces"]["PLATE_BOTTOM/GROUT_TOP"]["effective_x_mm"] == pytest.approx(
        51.0798, abs=0.0001
    )
    del faces["A2_WASHER_BOTTOM/PLATE_A2_UPPER"]
    with pytest.raises(ValueError, match="inventory"):
        summarize(faces, 25.0, expected)


def test_harmonic_solution_gives_signed_twist_and_zero_free_surface_tractions():
    # Centered derivatives on three independent interior points at z=T or z=0.
    e, nu, t = 200000.0, 0.30, 25.0
    points = np.array([[40.0, 30.0, 0.0], [40.0, 50.0, 25.0], [40.0, 70.0, 25.0]])
    delta = 1.0e-4
    grad = np.stack(
        [
            (exact_displacement(points + v) - exact_displacement(points - v))
            / (2 * delta)
            for v in delta * np.eye(3)
        ],
        axis=2,
    )
    eps = (grad + grad.transpose(0, 2, 1)) / 2
    stress = e / (1 + nu) * eps + e * nu / ((1 + nu) * (1 - 2 * nu)) * np.trace(
        eps, axis1=1, axis2=2
    )[:, None, None] * np.eye(3)
    assert np.abs(stress[:, :, 2]).max() < 1e-6
    moment = stress[:, 0, 1] * t**3 / (12 * (points[:, 2] - t / 2))
    np.testing.assert_allclose(moment, [-127.0, 3.0, 133.0], atol=1e-5)


def test_specimen_has_zero_axial_load_and_elastic_force_couple():
    r = specimen(16)
    assert sum(r["row_reactions_N"]) + r["reaction_grout_N"] == pytest.approx(
        0.0, abs=1e-7
    )
    assert r["K_kNm_rad"] == pytest.approx(r["moment_kNm"] / r["plate_rotation_rad"])


def test_grout_footprint_and_closed_form_nuts_only_limit():
    from tools.base_cfe.stiffened_test1 import A_THREAD, ROW_X, THREAD_YIELD

    rods = specimen(16, grout_footprint="no_grout")
    assert rods["K_kNm_rad"] == pytest.approx(
        4 * rods["rod_stiffness_N_mm"] * ROW_X**2 / 1e6
    )
    assert rods["pure_axial_first_rod_yield_kNm"] == pytest.approx(
        4 * ROW_X * A_THREAD * THREAD_YIELD / 1e6
    )
    assert rods["centroid_grout_mm"] is None
    diamond = specimen(16, grout_footprint="inscribed_diamond")
    assert rods["K_kNm_rad"] < diamond["K_kNm_rad"] < specimen(16)["K_kNm_rad"]


def test_pardiso_confirmation_requires_the_actual_factorization_notice():
    from tools.base_cfe.run import confirms_pardiso

    assert confirms_pardiso(
        "Factoring the system of equations using the symmetric pardiso solver"
    )
    assert confirms_pardiso(
        "Factoring the system of equations using the unsymmetric pardiso solver"
    )
    assert not confirms_pardiso(
        "PARDISO was requested. Factoring the system of equations using the symmetric spooles solver"
    )


def test_pressure_moment_limits_are_sharp_and_reflect_both_bearing_and_rod():
    from tools.base_cfe.wing_moment import external_bounds, pressure_bounds

    low, high = pressure_bounds(40000.0, 75.0, 90.0, 40.0)
    assert low == 1400000.0  # all of the 45 mm triangle lies beyond x=40
    assert high == pytest.approx(40000.0 * (165.0 / 180.0) * 50.0)
    faces = {
        "PLATE_BOTTOM/GROUT_TOP": {
            "action_on_upper_N_Nmm": [0, 0, 20000, 0, -1500000, 0]
        },
        "A2_WASHER_BOTTOM/PLATE_A2_UPPER": {
            "action_on_upper_N_Nmm": [0, 0, -1000, 0, -65000, 0]
        },
    }
    b = external_bounds(faces, -1, {"A2": [-78.0, -52.0]}, 90.0, 40.0, 2)
    assert b["hardware_Nmm"] == -50000.0
    with pytest.raises(ValueError, match="crosses"):
        external_bounds(faces, -1, {"A2": [-50.0, -30.0]}, 90.0, 40.0, 2)


def test_alternate_patch_solver_requires_both_pin_and_version(tmp_path, monkeypatch):
    import hashlib
    from types import SimpleNamespace
    from tools.base_cfe.section_patch import patch_binary

    solver = tmp_path / "ccx"
    solver.write_bytes(b"test solver")
    digest = hashlib.sha256(solver.read_bytes()).hexdigest()
    assert patch_binary(solver, digest, None, {}) == digest
    with pytest.raises(ValueError, match="pin"):
        patch_binary(solver, "old", None, {})
    monkeypatch.setattr(
        "tools.base_cfe.section_patch.subprocess.run",
        lambda *a, **kw: SimpleNamespace(returncode=0, stdout="Version 2.23"),
    )
    with pytest.raises(ValueError, match="2.24"):
        patch_binary(solver, "old", digest, {})


def test_reference_rods_under_centred_load_and_reversed_pure_moment():
    from tools.base_cfe.anchor_benchmark_gomez import RigidBase

    kernel = RigidBase(12, 25.4)
    tension, slope = kernel.forces(40000.0, 0.0)
    assert tension == 0.0
    assert slope == pytest.approx(0.0, abs=1e-12)
    pos = kernel.forces(0.0, 10e6)
    neg = kernel.forces(0.0, -10e6)
    assert pos[0] == pytest.approx(neg[0])
    assert pos[1] == pytest.approx(-neg[1])
    assert kernel.forces(0.0, 20e6)[0] == pytest.approx(2 * pos[0])


def test_plate_tiles_integrate_exact_torque_through_depth(monkeypatch):
    from tools.base_cfe.plate_tiles import evaluate
    from tools.base_cfe.twist_benchmark import E, NU, T, WINDOW, mesh

    xyz, cells = mesh(1, False)
    u = np.zeros_like(xyz)
    shear_modulus = E / (2 * (1 + NU))
    u[:, 1] = 36 / (shear_modulus * T**3) * (xyz[:, 0] - 40) * (xyz[:, 2] - T / 2)
    meta = {
        "window": WINDOW,
        "cut": {"origin_mm": [40, 50, T / 2]},
        "frd_sha256": "example",
    }
    monkeypatch.setattr(
        "tools.base_cfe.plate_tiles.read_patch",
        lambda _: (meta, xyz, u, {"PLATE": cells}, (E, NU), None),
    )
    result = evaluate(None, across=4, deep=5)
    for side in result["Mnt_Nmm_per_mm"].values():
        assert side["total"] == pytest.approx(3.0)
        parts = np.array(side["contributions"])
        np.testing.assert_allclose(parts.sum(axis=1), 0.75)
        np.testing.assert_allclose(parts[:, 0], parts[:, -1])


def test_unit_resistances_keep_each_original_interval_and_source(tmp_path, monkeypatch):
    from tools.base_cfe.unit_resistance import evaluate
    import json

    output = {"frd": "source"}
    model = {
        "input": {
            "base": {
                "connection": {
                    "rib_fillet_leg": 6,
                    "flange_stiffener_t": 12,
                    "column": {"tf": 10},
                }
            }
        }
    }
    monkeypatch.setattr(
        "tools.base_cfe.unit_resistance.verified_run",
        lambda _: ({"model_sha256": "mesh", "output_sha256": output}, model),
    )
    record = {
        "whole_mean_MPa": 8.0,
        "mean_MPa": 8.0,
        "unit_lengths": [{"length_interval_mm": [0, 1], "resultant_N_per_mm": 200}],
    }
    (tmp_path / "unit_welds.json").write_text(
        json.dumps(
            {
                "model_sha256": "mesh",
                "output_sha256": output,
                "leg_mm": 6,
                "throats": {"w": {"minus": record}},
            }
        )
    )
    cjp = [
        {"height_mm": [0, 1], "normal_N_per_mm": -500, "shear_N_per_mm": 20},
        {"height_mm": [1, 2], "normal_N_per_mm": 10, "shear_N_per_mm": 400},
    ]
    (tmp_path / "unit_cjp.json").write_text(
        json.dumps(
            {
                "model_sha256": "mesh",
                "outputs": output,
                "joints": {"rib": {"face": {"unit_lengths": cjp}}},
            }
        )
    )
    result = evaluate(tmp_path, 485, 250, 345)
    assert result["fillets"]["global"]["governing"]["ratio"] == pytest.approx(
        200 / (0.6 * 485 * 6 / np.sqrt(2) / 1.35)
    )
    assert result["cjp"]["rib"]["normal"]["shear_Sd_N_per_mm"] == 20
    assert result["cjp"]["rib"]["shear"]["normal_Sd_N_per_mm"] == 10
    assert result["cjp"]["rib"]["normal"]["ratio"] == pytest.approx(
        500 * 1.1 / (250 * 10)
    )
    local = tmp_path / "local.json"
    local.write_text(json.dumps({"source_frd_sha256": "different", "leg_mm": 6}))
    with pytest.raises(ValueError, match="matching global"):
        evaluate(tmp_path, 485, 250, 250, [local])
