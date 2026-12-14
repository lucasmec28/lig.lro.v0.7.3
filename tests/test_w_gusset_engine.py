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
# Em uma suíte com Streamlit, respeitar a origem verificada de todos os módulos.
if not getattr(lro, "_lro_loaded_bundle", None):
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
    c=replace(demo(),tension_N=0,compression_N=60000,stability_mode='direct')
    r=evaluate(c);assert r['pending']
    assert all('Ruptura nominal da seção líquida'!=q['name'] for q in r['checks'])
    assert not any('Estabilidade em compressão'==q['name'] and q['group']=='Diagonal recortada' for q in r['checks'])
    assert any('Estabilidade em compressão'==q['name'] and q['group']=='Gusset' for q in r['checks'])
    r=evaluate(replace(c,stability_mode='direct',Le_brace=100,Le_gusset=250,stability_source='Fixture: Le prescribed for independent numerical validation',column_restrained=True))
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
    assert len(full.inline_shapes)==2  # current geometry + measured compression lengths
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

def test_effective_length_modes_preserve_resistances_and_trace_selected_inputs():
    c=replace(demo(),stability_mode='direct',Le_brace=240.,Le_gusset=500.,gusset_stability_mode='direct',stability_source='Teste: vínculos definidos externamente')
    direct=evaluate(c)
    kl=replace(c,stability_mode='k_l',gusset_stability_mode='k_l',L_brace_source='manual',L_brace=200.,K_brace=1.2,L_gusset=250.,K_gusset=2.)
    calculated=evaluate(kl)
    assert [(q['name'],q['case'],q['demand'],q['capacity'],q['utilization'],q['status']) for q in direct['checks']]==[
           (q['name'],q['case'],q['demand'],q['capacity'],q['utilization'],q['status']) for q in calculated['checks']]
    doc=Document(io.BytesIO(report_docx(kl,summary=True)))
    assert len(doc.tables)==2
    content='\n'.join(cell.text for t in doc.tables for rw in t.rows for cell in rw.cells)
    assert 'L = 200,00 mm; K = 1,200; Le = K × L = 240,00 mm' in content
    assert 'L = 250,00 mm; K = 2,000; Le = K × L = 500,00 mm' in content

def test_geometry_lengths_follow_inputs_without_assuming_a_restraint():
    c=replace(demo(),stability_mode='k_l',gusset_stability_mode='k_l',L_brace_source='cope',L_gusset_source='axis_to_first',
              K_brace=1.2,K_gusset=2.,stability_source='Teste de medidas; fatores explícitos')
    g=geometry(c);dims=stability_geometry(g);data=stability_data(c,g)
    assert data['brace']['Le']==pytest.approx(1.2*(40+2*65+40+10))
    co=math.cos(math.radians(c.theta));si=math.sin(math.radians(c.theta))
    expected=40+(10+g['brace']['d']*si/2)/co
    assert data['gusset']['Le']==pytest.approx(2*expected)
    # Each measured gusset segment ends on the actual column face x=0.
    for q,key in [(-g['width_gusset']/2,'G_lower'),(0.,'G_axis'),(g['width_gusset']/2,'G_upper')]:
        end=point(g,g['first'],q)
        assert end[0]-dims[key]*co==pytest.approx(0.,abs=1e-8)
    changed=replace(c,rows=4,pitch=75.,theta=60.)
    updated=stability_data(changed)
    assert updated['brace']['Le']==pytest.approx(1.2*(40+3*75+40+10))
    assert updated['gusset']['Le']!=data['gusset']['Le']
    assert stability_data(replace(changed,L_brace_source='after_last'))['brace']['L']==50.
    missing=evaluate(replace(c,K_brace=0.))
    assert any(q['group']=='Diagonal recortada' and 'L e K' in q['name'] and q['status']=='NÃO VERIFICADO' for q in missing['checks'])
    assert any(q['group']=='Gusset' and q['name']=='Estabilidade em compressão' for q in missing['checks'])
    assert row(missing,'Cisalhamento nominal por parafuso')['capacity']>0

def test_default_recorte_length_uses_user_dimensions_and_approved_k():
    # User drawing dated 27/11/2026: 40 + 2*70 + 40 + 10 = 230 mm.
    c=replace(demo(),brace='W 200 x 52,0 (H)',column='W 460 x 60,0',theta=54.,pitch=70.)
    item=stability_data(c)['brace']
    assert item['mode']=='auto'
    assert item['L']==230.
    assert item['K']==2. and item['Le']==460.
    assert 'Hipótese de projeto' in item['source'] and '27/11/2026' in item['source']
    changed=stability_data(replace(c,rows=4))['brace']
    assert changed['L']==300. and changed['Le']==600.
    result=evaluate(c)
    assert not any('trecho recortado' in msg for msg in result['pending'])
    auto_row=next(q for q in result['checks'] if q['group']=='Diagonal recortada' and q['name']=='Estabilidade em compressão')
    manual=evaluate(replace(c,stability_mode='direct',Le_brace=460.,stability_source='Fixture: same Le'))
    manual_row=next(q for q in manual['checks'] if q['group']=='Diagonal recortada' and q['name']=='Estabilidade em compressão')
    assert auto_row['capacity']==pytest.approx(manual_row['capacity'])
    # Automatic factors must not leak between components or use dormant manual values.
    assert stability_data(replace(c,K_brace=9.,Le_brace=6930.,K_gusset=9.))['brace']==item
    assert stability_data(c)['gusset']['K']==1.2
    for summary in (False,True):
        doc=Document(io.BytesIO(report_docx(c,summary=summary)))
        assert len(doc.tables)==2
        content=' '.join(cell.text for table in doc.tables for rw in table.rows for cell in rw.cells)
        assert 'L = 230,00 mm; K = 2,000; Le = K × L = 460,00 mm' in content
        assert 'Hipótese de projeto' in content
    legacy=replace(c,stability_mode='direct',Le_brace=345.,L_brace_source='manual')
    assert read_project(project_json(legacy).encode())==legacy
    assert stability_data(legacy)['brace']['Le']==345.

def test_vector_drawing_tracks_bolt_grid_and_dimensions():
    from lro.w_brace_gusset_drawing import image_bytes
    from xml.etree import ElementTree as ET
    c=replace(demo(),rows=4,columns=3,gauge=55.,pitch=70.,theta=60.)
    root=ET.fromstring(image_bytes(c,'svg'))
    ids=[el.attrib.get('id','') for el in root.iter()]
    # Elevation and unfolded web each display the actual 12-hole group.
    assert sum(key.startswith('hole_') for key in ids)==24
    texts=' '.join(el.text or '' for el in root.iter() if el.tag.endswith('text'))
    assert 'Recorte = 300' in texts and '3 × 70 = 210' in texts and 'θ = 60°' in texts
    for key in ['dimension_column_gap','dimension_return_gap','dimension_lower_offset','angle_top_35']:
        assert key in ids

@pytest.mark.parametrize('field,value',[('theta',0),('theta',90),('plate_t',float('nan')),('rows',1.5),('db',-1),('K_brace',float('nan')),('L_gusset',-1),('stability_mode','unknown')])
def test_invalid_data_no_arithmetic_errors(field,value):
    r=evaluate(replace(demo(),**{field:value}));assert r['status']=='INVALID_INPUT' and r['errors']


def test_automatic_gusset_length_has_independent_geometry_and_registered_source():
    c=replace(demo(),stability_mode='direct');g=geometry(c);value=stability_data(c)['gusset']
    expected_L=40+(10+254*math.sin(math.radians(40))/2)/math.cos(math.radians(40))
    assert value['K']==1.2
    assert value['L']==pytest.approx(expected_L)
    assert value['Le']==pytest.approx(1.2*expected_L)
    assert 'Tabela 1' in value['source']
    assert stability_data(replace(c,theta=60.))['gusset']['Le']>value['Le']
    assert stability_data(replace(c,brace_end=60.))['gusset']['Le']==pytest.approx(value['Le']+24)
    assert stability_data(replace(c,brace='W 200 x 15,0'))['gusset']['Le']<value['Le']
    r=evaluate(c)
    assert row(r,'Estabilidade em compressão','Compressão')['group']=='Gusset'
    assert any('trecho recortado' in p for p in r['pending'])
    direct=replace(c,gusset_stability_mode='direct',Le_gusset=value['Le'],stability_source='Fixture: same effective length')
    assert row(evaluate(direct),'Estabilidade em compressão','Compressão')['capacity']==pytest.approx(row(r,'Estabilidade em compressão','Compressão')['capacity'])
    doc=Document(io.BytesIO(report_docx(c,summary=True)))
    assert len(doc.tables)==2
    text=' '.join(cell.text for table_ in doc.tables for rw in table_.rows for cell in rw.cells)
    assert 'K = 1,200' in text and 'Não é a altura vertical' in text and 'Tabela 1' in text


def test_json_roundtrip_preserves_all_inputs_and_unfinished_drafts():
    c=replace(demo(),project='Teste JSON — çã',tension_N=12345.678901234567,compression_N=45678.90123456789,
        columns=1,gauge=91.5,threads=False,drilled=True,pretensioned=True,fw=415.,bolt='ASTM F3125 A490',
        brace_steel='ASTM A36',column_steel='ASTM A36',plate_steel='ASTM A572 Gr.50',
        Le_brace=321.25,Le_gusset=432.75,L_brace=111.25,L_gusset=222.5,K_brace=1.35,K_gusset=1.65,
        stability_mode='k_l',gusset_stability_mode='auto',L_brace_source='after_last',L_gusset_source='axis_to_first',
        column_end=450.,column_restrained=True,stability_source='Fonte de teste; ambos os modos preservados')
    for case in [Case(),c,replace(c,stability_mode='auto'),replace(c,gusset_stability_mode='direct'),replace(c,gusset_stability_mode='k_l'),replace(c,compression_N=0.)]:
        assert read_project(project_json(case).encode())==case
    saved=c.to_dict();saved['verification']={'status':'PASS'}
    restored=Case.from_dict(saved)
    assert restored==c
    assert 'verification' not in restored.to_dict()


@pytest.mark.parametrize('change',[
    lambda d:d.update(connection_type='end_plate'),
    lambda d:d.update(schema_version=2),
    lambda d:d['units'].update(force='kN'),
    lambda d:d['connection'].pop('K_gusset'),
    lambda d:d['connection'].update(threads='false'),
    lambda d:d['connection'].update(rows=True),
    lambda d:d['connection'].update(rows=101),
    lambda d:d['connection'].update(plate_t=-1),
    lambda d:d['connection'].update(tension_N=float('nan')),
    lambda d:d['connection'].update(stability_mode='inventado'),
    lambda d:d['connection'].update(gusset_stability_mode='inventado'),
    lambda d:d['connection'].update(db=19.1),
    lambda d:d['connection'].update(brace='Perfil inexistente'),
    lambda d:d['catalogue_profiles']['brace'].update(tw=99.),
])
def test_json_rejects_incompatible_or_incomplete_inputs(change):
    saved=demo().to_dict();change(saved)
    with pytest.raises(ValueError):Case.from_dict(saved)


@pytest.mark.parametrize('raw',[b'{',b'[]',b'\xff',b'{"schema_version":1,"schema_version":1}',b'{"x":NaN}',b' '*1_000_001])
def test_bad_json_preserves_current_project_and_calculation(raw):
    from lro.w_brace_gusset_ui import import_project,signature
    current=asdict(demo());state={'wwg_upload':io.BytesIO(raw),'wwg_draft':current,'wwg_calculated':signature(demo())}
    import_project(state)
    assert state['wwg_draft']==current and state['wwg_calculated']==signature(demo())
    assert 'preservadas' in state['wwg_import_error']
