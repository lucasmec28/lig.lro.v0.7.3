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
                    "stiffener_detail": "both",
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

    c = model["input"]["base"]["connection"]
    c.update(
        rib_steel="ASTM A36",
        rib_weld_fu=485.0,
        column_weld={"column_steel": "ASTM A572 Gr.50"},
    )
    specified = evaluate(tmp_path)
    assert specified["assumed_strengths_MPa"] == {
        "weld_fu": 485.0,
        "rib_fy": 250.0,
        "flange_fy": 345.0,
    }
    assert set(specified["material_source"].values()) == {"project"}
    assert specified["CJP_Rd_N_per_mm"] == result["CJP_Rd_N_per_mm"]
    diagnostic = evaluate(tmp_path, 500.0)
    assert diagnostic["material_source"]["weld_fu"] == "explicit_diagnostic"
    assert diagnostic["material_source"]["rib_fy"] == "project"

    model["input"]["base"]["connection"]["stiffener_detail"] = "web"
    (tmp_path / "unit_cjp.json").unlink()
    web_only = evaluate(tmp_path, 485)
    assert web_only["cjp"] == {} and web_only["CJP_Rd_N_per_mm"] == {}
    assert set(web_only["assumed_strengths_MPa"]) == {"weld_fu"}


def test_whole_throat_and_same_intervals_are_checked_even_if_the_peak_moves():
    from tools.base_cfe.unit_convergence import paired_units

    def record(values):
        units = [
            dict(length_interval_mm=[i, i + 1], resultant_N_per_mm=v)
            for i, v in enumerate(values)
        ]
        return {
            "leg_mm": 6.0,
            "throats": {"joint": {"minus": {"mean_MPa": 5.0, "unit_lengths": units}}},
        }

    left, right = record([5.0, 20.0, 0.0]), record([21.0, 5.0, 0.0])
    row = paired_units(left, right, 5)["joint/minus"]
    assert row["peak_N_per_mm"]["percent"] == pytest.approx(100 / 21)
    assert row["peak_intervals_mm"] == [[1, 2], [0, 1]]
    assert row["exceeding_units"] == 2
    assert row["worst_fixed_unit"]["interval_mm"] == [0, 1]
    right["throats"]["joint"]["minus"]["unit_lengths"][0]["length_interval_mm"] = [
        0.1,
        1,
    ]
    with pytest.raises(ValueError, match="intervals"):
        paired_units(left, right, 5)


def test_complete_model_balances_six_components_and_detects_missing_anchor():
    from tools.base_cfe.bearing_balance import model_balance

    pairs = {("PLATE_BOTTOM", "GROUT_TOP"): [0, 0, 40000, 0, 0, 0]}
    for anchor in ("A1", "A2", "A3", "A4"):
        pairs[(anchor + "_GROUT_SHAFT", "GROUT_" + anchor)] = [0] * 6
        pairs[("PLATE_" + anchor + "_LOWER", anchor + "_LOWER_TOP")] = [0] * 6
        pairs[(anchor + "_WASHER_BOTTOM", "PLATE_" + anchor + "_UPPER")] = [0] * 6
        pairs[(anchor + "_PLATE_SHAFT", "PLATE_" + anchor + "_HOLE")] = [0] * 6
    pairs[("A1_PLATE_SHAFT", "PLATE_A1_HOLE")] = [10, 30, 0, -750, 250, 400]
    load = dict(force=[10, 30, -40000], moment_at_plate_top=[0, 0, 400])
    model = dict(
        symmetry_y=False,
        sets=dict.fromkeys(("A1", "A2", "A3", "A4")),
        input=dict(
            base=dict(connection=dict(tp=25, shear_path="anchors")),
            local=dict(plate_length=180),
        ),
    )
    report = model_balance({"load_equilibrium": load}, model, pairs)
    assert len(report["nominal_load_plus_contact"]) == 6
    assert report["relative_nominal_residual"] == 0
    assert report["vertical_force_on_modeled_upper_N"]["grout"] == 40000
    load["moment_at_plate_top"][2] += 360
    assert model_balance({"load_equilibrium": load}, model, pairs)[
        "relative_nominal_residual"
    ] == pytest.approx(2 / 40000)
    without_a3 = {k: v for k, v in pairs.items() if "A3" not in "/".join(k)}
    with pytest.raises(ValueError, match="inventory"):
        model_balance({"load_equilibrium": load}, model, without_a3)


def test_open_grout_plane_leaves_only_hardware_in_wing():
    from tools.base_cfe.wing_moment import external_bounds

    faces = {
        "PLATE_BOTTOM/GROUT_TOP": {"action_on_upper_N_Nmm": [0] * 6},
        "A1_WASHER_BOTTOM/PLATE_A1_UPPER": {
            "action_on_upper_N_Nmm": [0, 0, -50, 0, 3000, 0]
        },
    }
    wing = external_bounds(faces, 1, {"A1": [50, 70]}, 90, 40, 1)
    assert wing["total_bounds_Nmm"] == [-1000, -1000]


def test_load_envelope_retains_signed_concurrent_components_and_matching_build():
    from copy import deepcopy
    from tools.base_cfe.load_envelope import envelope

    a = dict(
        signature="same",
        actions=dict(N=40000, M=3e6, V=2000),
        assumed_strengths_MPa={"weld_fu": 485},
        model_sha256="meshA",
        frd_sha256="a",
        interface_Fz_N={"grout": 3500},
        demands={
            "shank/A2/shear_N": dict(value=30, wrench_N_Nmm=[30, 0, 5, 40, 0, 0]),
            "shank/A2/bending_Nmm": dict(value=40, wrench_N_Nmm=[30, 0, 5, 40, 0, 0]),
        },
    )
    b = deepcopy(a)
    b.update(actions=dict(N=40000, M=-3e6, V=-2000), frd_sha256="b")
    b["demands"]["shank/A2/shear_N"].update(
        value=50, wrench_N_Nmm=[0, -50, 20, -10, 0, 0]
    )
    b["demands"]["shank/A2/bending_Nmm"].update(
        value=10, wrench_N_Nmm=[0, -50, 20, -10, 0, 0]
    )
    result = envelope({"pos": a, "neg": b})["governing"]
    assert result["shank/A2/shear_N"]["case"] == "neg"
    assert result["shank/A2/shear_N"]["wrench_N_Nmm"][3] == -10
    assert result["shank/A2/bending_Nmm"]["case"] == "pos"
    b["signature"] = "another leg"
    with pytest.raises(ValueError, match="Connection"):
        envelope({"pos": a, "neg": b})
    with pytest.raises(ValueError, match="Duplicate"):
        envelope({"initial": a, "repeated": deepcopy(a)})


def test_common_curvature_recovers_given_moment_and_axial_force():
    from tools.base_cfe.wing_moment import plane_section_reference

    parts = {
        "base": dict(
            area_mm2=1000.0,
            centroid_z_mm=5.0,
            inertia_y_mm4=1000 * 10**2 / 12,
            axial_N=200.0,
        ),
        "rib": dict(
            area_mm2=200.0,
            centroid_z_mm=20.0,
            inertia_y_mm4=200 * 20**2 / 12,
            axial_N=100.0,
        ),
    }
    report = plane_section_reference(parts, -12000.0)
    predicted = report["members"]
    assert sum(
        p["axial_N_at_common_curvature"] for p in predicted.values()
    ) == pytest.approx(300)
    origin_moment = sum(
        p["moment_Nmm_at_own_centroid"]
        + p["axial_N_at_common_curvature"] * parts[name]["centroid_z_mm"]
        for name, p in predicted.items()
    )
    assert origin_moment == pytest.approx(12000.0)


def test_in_plane_linearization_recovers_exact_membrane_and_biaxial_bending():
    from tools.base_cfe.plane_cuts import SectionField
    from tools.base_cfe.plate_strength_field import plate_faces
    from tools.base_cfe.twist_benchmark import E, NU, T, mesh

    xyz, cells = mesh(1, False)
    field = SectionField(xyz[cells], np.zeros_like(xyz[cells]), E, NU)
    z = xyz[cells[:, :4], 2] - T / 2
    membrane = np.array([[12.0, 7.0, 0.0], [7.0, 4.0, 0.0], [0.0, 0.0, 0.0]])
    slope = np.array([[2.0, -1.0, 0.0], [-1.0, -3.0, 0.0], [0.0, 0.0, 0.0]])
    field.stress = membrane + z[:, :, None, None] * slope
    result = field.cut(
        0,
        40.0,
        [40.0, 50.0, T / 2],
        bounds=[(1, 30.0, 70.0), (2, 0.0, T)],
        tensor_first_z=True,
    )
    np.testing.assert_allclose(result["area_mean_tensor_MPa"], membrane, atol=1e-9)
    np.testing.assert_allclose(
        result["area_mean_z_tensor_MPa_mm"], slope * T * T / 12, atol=1e-9
    )
    surfaces = plate_faces(
        result["area_mean_tensor_MPa"], result["area_mean_z_tensor_MPa_mm"], T
    )
    for side, distance in (("bottom", -T / 2), ("top", T / 2)):
        exact = membrane + distance * slope
        row = surfaces[side]
        np.testing.assert_allclose(
            [row["sigma_x_MPa"], row["sigma_y_MPa"], row["tau_xy_MPa"]],
            exact[[0, 1, 0], [0, 1, 1]],
        )
        assert row["equivalent_in_plane_MPa"] == pytest.approx(
            np.sqrt(
                exact[0, 0] ** 2
                + exact[1, 1] ** 2
                - exact[0, 0] * exact[1, 1]
                + 3 * exact[0, 1] ** 2
            )
        )


def test_imported_global_result_is_bound_to_current_project_and_finite_values():
    from base_plate_overlay.lro.base_mef_result import (
        SCHEMA,
        project_digest,
        read_for_project,
    )

    project = {"connection": {"rib_fillet_leg": 6.0, "M": -3000000.0}}
    packet = dict(
        schema=SCHEMA,
        qualified_for_design=False,
        project_sha256=project_digest(project),
        model_sha256="a" * 64,
        input_sha256="b" * 64,
        frd_sha256="c" * 64,
        rows=[["A4", "Tração", 3.2, "kN"]],
        assembly=[["Haste", "Diâmetro", 17, "mm"]],
    )
    assert read_for_project(json.dumps(packet), project)["rows"] == packet["rows"]
    with pytest.raises(ValueError, match="diferem"):
        read_for_project(
            json.dumps(packet), {"connection": {"rib_fillet_leg": 5.0, "M": -3000000.0}}
        )
    packet["rows"][0][2] = float("nan")
    with pytest.raises(ValueError, match="inválida"):
        read_for_project(json.dumps(packet), project)
    packet["qualified_for_design"] = True
    with pytest.raises(ValueError, match="Formato"):
        read_for_project(json.dumps(packet), project)
