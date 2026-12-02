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
