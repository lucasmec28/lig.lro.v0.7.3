"""Physical rows, equilibrium and downstream consumers of 4/6/8 anchors.

The working overlay is deliberately loaded here before packaging/deployment.
These tests do not qualify internal anchors or stiffener resistance.
"""
from dataclasses import replace
from io import BytesIO
from pathlib import Path
import shutil
import sys
import tempfile
import zipfile
import pytest
from docx import Document

ROOT=Path(__file__).resolve().parents[1]
TEMP=tempfile.TemporaryDirectory(prefix='test_base_rows_')
for archive in ('codigo_lro.zip','dg39_candidate.zip'):
    with zipfile.ZipFile(ROOT/archive) as z:z.extractall(TEMP.name)
shutil.copytree(ROOT/'base_plate_overlay',TEMP.name,dirs_exist_ok=True,
                ignore=shutil.ignore_patterns('__pycache__'))
sys.path.insert(0,TEMP.name)
from lro.base_plate import BasePlate,presets,evaluate,reactions,anchor_shear_actions
from lro.base_plate_details import validate_rib_geometry
from lro.concrete_anchorage import anchor_tensions
from lro.base_plate_drawing import image_bytes
from lro.base_plate_detail_drawing import detail_image_bytes
from lro.base_plate_report import create_report

CASES=list(presets().values())

@pytest.mark.parametrize('count',[4,6,8])
@pytest.mark.parametrize('c',CASES,ids=lambda c:c.project)
def test_full_force_vector_equilibrates_real_rows(c,count):
    c=replace(c,external_anchor_count=count)
    r=evaluate(c);a=r.geometry
    assert a and not any(i.severity=='error' for i in r.issues)
    rods=anchor_tensions(c,a)
    assert len(rods)==count and len({(q['x'],q['y']) for q in rods})==count
    assert c.B==pytest.approx((count/2-1)*c.a2+2*c.a1)
    assert sum(q['y'] for q in rods)==pytest.approx(0,abs=1e-9)
    assert a['C']-sum(q['tension'] for q in rods)==pytest.approx(c.N,abs=1e-6)
    assert a['C']*a['C_x']-sum(q['tension']*q['x'] for q in rods)==pytest.approx(c.effective_moment,abs=1e-4)
    assert sum(q['tension']*q['y'] for q in rods)==pytest.approx(0,abs=1e-6)
    assert a['T_total']==pytest.approx(sum(q['tension'] for q in rods))
    assert BasePlate.from_dict(c.to_dict()).count==count

@pytest.mark.parametrize('count',[4,6,8])
def test_tension_analytic_and_moment_reversal(count):
    c=replace(CASES[0],external_anchor_count=count,N=-120000.,M=0.)
    assert reactions(c)['Ft_max']==pytest.approx(120000/count)
    c=replace(c,M=120000*c.a/2)
    a=reactions(c);b=reactions(replace(c,M=-c.M))
    assert a['Ft_max']==pytest.approx(180000/count)
    assert a['Ft_min']==pytest.approx(60000/count)
    assert b['Ft_max']==a['Ft_max'] and b['Ft_min']==a['Ft_min']
    assert b['T_max_x']==-a['T_max_x']

@pytest.mark.parametrize('count',[6,8])
def test_shear_and_cone_receive_all_rods(count):
    c=replace(CASES[0],external_anchor_count=count,N=-50000.,M=0.,V=1000.,
        anchor_type='headed',cone_model='aci318_19',hef=250.,
        anchor_detail_confirmed=True,anchor_detail_ref='Synthetic test geometry',
        block_xmin=-1200.,block_xmax=1200.,block_ymin=-1200.,block_ymax=1200.)
    r=evaluate(c);shear=r.geometry['anchor_shear'];cone=r.geometry['concrete_cone']
    assert len(shear['rods'])==count
    assert shear['group_rd']==pytest.approx(count*shear['rods'][0]['rd'])
    assert cone['status']=='calculated'
    assert set().union(*(set(g['ids']) for g in cone['groups']))=={f'A{i}' for i in range(1,count+1)}
    assert sum(q['tension'] for q in anchor_tensions(c,r.geometry))==pytest.approx(50000.)

def test_middle_rod_is_not_missed_by_legacy_rib_clearance():
    c=replace(CASES[0],stiffener_detail='web_pair_visual',stiffener_length=60.)
    assert not validate_rib_geometry(c)
    assert any('chumbador' in i.text for i in validate_rib_geometry(replace(c,external_anchor_count=6)))

def test_change_count_invalidates_documented_group_capacity():
    c=replace(CASES[1],anchor_shear_rd=10000.,anchor_shear_ref='Synthetic external group capacity')
    c=replace(c,anchor_shear_confirmation=c.anchor_shear_signature)
    assert c.anchor_capacity_confirmed
    assert not replace(c,external_anchor_count=6).anchor_capacity_confirmed

@pytest.mark.parametrize('value',[3,5,7,10,6.,True,'6'])
def test_malformed_counts_are_rejected_without_partial_arithmetic(value):
    r=evaluate(replace(CASES[0],external_anchor_count=value))
    assert not r.geometry and any(i.severity=='error' for i in r.issues)

@pytest.mark.parametrize('count',[6,8])
def test_drawing_and_word_use_actual_group(count):
    c=replace(CASES[0],external_anchor_count=count);r=evaluate(c)
    svg=image_bytes(c,r,'svg').decode()
    detail=detail_image_bytes(c,r,'svg').decode()
    for i in range(1,count+1):
        assert f'id="anchor_A{i}"' in svg
        assert f'id="detail_rod_A{i}"' in detail
    doc=Document(BytesIO(create_report(c,r,False)))
    text=' '.join(p.text for p in doc.paragraphs)+' '.join(cell.text for t in doc.tables for row in t.rows for cell in row.cells)
    assert f'{count} barras' in text and '4 barras' not in text

@pytest.mark.parametrize('count',[6,8])
def test_unsupported_direct_route_keeps_nbr_results_without_false_completion(count):
    c=replace(CASES[0],external_anchor_count=count,anchor_shear_model='direct_plate_bearing')
    r=evaluate(c)
    assert r.geometry and any(q.id=='bp_contact' for q in r.checks)
    assert not r.geometry['direct_anchor_shear'].get('calculation_coverage_complete',False)


def rib_case(**kw):
    return replace(CASES[0],external_anchor_count=8,stiffener_detail='both',
        flange_stiffener_t=12.5,flange_stiffener_height=100.,**kw)


@pytest.mark.parametrize('layout,n,web,flange',[
    ('none',0,0,0),('web',2,2,0),('flange',4,0,4),('both',6,2,4)])
def test_user_defined_rib_positions_and_edges(layout,n,web,flange):
    from lro.base_stiffeners import ribs
    c=replace(rib_case(),stiffener_detail=layout);rr=ribs(c)
    assert len(rr)==n and len({q.id for q in rr})==n
    assert sum(q.family=='web' for q in rr)==web
    assert sum(q.family=='flange' for q in rr)==flange
    for q in rr:
        if q.family=='web':
            assert abs(q.x)==c.column.d/2 and q.y==0
            assert abs(q.tip[0])==c.L/2 and q.tip[1]==0
        else:
            assert abs(q.x)==(c.column.d-c.column.tf)/2
            assert abs(q.y)==c.column.bf/2
            assert q.tip[0]==q.x and abs(q.tip[1])==c.B/2
        assert q.profile==((0.,0.),(q.length,0.),(q.length,q.flat),(q.flat,q.height),(0.,q.height))


def test_real_rib_clashes_warn_without_erasing_calculation_or_export():
    from lro.base_stiffeners import geometry_issues
    c=rib_case();assert not geometry_issues(c)
    c=replace(c,external_anchor_count=6);issues=geometry_issues(c)
    assert {i.text.split(' toca')[0] for i in issues}=={'Nervura NA1','Nervura NA2'}
    assert all(i.severity=='interference' for i in issues)
    r=evaluate(c)
    assert r.geometry and any(q.id=='bp_contact' for q in r.checks)
    assert len(Document(BytesIO(create_report(c,r,False))).tables)==2
    assert any(i.origin=='stiffener_model' for i in r.issues)
    assert r.component_outcome!='pass'


def test_rib_dimensions_and_quantity_are_current_in_both_word_versions():
    from lro.base_stiffeners_drawing import image_bytes as rib_image
    c=rib_case();r=evaluate(c);svg=rib_image(c,'svg').decode()
    for name in ('NA1','NA2','NM1','NM2','NM3','NM4'):
        assert f'id="rib_plan_{name}"' in svg
    for detailed in (False,True):
        doc=Document(BytesIO(create_report(c,r,detailed)))
        text=' '.join(p.text for p in doc.paragraphs)+' '.join(cell.text for t in doc.tables for row in t.rows for cell in row.cells)
        assert '2 peças' in text and '4 peças' in text
        assert '8 barras' in text and '4 barras' not in text
        assert 'p=20' in text
        if not detailed:assert len(doc.tables)==2


def test_active_rib_fields_invalidate_all_affected_engineering_records():
    from lro.base_weld_qualified import qualification_signature as column_signature
    from lro.single_key_weld import qualification_signature as key_weld_signature
    from lro.single_key_concrete import qualification_signature as key_concrete_signature
    from lro.concrete_components import distribution_signature
    c=rib_case()
    for signature in (column_signature,key_weld_signature,key_concrete_signature,
                      distribution_signature,lambda c:c.anchor_shear_signature):
        before=signature(c)
        for key in ('stiffener_t','stiffener_height','stiffener_flat',
                    'flange_stiffener_t','flange_stiffener_height','flange_stiffener_flat'):
            assert signature(replace(c,**{key:getattr(c,key)+1}))!=before,key


def test_first_commercial_thickness_is_strictly_above_actual_member():
    from lro.base_plate import STOCK
    from lro.base_stiffeners import suggested_thickness
    stock=sorted(set(STOCK.values()))
    for t,next_t in zip(stock,stock[1:]):assert suggested_thickness(t)==next_t
    assert suggested_thickness(stock[-1]) is None


@pytest.mark.parametrize('flat',[80.,120.,-1.])
def test_invalid_chamfer_stays_visible_as_a_draft_without_resistance_credit(flat):
    from lro.base_stiffeners import geometry_issues
    c=rib_case(stiffener_flat=flat);issues=geometry_issues(c)
    assert any('trecho reto' in i.text for i in issues)
    r=evaluate(c)
    assert r.geometry and r.component_outcome!='pass'


def test_optional_rib_fillet_leg_round_trip_and_active_signatures():
    c = rib_case()
    legacy = c.to_dict()
    assert 'rib_fillet_leg' not in legacy['connection']
    assert BasePlate.from_dict(legacy).rib_fillet_leg is None
    changed = replace(c, rib_fillet_leg=7.25)
    assert BasePlate.from_dict(changed.to_dict()).rib_fillet_leg == 7.25
    from lro.base_stiffeners_drawing import image_bytes as rib_image
    assert 'dois filetes contínuos de perna 7.25 mm' in rib_image(changed, 'svg').decode()
    assert changed.anchor_shear_signature != c.anchor_shear_signature
    assert replace(changed,stiffener_detail='none').anchor_shear_signature == replace(c,stiffener_detail='none').anchor_shear_signature
    for invalid in (0., -4., float('nan'), True):
        with pytest.raises(ValueError, match='perna de filete'):
            BasePlate.from_dict(replace(c,rib_fillet_leg=invalid).to_dict())


def test_reference_index_agrees_with_both_documents_and_a_weld_only_clash_is_detected():
    from lro.base_stiffeners import geometry_issues, closest_washer_to_weld
    c = replace(CASES[0], stiffener_detail='both', rib_fillet_leg=6.,
                stiffener_t=12.5, stiffener_height=65.,stiffener_flat=10.,
                flange_stiffener_t=12.5, flange_stiffener_height=65.,flange_stiffener_flat=10.)
    r = evaluate(c)
    caption = r.governing_caption(c)
    assert 'referência' in caption and r.governing.name in caption
    for detailed in (False, True):
        doc = Document(BytesIO(create_report(c,r,detailed=detailed)))
        assert caption in [p.text for p in doc.paragraphs]
    # Set the transverse row pitch to locate a washer outside the body but over its weld.
    from lro.base_plate_details import fixed_base_washer_geometry
    half = fixed_base_washer_geometry(c)['side']/2
    c = replace(c,a2=2*(half+c.stiffener_t/2+4.))
    assert closest_washer_to_weld(c)[0] <= -2.
    assert any('Filete da nervura NA' in i.text and i.severity=='interference' for i in geometry_issues(c))
    assert not any('Filete da nervura' in i.text for i in geometry_issues(replace(c,rib_fillet_leg=None)))


def test_four_lateral_full_penetration_joints_have_one_section_each():
    from lro.base_stiffeners import lateral_joint, LATERAL_JOINT
    from lro.base_stiffeners_drawing import image_bytes as rib_detail
    c = replace(CASES[0], stiffener_detail='flange',flange_stiffener_height=55.,
                flange_stiffener_t=CASES[0].column.tf+3.)
    joint=lateral_joint(c)
    assert joint['type']=='CJP' and joint['section_area_mm2']==55*c.column.tf
    assert lateral_joint(replace(c,stiffener_detail='web')) is None
    assert lateral_joint(replace(c,rib_fillet_leg=12.))==joint
    image=rib_detail(replace(c,rib_fillet_leg=6.),fmt='svg').decode()
    for i in range(1,5):
        assert f'rib_cjp_NM{i}' in image
        assert f'rib_detail_washer_A{i}' in image
        for side in (-1,1):
            assert f'rib_toe_NM{i}_{side}' in image
    for detail in (False,True):
        doc=Document(BytesIO(create_report(c,evaluate(c),detailed=detail)))
        assert LATERAL_JOINT in '\n'.join(doc.element.itertext())
