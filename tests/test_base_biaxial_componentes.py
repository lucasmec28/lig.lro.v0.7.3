"""Regressão da reconstrução. Unidades internas N, mm e MPa."""
from dataclasses import replace
from math import hypot, pi, sqrt
from pathlib import Path
from types import SimpleNamespace

import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture(scope="module")
def package():
    path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(str(path), default_timeout=60).run()
    app.button(key="nav_guide_card_base_w_biaxial").click().run()
    assert not app.exception and not app.error
    from lro import base_biaxial_componentes as comp
    from lro.base_biaxial import Base
    b = Base(450, 320, 250, 180, 12, 25, 250, 40, 40, 30, 60, 1, 60000, 107500, 20)
    foundation = comp.Foundation((150, 150, 150, 150), 700, 400, 40)
    return app, comp, b, foundation


@pytest.mark.parametrize("vx,vy", [(30000.,-40000.),(-30000.,40000.),(-30000.,-40000.),(30000.,40000.),(0.,0.)])
def test_force_moment_equilibrium_per_rod(package, vx, vy):
    _, c, b, unused = package
    tensions = [2000., 0., 5000., 800.]
    for pattern in ("equal_four","near_row"):
        rods = c.anchor_forces(b, tensions, vx, vy, pattern)
        assert [r["tension"] for r in rods] == tensions
        assert sum(r["vx"] for r in rods) == vx and sum(r["vy"] for r in rods) == vy
        assert sum(r["x"]*r["vy"] - r["y"]*r["vx"] for r in rods) == pytest.approx(0, abs=1.e-7)
        expected = hypot(vx,vy) / (4 if pattern == "equal_four" else 2)
        assert max(r["shear"] for r in rods) == pytest.approx(expected)
        if pattern == "near_row" and vx:
            corner = max(rods,key=lambda r:r["shear"])
            assert corner["x"] * vx > 0 and corner["y"] * vy > 0


def test_threaded_section_and_combined_steel(package):
    _, c, b, unused = package
    rn, rv = c.rod_material(215.,250.,400.,19.05,60000.)
    assert rn == pytest.approx(.65*215*400)
    assert rv == pytest.approx(.60*.8*.60*215*400)
    assert c.rod_material(215.,250.,400.,19.05,50000.)[0] == 50000.
    r = c.anchor_forces(b,[rn*.8,0,0,0],rv*4*.7,0,"equal_four")
    ratios = c.rod_checks(r,rn,rv)
    assert ratios[0]["ratio"] == pytest.approx(1.5 / 1.2)
    assert ratios[1]["ratio"] == pytest.approx(.7)


def test_isolated_tension_cone_and_pullout_in_large_foundation(package):
    _, c, b, f = package
    f = replace(f, margins=(1200.,)*4, embedment=100.)
    rods = c.anchor_forces(b,[10000.,0,0,0],0,0,"equal_four")
    out = c.anchor_concrete(b,rods,19.05,f,"equal_four",60000.,20000.)
    checks = out["checks"]
    cone = next(x for x in checks if x["label"] == "Cone de tração")
    nb = 24*sqrt(30/(4.4482216152605/25.4**2))*(100/25.4)**1.5*4.4482216152605
    assert cone["resistance"] == pytest.approx(.7*nb)
    pull = next(x for x in checks if "pullout" in x.get("id",""))
    face = (.95*1.212-.04*1.250)*25.4
    area = pi*(face**2-(1.08*19.05)**2)/4
    assert pull["resistance"] == pytest.approx(.7*8*area*30)
    assert pull["demand"] == cone["demand"] == 10000.
    assert not out["pending"]


def test_tension_groups_and_localized_shear(package):
    _, c, b, f = package
    rods = c.anchor_forces(b,[20000.,30000.,40000.,10000.],30000.,-40000.,"near_row")
    out = c.anchor_concrete(b,rods,19.05,f,"near_row",60000.,20000.)
    assert any(q["label"]=="Cone de tração" and q["demand"]==100000 for q in out["checks"])
    assert any("face +x" in q["label"] and "Vx" in q["label"] for q in out["checks"])
    assert any("face −y" in q["label"] and "Vy" in q["label"] for q in out["checks"])
    assert any("pryout" in reason.lower() for reason in out["pending"])
    assert out["envelope"]["passes"] is None


@pytest.mark.parametrize("vx,vy,pattern",[(30000.,0.,"near_row"),(0.,-40000.,"near_row"),(30000.,-40000.,"equal_four")])
def test_regular_pryout_uses_simultaneous_resultant(package,vx,vy,pattern):
    _, c, b, f = package
    rods = c.anchor_forces(b,[0.]*4,vx,vy,pattern)
    out = c.anchor_concrete(b,rods,19.05,f,pattern,60000.,20000.)
    p = next(q for q in out["checks"] if q.get("id","").startswith("pryout_"))
    assert p["demand"] == pytest.approx(hypot(vx,vy))
    assert p["nominal"] == pytest.approx(2*p["ncp"])
    assert not out["pending"]


def test_side_face_blowout_and_actual_edge_signs(package):
    _, c, b, f = package
    f = replace(f,margins=(60.,130.,310.,210.), embedment=500.)
    plus = c.anchor_forces(b,[5000.]*4,30000.,0,"equal_four")
    minus = c.anchor_forces(b,[5000.]*4,-30000.,0,"equal_four")
    def checks(rods):
        return c.anchor_concrete(b,rods,19.05,f,"equal_four",60000.,20000.)["checks"]
    cp, cm = checks(plus), checks(minus)
    assert any("sideface" in q.get("id","") for q in cm)
    left = [q for q in cm if "Vx · face −x" in q["label"]]
    right = [q for q in cp if "Vx · face +x" in q["label"]]
    assert min(q["ca1_physical"] for q in left) == pytest.approx(100)
    assert min(q["ca1_physical"] for q in right) == pytest.approx(350)
    assert max(q["ratio"] for q in left) > max(q["ratio"] for q in right)


def test_invalid_foundation_and_material(package):
    _, c, b, f = package
    for bad in [replace(f, depth=410.), replace(f,margins=(10.,)*4), replace(f,grout=5.)]:
        with pytest.raises(ValueError):
            bad.bounds(b,19.05)
    with pytest.raises(ValueError):
        c.rod_material(400.,250.,400.,19.05,60000.)
    with pytest.raises(ValueError):
        c.rod_material(215.,500.,400.,19.05,60000.)


def test_weld_against_section_properties_and_signed_equilibrium(package):
    _, c, b, unused = package
    p = SimpleNamespace(d=250.,bf=180.,tf=12.,tw=8.,clear=205.)
    n,mx,my,vx,vy = 100e3,32e6,-4e6,13e3,-8e3
    g = c.column_weld(b,p,n,mx,my,vx,vy,6.,5.,10.,5.,50.)
    lf,lw = 160.,195.
    af,aw = 6./sqrt(2),5./sqrt(2)
    a = 2*(af*lf+aw*lw)
    ix = 2*(af*lf*125**2+aw*lw**3/12)
    iy = 2*(af*lf**3/12+aw*lw*(p.tw/2)**2)
    assert g["area_mm2"] == pytest.approx(a)
    for s in g["segments"]:
        assert s["design_MPa"] == pytest.approx(.6*485/1.35)
        for ep in s["endpoint_stresses"]:
            x,y,_ = ep["point_mm"]
            normal = -n/a - mx*y/ix + my*x/iy
            assert ep["resultant_MPa"] == pytest.approx(hypot(normal,hypot(vx,vy)/a))
    assert g["equilibrium"]["integrated_force_N"] == pytest.approx((vx,vy,-n))
    assert g["equilibrium"]["integrated_moment_about_origin_Nmm"] == pytest.approx((-mx,-my,0),abs=1.e-6)
    with pytest.raises(ValueError):
        c.column_weld(b,p,n,mx,my,vx,vy,6.,5.,95.,5.,50.)


def test_actual_form_shear_paths_and_validation(package):
    app, unused, unused_b, unused_f = package
    app.number_input(key="bb_n").set_value(-80.).run()
    app.selectbox(key="bb_path").select("Cortante transmitido pelos chumbadores").run()
    app.number_input(key="bb_vx").set_value(30.).run()
    app.number_input(key="bb_vy").set_value(-40.).run()
    assert not app.error and not app.exception
    assert any("pryout" in w.value.lower() for w in app.warning)
    assert any("Filete crítico" in m.value for m in app.markdown)
    assert not any("Índice parcial · DG1" in m.value for m in app.markdown)
    app.number_input(key="bb_h_bloco").set_value(300.).run()
    assert any("Ancoragem no concreto pendente" in w.value for w in app.warning)
    assert any("Filete crítico" in m.value for m in app.markdown)
    app.number_input(key="bb_h_bloco").set_value(700.).run()
    app.selectbox(key="bb_path").select("Atrito ou chave verificados separadamente").run()
    assert not app.error and not app.exception
    assert not any("pryout" in w.value.lower() for w in app.warning)


def test_checkout_portable_and_integrity(package, tmp_path):
    import runpy
    import shutil
    import subprocess
    import sys
    from hashlib import sha256
    from zipfile import ZipFile

    root = Path(__file__).resolve().parents[1]
    _, _, _, _ = package
    import lro
    runtime = Path(lro.__file__).resolve().parents[1]
    portable = tmp_path / "portable"
    portable.mkdir()
    for name in ("app.py","build_w_gusset_overlay.py","dg39_candidate.zip"):
        shutil.copy(root/name, portable/name)
    # O construtor usa as demais extensões já disponíveis no ZIP.
    shutil.copytree(root/"base_analitica_overlay", portable/"base_analitica_overlay")
    shutil.copytree(root/"double_cover_overlay", portable/"double_cover_overlay")
    subprocess.run([sys.executable,str(portable/"build_w_gusset_overlay.py")],check=True)
    loader = runpy.run_path(str(portable/"app.py"))
    assert sha256((portable/"dg39_candidate.zip").read_bytes()).hexdigest() == loader["ADDON_SHA256"]
    with ZipFile(portable/"dg39_candidate.zip") as z:
        for name in z.namelist():
            assert (runtime/name).read_bytes() == z.read(name), name
    with pytest.raises(ValueError,match="ausente"):
        loader["install_biaxial"](tmp_path, tmp_path, loader["BIAXIAL_FILES"])
    name, fingerprint = next(iter(loader["BIAXIAL_FILES"].items()))
    source = portable/"base_analitica_overlay"/name
    source.write_text("fonte alterado")
    with pytest.raises(ValueError,match="incompatível"):
        loader["install_biaxial"](tmp_path, portable, {name:fingerprint})
