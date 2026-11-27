import io
import json
import sys
import tempfile
import zipfile
from dataclasses import replace
from pathlib import Path
import pytest
from docx import Document

ROOT=Path(__file__).resolve().parents[1]
TEMP=tempfile.TemporaryDirectory(prefix='test_ep_nv_')
for archive in ('codigo_lro.zip','dg39_candidate.zip'):
    with zipfile.ZipFile(ROOT/archive) as z:z.extractall(TEMP.name)
sys.path.insert(0,TEMP.name)
from lro.end_plate import presets,evaluate,verification_snapshot,EndPlate
from lro.end_plate_pinned_nv import section_shares,row_areas
from lro.end_plate_report import create_report


@pytest.mark.parametrize('N',[2000.,0.,-2000.])
def test_example_calculates_in_both_directions_without_invariant_pending(N):
    c=replace(presets()['Rotulada · V e tração'],N=N)
    r=evaluate(c)
    assert r.status=='ATENDE ÀS VERIFICAÇÕES REALIZADAS'
    assert len(r.checks)==18 and len(r.summary_checks)==9
    assert not any(i.origin=='local_scope' for i in r.issues)
    assert all(x.numerically_valid for x in r.checks)
    assert 'momento–rotação' in r.scope_notice
    assert c.hp==c.beam.d+2*c.overhang


@pytest.mark.parametrize('N',[-80000.,0.,80000.])
def test_complete_section_and_bolt_rows_preserve_equilibrium(N):
    c=replace(presets()['Rotulada · V e tração'],N=N,norm_minimum=False)
    s=section_shares(c,N)
    assert s['N_web']+2*s['N_flange']==pytest.approx(N)
    assert s['web_area']+2*s['flange_area']==pytest.approx(c.beam.area)
    areas=row_areas(c)
    assert sum(areas)==pytest.approx(c.beam.area)
    assert areas==pytest.approx(list(reversed(areas)))
    assert areas[0]>areas[1]
    r=evaluate(c);a=r.geometry['actions']
    assert sum(a['normal_rows'])==pytest.approx(max(N,0.))
    assert sum(F*(y-c.beam.d/2) for F,y in zip(a['normal_rows'],c.rows))==pytest.approx(0.,abs=1e-8)


def test_shear_is_not_credited_to_flange_welds():
    c=replace(presets()['Rotulada · V e tração'],norm_minimum=False,N=0.)
    r=evaluate(c)
    weld=next(x for x in r.checks if x.id=='epnv_weld_web')
    flange=next(x for x in r.checks if x.id=='epnv_weld_flanges')
    assert weld.demand==c.V
    assert flange.demand==0 and not flange.applicable


def test_axial_beam_uses_complete_area_and_checks_flange_welds():
    c=replace(presets()['Rotulada · V e tração'],norm_minimum=False,V=0.,N=30000.)
    r=evaluate(c)
    vm=next(x for x in r.checks if x.id=='epnv_beam_nv')
    assert vm.demand==pytest.approx(c.N/c.beam.area)
    assert next(x for x in r.checks if x.id=='epnv_weld_flanges').demand>0


def test_compression_does_not_create_bolt_tension_and_keeps_weld_axial():
    c=replace(presets()['Rotulada · V e tração'],N=-30000.,norm_minimum=False)
    r=evaluate(c)
    assert r.geometry['actions']['bolt_tension']==0
    assert next(x for x in r.checks if x.id=='epnv_contact').demand==30000.
    assert next(x for x in r.checks if x.id=='epnv_weld_flanges').demand>0


def test_real_resistance_failures_are_not_removed():
    c=replace(presets()['Rotulada · V e tração'],V=1e6,N=1e6,norm_minimum=False)
    r=evaluate(c)
    assert r.status=='NÃO ATENDE'
    assert next(x for x in r.checks if x.id=='epnv_bolts').ratio>1
    for x in r.checks:
        assert x.numerically_valid
        if x.id.startswith('epnv_prying'):assert not x.passed


def test_width_equal_to_beam_flange_is_physically_allowed():
    c=presets()['Rotulada · V e tração'];c=replace(c,bp=c.beam.bf)
    r=evaluate(c)
    assert not any(i.severity=='error' for i in r.issues)
    assert len(r.checks)==18


def test_incorrect_geometry_still_stops_and_zero_force_is_not_geometry():
    c=presets()['Rotulada · V e tração']
    assert not evaluate(replace(c,gauge=c.db)).checks
    r=evaluate(replace(c,N=0.,V=0.))
    assert r.status=='DADOS NECESSÁRIOS AUSENTES'


def test_native_roundtrip_and_report_have_the_declared_scope():
    c=presets()['Rotulada · V e tração']
    native=json.loads(json.dumps(c.to_dict(),allow_nan=False))
    restored=EndPlate.from_dict(native)
    assert restored==c
    snap=verification_snapshot(c)
    assert snap['scope_type']=='nominal_NV_user_criterion'
    assert 'rotação' in snap['model_scope']
    d=Document(io.BytesIO(create_report(c,evaluate(c),False)))
    assert len(d.tables)==2
    text=' '.join(p.text for p in d.paragraphs)
    assert 'N na seção completa' in text
    assert 'ESCOPO INCOMPLETO' not in text
    assert len(d.tables[1].rows)==10


def test_w200_remains_calculable_and_not_frozen_by_rotation_limits():
    from lro.models import profiles
    c=replace(presets()['Rotulada · V e tração'],beam=profiles()['W 200 x 15,0'],
              n=2,pitch=70.,bp=140.,gauge=90.,weld=4.,overhang=5.)
    r=evaluate(c)
    assert len(r.checks)==18
    assert not any(i.origin=='local_scope' for i in r.issues)
    assert all(x.numerically_valid for x in r.checks)
