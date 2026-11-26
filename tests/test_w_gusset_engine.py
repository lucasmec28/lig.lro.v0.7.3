"""Independent numerical checks, geometry invariants and export contract."""
import io,math,sys,tempfile,zipfile
from pathlib import Path
from dataclasses import replace
import pytest
ROOT=Path(__file__).resolve().parents[1]
EXTRACT=tempfile.TemporaryDirectory(prefix='test_wwg_')
with zipfile.ZipFile(ROOT/'codigo_lro.zip') as z:z.extractall(EXTRACT.name)
sys.path.insert(0,EXTRACT.name)
import lro
lro.__path__.insert(0,str(ROOT/'w_gusset_overlay/lro'))
from lro.w_brace_gusset import *
from lro.w_brace_gusset_report import report_docx
from docx import Document

def row(result,name,case='Tração'):
    return next(q for q in result['checks'] if q['name']==name and q['case']==case)

def test_approved_geometry_and_actual_rectangle():
    c=demo();g=geometry(c);d=g['brace']['d'];tw=g['brace']['tw']
    assert point(g,0,d/2)[0]==pytest.approx(10)
    assert g['cope']-g['tip']==pytest.approx(10)
    a,b=g['polygon'][:2];s=(b[0]-a[0],b[1]-a[1])
    assert s[0]*g['si']-s[1]*g['co']==pytest.approx(0,abs=1e-8)
    tip=g['polygon'][1];sq=(-(tip[0]-g['ox'])*g['si']+tip[1]*g['co'])
    assert sq==pytest.approx(-d/2-20)
    a,b=g['polygon'][3],g['polygon'][2]
    angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    assert c.theta-angle==pytest.approx(35)
    assert g['Ag_rec']==pytest.approx(d*tw)
    assert g['Ag_rec']<g['brace']['area']
    assert len(g['bolts'])==c.rows*c.columns

def test_single_shear_830mpa_and_thread_toggle():
    c=replace(demo(),compression_N=0)
    q=row(evaluate(c),'Cisalhamento nominal por parafuso')
    expected=.45*math.pi*19.05**2/4*830/1.35
    assert q['capacity']==pytest.approx(expected)
    assert q['demand']==10000.
    q2=row(evaluate(replace(c,threads=False)),'Cisalhamento nominal por parafuso')
    assert q2['capacity']/q['capacity']==pytest.approx(.56/.45)

def test_minimum_45kn_per_active_direction_no_double_factoring():
    c=replace(demo(),tension_N=10000.,compression_N=0.)
    r=evaluate(c)
    assert r['inputs']['tension_N']==10000
    assert r['cases']==[{'name':'Tração','N':45000.,'sign':1}]
    assert row(r,'Cisalhamento nominal por parafuso')['demand']==7500
    assert evaluate(replace(c,tension_N=0))['status']=='NO_LOAD'

def test_block_areas_hand_calculation():
    c=replace(demo(),drilled=True);g=geometry(c)
    p=next(x for x in block_paths(c,g,'brace') if x['path']=='U 1–2')
    t=g['brace']['tw'];dh=20.6375
    assert p['Agv']==pytest.approx(2*170*t)
    assert p['Anv']==pytest.approx(2*(170-2.5*dh)*t)
    assert p['Ant']==pytest.approx((70-dh)*t)
    assert p['fraction']==1
    one=replace(c,columns=1)
    assert all(not x['path'].startswith('U') for x in block_paths(one,geometry(one),'brace'))

def test_fillet_elastic_equilibrium():
    c=replace(demo(),compression_N=0);r=evaluate(c);root=r['details']['Tração_root'];L=root['L']
    assert sum(root['qx'])/2*L==pytest.approx(root['H'])
    assert (root['qx'][0]-root['qx'][1])*L*L/12==pytest.approx(root['M'])
    assert root['qy']*L==pytest.approx(root['V'])
    R=2*6/math.sqrt(2)*.6*485/1.35
    assert row(r,'Grupo de dois filetes — máximo nominal')['capacity']==pytest.approx(R)

def test_compression_requires_data_and_never_reuses_tension_rupture():
    c=replace(demo(),tension_N=0,compression_N=60000)
    r=evaluate(c);assert r['pending']
    assert all('Ruptura nominal da seção líquida'!=q['name'] for q in r['checks'])
    assert not any('Estabilidade em compressão'==q['name'] for q in r['checks'])
    r=evaluate(replace(c,Le_brace=100,Le_gusset=250,stability_source='Fixture: Le prescribed for independent numerical validation',column_restrained=True))
    assert len([q for q in r['checks'] if q['name']=='Estabilidade em compressão'])==2
    for q in r['checks']:
        if q['name']=='Estabilidade em compressão':assert q['capacity']>0

def test_no_hidden_lap_block_after_explicit_designer_criterion():
    r=evaluate(replace(demo(),compression_N=0))
    assert 'analogia' in r['end_axis_criterion']
    assert not any('excentricidade' in x for x in r['pending'])
    assert r['geometry']['lap_e']>0

def test_geometric_warning_preserves_independent_checks_and_rejects_impossible_holes():
    c=replace(demo(),gauge=40.) # 2.7db violated, holes do not overlap
    r=evaluate(c);assert r['warnings']
    assert row(r,'Cisalhamento nominal por parafuso')['capacity']>0
    r=evaluate(replace(c,gauge=5.))
    assert r['pending'] and any('filetes' in q['name'] for q in r['checks'])

def test_summary_has_exactly_two_native_tables_and_preserves_pending():
    c=demo();d=Document(io.BytesIO(report_docx(c,summary=True)))
    assert len(d.tables)==2
    content='\n'.join(cell.text for t in d.tables for row_ in t.rows for cell in row_.cells)
    assert 'NÃO VERIFICADO' in content and 'Le' in content
    assert 'analogia' in content and 'tw' in content
    assert not d.inline_shapes
    full=Document(io.BytesIO(report_docx(c,summary=False)))
    assert len(full.inline_shapes)==1
    assert any('Critérios' in p.text for p in full.paragraphs)

def test_summary_recalculates_instead_of_exporting_cached_pass():
    d=Document(io.BytesIO(report_docx(replace(demo(),tension_N=1e8),summary=True)))
    assert any('NÃO ATENDE' in cell.text for row_ in d.tables[1].rows for cell in row_.cells)

def test_long_grip_reduction_is_per_1point5mm_and_pretension_exempts():
    c=replace(demo(),db=12.7,plate_t=80.,compression_N=0.)
    r=evaluate(c);r2=evaluate(replace(c,pretensioned=True))
    grip=geometry(c)['brace']['tw']+80
    expected=1-.01*(grip-5*12.7)/1.5
    assert r['details']['bolt_R']/r2['details']['bolt_R']==pytest.approx(expected)

def test_grid_expands_in_both_directions():
    for nr,nc in [(2,1),(4,3),(6,2)]:
        c=replace(demo(),rows=nr,columns=nc,gauge=45)
        assert geometry(c)['n']==nr*nc

def test_compression_elastic_branch_independent_numeric_example():
    # 100x10 mm, effective length500 mm, fy250 MPa: Euler weak axis governs.
    r=buckling_screen(100.,10.,500.,250.)
    assert r['Ne']==pytest.approx(65797.36267392905)
    assert r['capacity']==pytest.approx(.877*65797.36267392905/1.1)

def test_spacing_preference_is_not_misreported_as_minimum():
    c=replace(demo(),gauge=2.8*19.05)
    r=evaluate(c)
    assert any('preferência' in w for w in r['warnings'])
    assert not any('mínimo de 2,7' in w for w in r['warnings'])

@pytest.mark.parametrize('field,value',[('theta',0),('theta',90),('plate_t',float('nan')),('rows',1.5),('db',-1)])
def test_invalid_data_no_arithmetic_errors(field,value):
    r=evaluate(replace(demo(),**{field:value}));assert r['status']=='INVALID_INPUT' and r['errors']
