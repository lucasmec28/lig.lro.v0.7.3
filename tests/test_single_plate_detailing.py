"""Regression of the reported W200 case, short welds and real clearances."""
import io
import math
import sys
import tempfile
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest
from docx import Document

ROOT=Path(__file__).resolve().parents[1]
EXTRACT=tempfile.TemporaryDirectory(prefix='test_sp_detail_')
for archive in ('codigo_lro.zip','dg39_candidate.zip'):
    with zipfile.ZipFile(ROOT/archive) as z:z.extractall(EXTRACT.name)
sys.path.insert(0,EXTRACT.name)
from lro.models import Connection,profiles,KGF
from lro.engine import evaluate
from lro.single_plate_detailing import beam_flange_clearances
from lro.single_plate_full_depth import full_depth_weld_group,full_depth_weld_segments
from lro.double_cover_weld import elastic_throat_group
from lro.report import create_report


def reported_case():
    p=profiles()['W 200 x 15,0']
    return Connection(beam=p,support=p,kind='beam_web',n=2,pitch=70.,edge_v=35.,
        edge_h=35.,a=92.,gap=57.,tp=6.35,weld=4.,plate_top=30.,V=1300*KGF,
        N=2700*KGF,plate_shape='between_flanges',root_width=47.,corner_clip=15.,
        flange_weld=4.,clearance=10.)


def test_reported_case_calculates_without_false_collision_or_40mm_block():
    c=reported_case();r=evaluate(c)
    assert not any(i.severity=='error' for i in r.issues)
    assert not any(i.severity=='interference' for i in r.issues)
    assert len(r.checks)>0 and len(r.actual)>0
    assert len([i for i in r.issues if 'comprimento útil de 32.00' in i.text])==2
    assert len([i for i in r.issues if 'Folga de montagem' in i.text])==2
    for clearance in r.geometry['support_flange_clearances']:
        assert clearance['clearance_mm']==pytest.approx(9.15)
        assert not clearance['physical_overlap']
    # The released calculation must not mask a real failed resistance check.
    beam=next(x for x in r.checks if x.id=='bearing_beam')
    assert beam.ratio==pytest.approx(1.106087622303072)
    assert r.status=='NÃO ATENDE'
    assert r.local_scope_issues


def test_32mm_weld_uses_existing_4mm_leg_and_preserves_elastic_solution():
    c=reported_case();g=full_depth_weld_group(c,c.V,c.N)
    expected_area=2/math.sqrt(2)*(159.6*4+32*4+32*4)
    assert g['area_mm2']==pytest.approx(expected_area)
    old=elastic_throat_group(full_depth_weld_segments(c),c.N,-c.V,c.bolt_centroid_x,0.)
    assert g['max_stress_MPa']==pytest.approx(old['max_stress_MPa'])
    assert g['J_mm4']==pytest.approx(old['J_mm4'])
    assert all(s['specified_leg_mm']==s['design_leg_mm']==4 for s in g['segments'])


def test_shorter_than_four_legs_reduces_throat_area_and_retains_equilibrium():
    c=replace(reported_case(),root_width=23.) # 23 - 15 = 8 mm; wcalc=2 mm
    g=full_depth_weld_group(c,c.V,c.N)
    assert g['area_mm2']==pytest.approx(2/math.sqrt(2)*(159.6*4+8*2+8*2))
    for s in g['segments']:
        if s['id']!='web':
            assert s['specified_leg_mm']==4 and s['design_leg_mm']==2
            assert s['throat_mm']==pytest.approx(math.sqrt(2))
    eq=g['equilibrium']
    assert eq['integrated_Fx_N']==pytest.approx(c.N)
    assert eq['integrated_Fy_N']==pytest.approx(-c.V)
    assert eq['integrated_M_about_origin_Nmm']==pytest.approx(-c.bolt_centroid_x*c.V)
    assert not any(i.severity=='error' for i in evaluate(c).issues)


def test_rectangular_vertical_weld_and_hierarchy_share_effective_leg():
    c=replace(reported_case(),plate_shape='rectangular',kind='column_flange',db=12.7,
        pitch=35.,edge_v=19.,plate_top=40.,tp=25.4,weld=20.)
    r=evaluate(c)
    assert not any(i.severity=='error' for i in r.issues)
    assert c.hp==73.
    weld=next(q for q in r.checks if q.id=='weld')
    assert weld.resistance==pytest.approx(.6*485*(18.25/math.sqrt(2))/1.35)
    hierarchy=next(q for q in r.checks if q.id=='weld_development')
    assert hierarchy.resistance==18.25


@pytest.mark.parametrize('gap,clearance,collides,clear_ok',[
    (40.,0.,True,True),(47.85,10.,False,False),(47.85,0.,False,True),
    (57.,10.,False,False),(57.85,10.,False,True),(60.,10.,False,True)])
def test_physical_overlap_contact_and_clearance_are_distinct(gap,clearance,collides,clear_ok):
    rs=beam_flange_clearances(replace(reported_case(),gap=gap,clearance=clearance))
    assert all(q['physical_overlap']==collides for q in rs)
    assert all(q['clearance_satisfied']==clear_ok for q in rs)
    if collides:
        r=evaluate(replace(reported_case(),gap=gap,clearance=clearance))
        assert len([i for i in r.issues if 'Sobreposição física com a mesa' in i.text])==2


def test_coping_checks_remaining_tip_and_return_of_full_section():
    c=replace(reported_case(),gap=20.,cope='both',cope_length=37.85,cope_top=25.,cope_bottom=25.)
    assert all(not x['physical_overlap'] and x['clearance_satisfied'] for x in beam_flange_clearances(c))
    assert all(x['physical_overlap'] for x in beam_flange_clearances(replace(c,cope_length=10.)))
    top_only=beam_flange_clearances(replace(c,cope='top'))
    assert not top_only[0]['physical_overlap'] and top_only[1]['physical_overlap']
    assert beam_flange_clearances(replace(c,cope_top=4.))[0]['physical_overlap']


def test_vertical_offset_uses_actual_contour_distance():
    rs=beam_flange_clearances(replace(reported_case(),gap=20.,beam_level=205.))
    assert not any(q['physical_overlap'] for q in rs)
    assert rs[0]['clearance_satisfied']
    assert rs[1]['clearance_mm']==pytest.approx(5.)
    assert not rs[1]['clearance_satisfied']


@pytest.mark.parametrize('detailed',[False,True])
def test_docx_keeps_detailing_notices_effective_leg_and_real_failure(detailed):
    c=reported_case();r=evaluate(c)
    doc=Document(io.BytesIO(create_report(c,r,detailed=detailed)))
    text='\n'.join([p.text for p in doc.paragraphs]+[cell.text for t in doc.tables for row in t.rows for cell in row.cells])
    assert 'Folga de montagem' in text and '9.15 mm' in text
    assert '32.00 mm' in text and '6.2.6.2.3' in text and 'wcalc' in text
    assert 'GEOMETRIA INVÁLIDA' not in text and 'Interferência com a mesa' not in text
    assert 'NÃO ATENDE' in text and 'Mecanismo local não verificado' in text
