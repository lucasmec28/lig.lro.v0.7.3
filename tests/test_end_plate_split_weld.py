"""Independent web/flange welds, legacy import, physical envelopes and reports."""
from dataclasses import replace
from io import BytesIO
from pathlib import Path
import sys,tempfile,zipfile,json,math
import pytest
from docx import Document

ROOT=Path(__file__).resolve().parents[1]
TEMP=tempfile.TemporaryDirectory(prefix='ep_split_weld_')
for filename in ('codigo_lro.zip','dg39_candidate.zip'):
    with zipfile.ZipFile(ROOT/filename) as z:z.extractall(TEMP.name)
sys.path.insert(0,TEMP.name)
from lro.end_plate import EndPlate,evaluate,presets
from lro.models import profiles,KGF
from lro.end_plate_report import create_report
from lro.end_plate_drawing import image_bytes


def small_welded_beam():
    p=profiles()
    return EndPlate(p['VS 200 x 26'],p['HP 310 x 79,0 (H)'],support_steel='ASTM A572 Gr.50',
        bp=140.,gauge=80.,n=2,pitch=120.,overhang=10.,weld=6.,
        V=1350*KGF,N=4138*KGF)


def test_legacy_common_leg_is_preserved_and_split_solves_reported_detail():
    c=small_welded_beam();native=c.to_dict()
    assert 'flange_weld' not in native['connection']
    loaded=EndPlate.from_dict(json.loads(json.dumps(native)))
    assert loaded.weld==loaded.flange_weld_size==6.
    old=evaluate(loaded)
    assert old.status=='NÃO ATENDE AO DETALHAMENTO'
    assert len([i for i in old.issues if i.severity=='noncompliance'])==1
    assert not any(i.severity=='interference' for i in old.issues)
    c=replace(loaded,weld=4.,flange_weld=6.);r=evaluate(c)
    assert r.status=='ATENDE ÀS VERIFICAÇÕES REALIZADAS'
    assert not any(i.severity in ('error','interference','noncompliance') for i in r.issues)
    assert any('recomendação complementar' in i.text for i in r.issues)
    assert max(x.ratio for x in r.checks)==pytest.approx(.42752106371509524)
    assert EndPlate.from_dict(json.loads(json.dumps(c.to_dict())))==c


def test_each_leg_changes_only_its_weld_and_base_metal_paths():
    c=replace(small_welded_beam(),weld=4.,flange_weld=6.)
    base={x.id:x for x in evaluate(c).checks}
    for changed,allowed in [(replace(c,weld=3.),{'epnv_weld_web','epnv_base_web'}),
                            (replace(c,flange_weld=5.),{'epnv_weld_flanges','epnv_base_flanges'})]:
        rows={x.id:x for x in evaluate(changed).checks}
        for key,row in base.items():
            if key in allowed:assert rows[key].resistance!=row.resistance
            else:assert rows[key].resistance==row.resistance and rows[key].demand==row.demand
    a=evaluate(c).geometry['actions']
    assert a['weld_web_length']==173.
    assert a['weld_flange_outer']==118.
    assert a['weld_flange_inner']==50.625
    assert a['weld_web_area']==pytest.approx(2*4/math.sqrt(2)*173)
    assert a['weld_flange_area']==pytest.approx((6*118+2*6*50.625)/math.sqrt(2))


def test_vertical_clearance_and_overhang_use_flange_leg():
    c=replace(small_welded_beam(),weld=4.,flange_weld=6.,pitch=136.)
    assert any('Linha interna' in i.text for i in evaluate(c).issues)
    assert not any('Linha interna' in i.text for i in evaluate(replace(c,flange_weld=4.)).issues)
    c=replace(c,pitch=120.,overhang=5.)
    assert any('sobra superior/inferior' in i.text for i in evaluate(c).issues)
    assert not any('sobra superior/inferior' in i.text for i in evaluate(replace(c,flange_weld=5.)).issues)


@pytest.mark.parametrize('value',[0.,-1.,float('nan'),float('inf'),True,'6'])
def test_invalid_flange_leg_is_rejected(value):
    r=evaluate(replace(small_welded_beam(),flange_weld=value))
    assert not r.checks
    assert any(i.severity=='error' for i in r.issues)


@pytest.mark.parametrize('detailed',[False,True])
def test_reports_keep_two_tables_and_both_legs(detailed):
    c=replace(small_welded_beam(),weld=4.,flange_weld=6.)
    d=Document(BytesIO(create_report(c,evaluate(c),detailed)))
    assert len(d.tables)==2
    cells=' '.join(cell.text for t in d.tables for row in t.rows for cell in row.cells)
    assert 'Alma: w=4,00 mm; mesas: w=6,00 mm' in cells
    svg=image_bytes(c,'svg').decode()
    assert 'alma w = 4 mm' in svg and 'Mesas w = 6 mm' in svg


def test_moment_json_does_not_gain_unused_flange_fillet():
    for c in presets().values():
        if c.kind=='moment':assert 'flange_weld' not in c.to_dict()['connection']
