"""Signed local loads, oblique geometry, weld qualification and two-table Word."""
from dataclasses import replace
from io import BytesIO
from pathlib import Path
import json, math, sys, tempfile, zipfile
import pytest
from docx import Document

ROOT=Path(__file__).resolve().parents[1]
TEMP=tempfile.TemporaryDirectory(prefix='ep_inclined_')
for archive in ('codigo_lro.zip','dg39_candidate.zip'):
    with zipfile.ZipFile(ROOT/archive) as z:z.extractall(TEMP.name)
sys.path.insert(0,TEMP.name)
from lro.end_plate import EndPlate,evaluate,presets,verification_snapshot
from lro.end_plate_inclined import plate_actions,row_components,weld_geometry,z_loss
from lro.end_plate_report import create_report
from lro.models import profiles


def case(angle=45., **kw):
    p=profiles()
    data=dict(bp=140.,gauge=80.,n=2,pitch=160.,overhang=10.,weld=4.,flange_weld=6.,
              N=20000.,V=10000.,norm_minimum=False,inclination=angle,
              weld_process='SMAW',weld_position='F/H')
    data.update(kw)
    return EndPlate(p['VS 200 x 26'],p['HP 310 x 79,0 (H)'],**data)


@pytest.mark.parametrize('angle',[0.,30.,-30.,45.,-45.,60.,-60.])
@pytest.mark.parametrize('N,V',[(20000.,10000.),(-20000.,10000.),(20000.,-10000.),(-20000.,-10000.),(0.,10000.)])
def test_signed_rotation_equilibrium_and_true_section(angle,N,V):
    c=case(angle,N=N,V=V,pitch=120./math.cos(math.radians(angle)))
    r=evaluate(c);assert len(r.checks)==18
    a=r.geometry['actions'];co=math.cos(math.radians(angle));si=math.sin(math.radians(angle))
    assert a['N_plate']==pytest.approx(N*co+V*si)
    assert a['V_plate']==pytest.approx(V*co-N*si)
    assert math.hypot(a['N_plate'],a['V_plate'])==pytest.approx(math.hypot(N,V))
    assert a['N_plate']*co-a['V_plate']*si==pytest.approx(N,abs=1e-8)
    assert a['N_plate']*si+a['V_plate']*co==pytest.approx(V,abs=1e-8)
    assert c.hp==pytest.approx(c.beam.d/co+2*c.overhang)
    assert c.plate_tf==pytest.approx(c.beam.tf/co)
    aw,af=row_components(c)
    assert sum(aw)+sum(af)==pytest.approx(c.beam.area)
    assert sum(a['signed_normal_rows'])==pytest.approx(a['N_plate'])
    assert a['T']-a['C']==pytest.approx(a['N_plate'])
    assert sum(F*(y-c.plate_depth/2) for F,y in zip(a['signed_normal_rows'],c.rows))==pytest.approx(0.,abs=1e-8)
    checks={x.id:x for x in r.checks}
    assert checks['epnv_beam_axial'].demand==abs(N)
    assert checks['epnv_beam_shear'].demand==abs(V)
    assert checks['epnv_weld_web'].demand==pytest.approx(math.hypot(V,a['section_shares']['N_web']))
    assert a['bolt_shear']==pytest.approx(abs(a['V_plate'])/c.count)


def test_shear_cancellation_does_not_erase_internal_plate_flow():
    c=case(45.,N=20000.,V=20000.)
    r=evaluate(c);a=r.geometry['actions']
    assert a['V_plate']==pytest.approx(0.,abs=1e-8)
    assert a['plate_shear_path']>10000
    assert next(x for x in r.checks if x.id=='epnv_plate_shear').demand==a['plate_shear_path']


def test_normal_cancellation_keeps_tensile_and_compressive_bands():
    c=case(45.,N=20000.,V=-20000.,n=4,pitch=55.)
    a=evaluate(c).geometry['actions']
    assert a['N_plate']==pytest.approx(0.,abs=1e-8)
    assert a['T']>0 and a['C']>0
    assert a['normal_rows'][0]>0 and a['compressive_rows'][1]>0
    assert a['bolt_tension']>0


def test_opposing_web_and_flange_forces_inside_same_band_are_preserved():
    c=case(-45.,N=20000.,V=10000.,n=2)
    r=evaluate(c);a=r.geometry['actions']
    assert all(x>0 for x in a['signed_normal_rows'])
    assert a['web_plate_normal']<0<a['flange_plate_normal']
    assert a['C']==pytest.approx(-a['web_plate_normal'])
    assert a['T']==pytest.approx(2*a['flange_plate_normal'])
    assert a['T']-a['C']==pytest.approx(a['N_plate'])
    contact=next(x for x in r.checks if x.id=='epnv_contact')
    expected_pressure=-a['web_plate_normal']/(a['section_shares']['web_area']/c.angle_cos)
    assert contact.demand/a['contact_area']==pytest.approx(expected_pressure)


def test_skewed_weld_throats_and_loss_table():
    pos=weld_geometry(case(45.));neg=weld_geometry(case(-45.))
    assert pos['top']==neg['bottom'] and pos['bottom']==neg['top']
    outer=pos['top'][0]
    assert outer['throat']==pytest.approx(6*math.cos(math.pi/8)-3)
    assert z_loss(60.,'','')==0
    assert z_loss(45.,'SMAW','F/H')==3
    assert z_loss(40.,'SMAW','F/H')==6
    assert z_loss(45.,'FCAW-S','F/H')==0
    assert z_loss(40.,'FCAW-S','F/H')==3
    assert z_loss(40.,'FCAW-G','V/OH')==10
    assert z_loss(45.,'GMAW','V/OH') is None
    assert z_loss(29.,'SMAW','F/H') is None


def test_missing_execution_data_is_partial_not_resistance_failure():
    c=case(45.,weld_process='',weld_position='')
    r=evaluate(c)
    assert len(r.checks)==18
    assert any(i.severity=='pending' for i in r.issues)
    row=next(x for x in r.checks if x.id=='epnv_weld_flanges')
    assert row.category=='Verificação parcial' and not row.passed
    assert row not in r.resistance_failures
    assert 'Pendente' in row.outcome
    assert any('Pendente' in x.outcome for x in r.summary_checks)
    snap=verification_snapshot(c)
    assert not snap['approved'] and not snap['complete_within_declared_scope']
    assert not any(x['id']=='epnv_weld_flanges' for x in snap['result_indices']['invalid_checks'])
    invalid=evaluate(replace(c,gauge=c.db))
    assert not invalid.checks
    assert any(i.severity=='error' for i in invalid.issues)


@pytest.mark.parametrize('angle',[90.,-90.,float('nan'),float('inf'),True,'45'])
def test_invalid_angles_are_rejected(angle):
    r=evaluate(case(angle));assert not r.checks
    assert any(i.severity=='error' and i.origin=='data' for i in r.issues)


def test_angle_native_roundtrip_and_moment_routes():
    c=case(-45.)
    assert EndPlate.from_dict(json.loads(json.dumps(c.to_dict())))==c
    for c in presets().values():
        assert 'inclination' not in c.to_dict()['connection']
        assert 'weld_process' not in c.to_dict()['connection']
        if c.kind=='moment':
            r=evaluate(replace(c,inclination=30.))
            assert not r.checks
            assert any('rota de momento' in i.text for i in r.issues)


@pytest.mark.parametrize('detailed',[False,True])
def test_word_keeps_two_tables_and_explains_local_inputs(detailed):
    c=case(-45.)
    d=Document(BytesIO(create_report(c,evaluate(c),detailed)))
    assert len(d.tables)==2
    body=' '.join(p.text for p in d.paragraphs)
    cells=' '.join(cell.text for t in d.tables for row in t.rows for cell in row.cells)
    assert 'V perpendicular à barra' in body and 'o app faz a decomposição' in body
    assert 'α=−45' in cells or 'α=-45' in cells
    assert 'Nch=' in cells and 'Vch=' in cells and 'dc=d/cosα=' in cells
    assert 'Gargantas efetivas' in cells
