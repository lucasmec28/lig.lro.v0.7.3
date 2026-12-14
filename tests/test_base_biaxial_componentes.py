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


@pytest.mark.parametrize("vx,vy,face", [(1.,0.,"−x"),(-1.,0.,"+x"),(0.,1.,"−y"),(0.,-1.,"+y")])
def test_plate_pressure_uses_reaction_and_actual_hole(package, vx, vy, face):
    _, c, b, unused = package
    # Wall of Ø33, nominal rod 19.05, 25-mm plate, fu=400 MPa.
    # 23.5-mm edge ligament controls the two rods opposite the applied load.
    rd = 1.2 * 23.5 * 25 * 400 / 1.35
    for factor in (.99, 1.01):
        v = 4 * factor * rd
        rods = c.anchor_forces(b,[0.]*4,v * vx,v * vy,"equal_four")
        out = c.plate_bearing(b,rods,19.05,33.,400.,50.)
        assert out["status"] == "partial" and out["pending"]
        edge = [r for r in out["checks"] if r["limit"] == "borda " + face]
        assert len(edge) == 2
        assert all(r["governing"] == "Rasgamento" and r["lf"] == 23.5 for r in edge)
        assert max(q["ratio"] for q in out["checks"]) == pytest.approx(factor)
        near = c.anchor_forces(b,[0.]*4,v * vx,v * vy,"near_row")
        loaded = c.plate_bearing(b,near,19.05,33.,400.,50.)["checks"]
        assert len(loaded) == 2
        for q in loaded:
            assert q["lf"] == pytest.approx((240 if vx else 370) - 33)
            assert q["limit"].startswith("furo ") and q["governing"] == "Esmagamento"
            assert q["resistance"] == pytest.approx(2.4 * 19.05 * 25 * 400 / 1.35)


def test_plate_contact_oblique_with_inactive_hole_and_washer(package):
    _, c, b, unused = package
    rods = c.anchor_forces(b,[0.]*4,30000.,-40000.,"near_row")
    out = c.plate_bearing(b,rods,19.05,33.,400.,50.)
    assert [q["demand"] for q in out["checks"]] == [25000.,20000.,15000.]
    corner = out["checks"][0]
    # Project H1 -> H4 on (-3,4)/5. Along 440 mm, transverse 30 mm.
    assert corner["limit"] == "furo H4"
    assert corner["lf"] == pytest.approx(440 - sqrt(33**2 - 30**2))
    assert corner["ratio"] == pytest.approx(25000 / (2.4 * 19.05 * 25 * 400 / 1.35))
    assert corner["washer_cover"] == pytest.approx(1.525)
    assert corner["washer_edge"] == pytest.approx(8.025)
    equal = c.anchor_forces(b,[0.]*4,30000.,-40000.,"equal_four")
    last = c.plate_bearing(b,equal,19.05,33.,400.,50.)["checks"][-1]
    assert last["limit"] == "borda +y"
    assert last["lf"] == pytest.approx((40 - 16.5) / .8)
    assert last["ratio"] == pytest.approx(12500 / (1.2 * 29.375 * 25 * 400 / 1.35))
    # No credit for a larger washer, no missing check if it is too small.
    for side, reason in [(45., "descoberta"), (75., "ultrapassar")]:
        other = c.plate_bearing(b,rods,19.05,33.,400.,side)
        assert any(reason in t for t in other["pending"])
        assert other["checks"][0]["resistance"] == corner["resistance"]


def test_plate_contact_domain_and_no_shear(package):
    _, c, b, unused = package
    rods = c.anchor_forces(b,[1000.]*4,0.,0.,"equal_four")
    assert c.plate_bearing(b,rods,19.05,33.,400.,50.)["checks"] == []
    for hole in (19., 80., float("nan")):
        with pytest.raises(ValueError):
            c.plate_bearing(b,rods,19.05,hole,400.,50.)
    rods[0]["shear"] = 1.
    with pytest.raises(ValueError, match="resultante"):
        c.plate_bearing(b,rods,19.05,33.,400.,50.)
    close = replace(b,edge_x=145.)
    with pytest.raises(ValueError, match="ligamento"):
        c.plate_bearing(close,c.anchor_forces(close,[0.]*4,1.,0.,"near_row"),19.05,33.,400.,50.)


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
    assert not out["pending"]
    assert out["pryout"]["oblique"]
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


@pytest.mark.parametrize("vx,vy,corner,inactive", [
    (30000., -40000., "H1", "H4"), (-30000., -40000., "H2", "H3"),
    (30000., 40000., "H3", "H2"), (-30000., 40000., "H4", "H1"),
])
def test_oblique_pryout_closed_form_narrow_block(package, vx, vy, corner, inactive):
    _, c, b, f = package
    rods = c.anchor_forces(b, [0.]*4, vx, vy, "near_row")
    out = c.anchor_concrete(b,rods,19.05,f,"near_row",60000.,20000.)
    assert out["pryout"]["status"] == "calculated"
    checks = out["pryout"]["checks"]
    assert len(checks) == len({r["id"] for r in checks}) == 6
    g = next(r for r in checks if r["basis"]=="group")
    assert set(g["ids"]) == {"H1","H2","H3","H4"} - {inactive}
    assert g["vx"] == vx and g["vy"] == vy
    assert g["demand"] == 50000. < sum(r["shear"] for r in rods)
    # 3 overlapping squares, clipped at 4 edges. The missing quadrant
    # is exactly one bay, because all edge distances equal the reach.
    h = 190/1.5
    area = 620*750 - 240*370
    e1, e2 = 120/3, 185/3
    psi = 190/(190+e1) * 190/(190+e2)
    nb = 24*sqrt(30*25.4**2/4.4482216152605)*(h/25.4)**1.5*4.4482216152605
    expected = .70 * 2 * area/(9*h*h) * psi * nb
    assert g["hcalc"] == pytest.approx(h)
    assert g["cone_geometry"]["resultant"] == pytest.approx((0,0))
    assert (g["ex"],g["ey"]) == pytest.approx((e1,e2))
    assert g["area"] == pytest.approx(area)
    assert g["psi_ec"] == pytest.approx(psi)
    assert g["psi_ed"] == pytest.approx(1.)
    assert g["resistance"] == pytest.approx(expected)
    assert g["ratio"] == pytest.approx(50000/expected)
    assert next(q for q in checks if q["ids"]==[corner])["demand"] == 25000.
    for axis,action in [("x",vx),("y",vy)]:
        row = next(q for q in checks if q["basis"]=="row_"+axis)
        assert row["demand"] == abs(action)
        assert corner in row["ids"]
    # An axial redistribution cannot alter the pryout areas or ratios.
    others = c.anchor_forces(b, [5000.,800.,0.,10000.], vx, vy, "near_row")
    assert c.anchor_concrete(b,others,19.05,f,"near_row",60000.,20000.)["pryout"] == out["pryout"]


def test_oblique_pryout_edge_orientation_and_component_limit(package):
    _, c, b, f = package
    f = replace(f, embedment=150., margins=(80.,100.,290.,310.))
    def pry(vx,vy):
        rods = c.anchor_forces(b,[0.]*4,vx,vy,"near_row")
        return c.anchor_concrete(b,rods,19.05,f,"near_row",60000.,20000.)["pryout"]["checks"]
    plus = pry(30000.,40000.)[0]
    minus = pry(-30000.,-40000.)[0]
    # Reversing the resultant swaps the missing corner. Area = rectangle
    # minus only the projected part belonging exclusively to the idle rod.
    assert plus["area"] == pytest.approx((120+240+225)*(140+370+225) - (120+240-225)*(140+370-225))
    assert minus["area"] == pytest.approx((120+240+225)*(140+370+225) - 240*370)
    assert minus["resistance"] < plus["resistance"]
    uniaxial = pry(30000.,0.)[0]
    xrow = next(r for r in pry(30000.,.001) if r["basis"]=="row_x")
    assert xrow["ratio"] == pytest.approx(uniaxial["ratio"])


@pytest.mark.parametrize("h,sizes,kcp", [
    (125.,[3],2.), (110.,[1,2],2.), (80.,[1,1,1],2.),
    (63.5,[1,1,1],2.), (63.49,[1,1,1],1.),
])
def test_oblique_pryout_disconnected_groups_and_physical_embedment(package,h,sizes,kcp):
    _, c, b, f = package
    f = replace(f,embedment=h,margins=(1200.,)*4)
    rods = c.anchor_forces(b,[0.]*4,30000.,-40000.,"near_row")
    out = c.anchor_concrete(b,rods,19.05,f,"near_row",1e6,1e6)
    groups = [q for q in out["pryout"]["checks"] if q["basis"]=="group"]
    assert sorted(len(q["ids"]) for q in groups) == sizes
    assert all(q["kcp"]==kcp for q in groups)
    assert sum(q["vx"] for q in groups)==30000.
    assert sum(q["vy"] for q in groups)==-40000.
    if sizes==[1,2]:
        assert {tuple(q["ids"]): q["demand"] for q in groups} == pytest.approx({
            ("H1","H2"): hypot(15000.,40000.), ("H3",):15000.,
        })
    if sizes==[1,1,1]:
        assert sorted(r["demand"] for r in groups) == [15000.,20000.,25000.]
    if h==63.49:
        assert out["envelope"]["beta_V"] == pytest.approx(max(r["ratio"] for r in groups))
        assert out["envelope"]["beta_V"]>1
    assert out["envelope"]["passes"] is None


@pytest.mark.parametrize("pattern,count", [("near_row",3), ("equal_four",4)])
def test_physical_group_at_reduced_depth_roundoff(package,pattern,count):
    _, c, b, f = package
    b = replace(b, length=464.3)
    rods = c.anchor_forces(b,[1000.]*4,30000.,-40000.,pattern)
    result = c.anchor_concrete(b,rods,19.05,f,pattern,60000.,20000.)
    # The 384.3 mm bay defines h' = 128.1 mm. 3 * 128.1 evaluates to
    # 384.29999999999995 in binary, not a physical gap between the cones.
    assert any(len(q["ids"])==4 and q["label"]=="Cone de tração" for q in result["checks"])
    p = result["pryout"]["checks"][0]
    assert len(p["ids"]) == count
    assert p["hcalc"] == pytest.approx(128.1)
    assert p["demand"] == pytest.approx(50000.)


def test_inconsistent_shear_distribution_is_rejected(package):
    _, c, b, f = package
    rods = c.anchor_forces(b,[0.]*4,30000.,-40000.,"near_row")
    with pytest.raises(ValueError,match="hipótese"):
        c.anchor_concrete(b,rods,19.05,f,"equal_four",60000.,20000.)
    rods[0]["shear"] += 1.
    with pytest.raises(ValueError,match="hipótese"):
        c.anchor_concrete(b,rods,19.05,f,"near_row",60000.,20000.)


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

    def bearing_tables():
        return [df.value for df in app.dataframe if "Esmagamento (kN)" in df.value.columns]

    # A segunda distribuição (fileira dianteira) pertence à R03.
    app.radio(key="bb_model").set_value("legacy").run()
    app.number_input(key="bb_n").set_value(-80.).run()
    app.selectbox(key="bb_path").select("Cortante transmitido pelos chumbadores").run()
    app.number_input(key="bb_vx").set_value(30.).run()
    app.number_input(key="bb_vy").set_value(-40.).run()
    assert not app.error and not app.exception
    assert not any("pryout" in w.value.lower() for w in app.warning)
    assert any("pryout" in w.value.lower() for w in app.caption)
    equal, front = bearing_tables()
    assert list(equal["V (kN)"]) == [12.5]*4
    assert sorted(front["V (kN)"]) == [15.,20.,25.]
    assert sum("6.7.2.5" in w.value for w in app.warning) == 1
    assert any("cobertura mínima" in w.value for w in app.caption)
    assert any("Filete crítico" in m.value for m in app.markdown)
    assert not any("Índice parcial · DG1" in m.value for m in app.markdown)
    app.number_input(key="bb_h_bloco").set_value(300.).run()
    assert any("Ancoragem no concreto pendente" in w.value for w in app.warning)
    assert len(bearing_tables()) == 2
    assert any("Filete crítico" in m.value for m in app.markdown)
    app.number_input(key="bb_h_bloco").set_value(700.).run()
    app.selectbox(key="bb_path").select("Atrito ou chave verificados separadamente").run()
    assert not app.error and not app.exception
    assert not any("pryout" in w.value.lower() for w in app.warning)
    assert not bearing_tables() and not any("6.7.2.5" in w.value for w in app.warning)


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
    shutil.copytree(root/"w_gusset_overlay", portable/"w_gusset_overlay")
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


def _hardware(package, *, tensions=(0., 0., 0., 0.), vx=0., vy=0.,
              mode="equal_four", base=None, values=None, detail=None, weld=None):
    from lro.base_biaxial_hastes import hardware_checks
    from lro.base_biaxial_mc import DATA, DETAIL, ANCHORS
    _, c, b, _ = package
    b = base or b
    p = SimpleNamespace(d=250., bf=180., tf=12., tw=8., clear=205.)
    d = DATA | {"db": '3/4"', "steel": "ASTM A36", "at": 215., "h_grout": 40.,
                "fy_rod": 250., "fu_rod": 400., "weld": True, "leg_f": 6.} | (values or {})
    group = c.anchor_forces(b, tensions, vx, vy, mode)
    args = (b, p, d, DETAIL[d["db"]] | (detail or {}), ANCHORS[d["db"]], group)
    result = hardware_checks(*args, weld=weld)
    checks = {q["id"]: q for q in result["checks"]}
    assert len(checks) == len(result["checks"])
    for q in result["checks"]:
        assert q["equation"] and q["substitution"] and q["reference"]
        assert q["ratio"] == pytest.approx(q["sd"]/q["rd"])
    return result, checks


@pytest.mark.parametrize("vx,vy", [(30000.,-40000.), (-40000.,30000.), (0.,50000.), (-50000.,0.)])
def test_hardware_rod_bending_uses_each_resultant_once(package, vx, vy):
    t = 12000.
    area = pi*19.05**2/4
    z = 19.05**3/6
    for mode, count, v in (("equal_four",4,12500.), ("near_row",3 if vx and vy else 2,25000.)):
        result, checks = _hardware(package,tensions=(t,)*4,vx=vx,vy=vy,mode=mode)
        bending = [q for key,q in checks.items() if key.startswith("rod_bending_")]
        assert len(bending) == count
        a = (t/area + v*25/z)/225.
        b = (v/area)/135.
        assert max(q["ratio"] for q in bending) == pytest.approx(max(hypot(a,b), (a+b)/1.3))
        assert any("graute" in w for w in result["warnings"])
        # A larger washer does not reduce the shear or the bending arm.
        _, changed = _hardware(package,tensions=(t,)*4,vx=vx,vy=vy,mode=mode,
                               detail={"washer_t": 12.5, "washer_side": 60.})
        assert all(changed[q["id"]] == q for q in bending)


def test_loose_washer_carries_only_tension_and_needs_support(package):
    _, unloaded = _hardware(package, vx=30000.,vy=-40000.)
    assert not {"washer_bending","washer_punch","washer_contact","nut_contact"} & unloaded.keys()
    t = 14000.
    result, checks = _hardware(package, tensions=(t,1300.,0.,0.))
    assert not any(key.startswith("rod_bending_") for key in checks)
    assert not result["issues"]
    # Radius around the rod, with 6.975 mm play in the plate and 0.75 in the washer.
    assert checks["washer_fit"]["sd"] == pytest.approx(48.45)
    assert checks["washer_contact"]["sd"] == pytest.approx(t/(pi*(24.25**2-23.475**2)))
    d0 = 19.05 + 3.
    m0 = 345.*6.3**2/(4*1.10)
    cap = 2*pi*m0/sqrt(1+.75*(6.3/d0)**2)
    assert checks["washer_bending"]["ratio"] == pytest.approx(t/cap)
    assert checks["washer_punch"]["rd"] == pytest.approx(pi*d0*6.3*.6*345/1.10/1000.)
    for factor in (.999,1.001):
        _, repeat = _hardware(package,tensions=(0.,cap*factor,0.,0.))
        assert repeat["washer_bending"]["ratio"] == pytest.approx(factor)
    partial, limited = _hardware(package,tensions=(t,)*4,detail={"washer_side": 48.})
    assert partial["issues"] and limited["washer_fit"]["ratio"] > 1
    assert "washer_bending" not in limited and "washer_contact" not in limited


def test_hardware_mounting_clearances_and_untorqued_rods(package):
    _, _, b, _ = package
    result, checks = _hardware(package,base=replace(b,length=400.,width=290.),
                               values={"h_grout": 22., "h_bloco": 460., "hef": 400.,
                                       "fu_rod": 600., "at": 250.})
    for key in ("washer_column","level_nut","nut_proof","rod_cover"):
        assert checks[key]["ratio"] > 1
    assert result["issues"] and any("UNC" in text for text in result["warnings"])
    assert checks["rod_spacing"]["sd"] == pytest.approx(4*19.05)
    assert checks["rod_spacing"]["rd"] == 210.


def test_metal_base_web_shares_one_thickness(package):
    _, c, b, _ = package
    p = SimpleNamespace(d=250.,bf=180.,tf=12.,tw=8.,clear=205.)
    weld = c.column_weld(b,p,100e3,32e6,-4e6,13e3,-8e3,6.,5.,10.,5.,50.)
    _, checks = _hardware(package,weld=weld)
    demands = [q["max_stress_MPa"] * q["throat_mm"] for q in weld["segments"]]
    for key, demand, t in (("mesa",max(demands[::2]),12.), ("alma",sum(demands[1::2]),8.)):
        assert checks["metal_perfil_"+key]["sd"] == pytest.approx(demand)
        assert checks["metal_perfil_"+key]["rd"] == pytest.approx(.6*345*t/1.1)
        assert checks["metal_placa_"+key]["rd"] == pytest.approx(.6*250*25/1.1)
    _, no_weld = _hardware(package,values={"weld":False})
    assert not any(key.startswith("metal_") for key in no_weld)


@pytest.mark.parametrize("label,area", [('3/4"',.334), ('7/8"',.462), ('1"',.606),
                                        ('1 1/4"',.969), ('1 1/2"',1.41), ('1 3/4"',1.90), ('2"',2.50)])
def test_seven_unc_areas_and_positive_contact_annuli(package, label, area):
    from lro.base_biaxial_hastes import unc_area
    _, _, b, _ = package
    assert unc_area(label) == pytest.approx(area*25.4**2,rel=.004)
    result, checks = _hardware(package,tensions=(16000.,)*4,
                               base=replace(b,width=700.,length=1000.,edge_x=125.,edge_y=125.),
                               values={"db":label,"at":unc_area(label),"h_grout":90.})
    assert not result["issues"]
    assert checks["washer_contact"]["ratio"] > 0
    assert checks["washer_fit"]["ratio"] < 1
