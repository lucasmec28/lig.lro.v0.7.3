"""Independent equilibrium, source capacities, migration, and output regression."""
from copy import deepcopy
from dataclasses import replace
from io import BytesIO
import json
import math
from pathlib import Path
import sys
import tempfile
import zipfile
import pytest
from docx import Document

ROOT=Path(__file__).resolve().parents[1]
EXTRACT=tempfile.TemporaryDirectory(prefix='test_ws_nmv_')
for archive in ('codigo_lro.zip','dg39_candidate.zip'):
    with zipfile.ZipFile(ROOT/archive) as z:z.extractall(EXTRACT.name)
sys.path.insert(0,EXTRACT.name)
import lro
# Em uma suíte com Streamlit, respeitar a origem verificada de todos os módulos.
if not getattr(lro, "_lro_loaded_bundle", None):
    lro.__path__.insert(0,str(Path(EXTRACT.name)/'lro'))
    lro.__path__.insert(0,str(ROOT/'w_splice_overlay/lro'))
from lro.models import profiles
from lro.w_splice_nmv import WConventional,evaluate,import_project,input_digest,conventional_w200_example
from lro.w_splice_conventional import WConventional as Old,evaluate as old_evaluate
from lro.w_splice_biaxial import WBiaxial
from lro.w_splice import WSplice
from lro.w_splice_nmv_report import report_docx,verification_rows
from lro.w_splice_nmv_drawing import image_bytes


def example(**kw):
    return replace(WConventional(profiles()['W 310 x 97,0 (H)'],db=20.,hole_diameter=22.,minimum_action_policy='actual_actions_engineer_choice',minimum_reference='Caso de teste hipotético'),**kw)


@pytest.mark.parametrize('N,M,V',[(120000.,0.,0.),(-120000.,0.,0.),(0.,40e6,0.),(0.,-40e6,0.),(0.,0.,50000.),(0.,0.,-50000.),(-200000.,30e6,60000.),(200000.,-30e6,-60000.)])
@pytest.mark.parametrize('inner',[True,False])
def test_signed_equilibrium_and_legacy_source_checks(N,M,V,inner):
    c=example(N=N,M=M,V=V,include_inner_flange_plates=inner,flange_bolt_gauge=170.)
    r=evaluate(c);lm=r['load_model'];h=c.profile.d-c.profile.tf
    assert lm['top_force_N']==pytest.approx(N/2-M/h)
    assert lm['bottom_force_N']==pytest.approx(N/2+M/h)
    assert lm['top_force_N']+lm['bottom_force_N']==pytest.approx(N)
    assert (lm['bottom_force_N']-lm['top_force_N'])*h/2==pytest.approx(M)
    for group in lm['web_groups']:
        e=group['center_x_mm'];s=-1 if e<0 else 1
        assert sum(b['qx_N'] for b in group['bolts'])==pytest.approx(0,abs=1e-8)
        assert sum(b['qy_N'] for b in group['bolts'])==pytest.approx(s*V)
        assert sum(b['x_local_mm']*b['qy_N']-b['y_mm']*b['qx_N'] for b in group['bolts'])==pytest.approx(-abs(e)*V)
    old=Old(**{k:getattr(c,k) for k in c.__dataclass_fields__})
    prior={q['id']:q for q in old_evaluate(old)['checks'] if not q['details'].get('additional_design_screen')}
    assert len(r['checks'])==len(prior)
    for q in r['checks']:
        assert q['demand']==pytest.approx(prior[q['id']]['demand'])
        assert q['capacity']==pytest.approx(prior[q['id']]['capacity'])
    assert not any('additional_screen' in q['id'] or '_bearing_xy_' in q['id'] for q in r['checks'])


def test_bolt_planes_and_cover_force_redistribution_on_toggle():
    a=evaluate(example(N=200000.,M=0.,V=0.))
    b=evaluate(example(N=200000.,M=0.,V=0.,include_inner_flange_plates=False,flange_bolt_gauge=170.))
    assert a['components']['outer_top']['force_N']==50000.
    assert a['components']['inner_top_negative']['force_N']==25000.
    assert b['components']['outer_top']['force_N']==100000.
    assert not any('inner' in x for x in b['physical_covers'])
    qa=next(q for q in a['checks'] if q['id']=='actual:bolt_flange_top_right_0_plane1')
    qb=next(q for q in b['checks'] if q['id']=='actual:bolt_flange_top_right_0_plane1')
    assert qa['demand']==6250.
    assert qb['demand']==12500.
    assert qa['capacity']==pytest.approx(.45*math.pi*20**2/4*830/1.35)
    assert b['bolts']['flange_shear_planes']==1 and b['bolts']['web_shear_planes']==2


def test_block_source_equation_and_net_hole_deduction():
    r=evaluate(example(N=100000.,M=0.,V=50000.))
    assert r['geometry']['dn']==24.
    q=next(q for q in r['checks'] if q['id']=='actual:outer_top_net_tension')
    assert q['capacity']==pytest.approx(400*min((240-2*24)*16,.85*240*16)/1.35)
    q=next(q for q in r['checks'] if ':web_cover_negative_block_' in q['id'])
    d=q['details']
    assert q['capacity']==pytest.approx((min(.6*250*d['Agv_mm2'],.6*400*d['Anv_mm2'])+.5*400*d['Ant_mm2'])/1.35)
    assert q['demand']==25000.


def test_force_floor_and_whole_governing_case_are_preserved():
    c=example(N=-3000.,M=7e6,V=4000.,minimum_action_policy='provided_envelope',minimum_N=150000.,minimum_M=-10e6,minimum_V=-50000.)
    r=evaluate(c)
    actual,minimum,floor=r['load_cases']
    assert (actual['N_N'],actual['M_Nmm'],actual['V_N'])==(-3000.,7e6,4000.)
    assert (floor['N_N'],floor['M_Nmm'],floor['V_N'])==(-27000.,7e6,36000.)
    for env in r['mechanism_envelopes']:
        qs=[q for q in r['checks'] if q['id'] in env['member_check_ids']]
        assert env['governing_check']==max(qs,key=lambda q:q['utilization'])


def test_supported_result_not_masked_by_tool_warning_or_by_real_failure():
    c=example(tool_radius=100.)
    r=evaluate(c)
    assert r['status']=='LOCAL_CHECKS_PASS_WITHIN_SCOPE'
    assert any(i.get('category')=='ASSEMBLY_WARNING' for i in r['issues'])
    assert r['summary']['complete_local_checks']
    assert evaluate(replace(c,N=5e6))['status']=='VERIFIED_SUBCHECK_FAIL'
    assert evaluate(replace(c,N=0.,M=0.,V=0.))['status']=='NOT_EVALUATED'


def test_invalid_fit_keeps_independent_checks_but_never_approves():
    r=evaluate(example(flange_outer_width=330.,flange_inner_width=165.))
    assert r['status']=='INVALID_GEOMETRY' and r['checks']
    assert not r['summary']['complete_local_checks']
    r=evaluate(example(web_rows=1))
    assert r['status']=='OUTSIDE_CONVENTIONAL_SCOPE'
    r=evaluate(example(gap=100.))
    assert any(i.get('code')=='WEB_SCALAR_BLOCK_ECCENTRICITY_MAPPING_PENDING' for i in r['issues'])
    assert not r['summary']['complete_local_checks']


@pytest.mark.parametrize('inner',[True,False])
def test_json_roundtrip_exact_signs_and_inactive_geometry(inner):
    c=example(N=-123456.789123,M=-45678901.123,V=78901.2345,include_inner_flange_plates=inner,flange_bolt_gauge=170.)
    d=json.loads(json.dumps(c.to_dict()));x,notes=import_project(d)
    assert x.to_dict()==d and not notes
    assert input_digest(x)==input_digest(c)
    assert input_digest(replace(x,M=x.M+1))!=input_digest(c)


@pytest.mark.parametrize('mutation',[lambda d:d['connection'].pop('N'),lambda d:d['connection'].update(N=True),lambda d:d['connection'].update(M=float('nan')),lambda d:d.update(schema_version=True),lambda d:d['connection'].update(M_weak=10.)])
def test_json_rejects_missing_wrong_typed_and_out_of_scope_data(mutation):
    d=example().to_dict();mutation(d)
    with pytest.raises(ValueError):import_project(d)


def test_migration_preserves_actions_and_rejects_biaxial_nonzero():
    old=Old(profiles()['W 310 x 97,0 (H)'],N=-777.,M=33e6,V=-555.)
    c,notes=import_project(old.to_dict());assert notes and (c.N,c.M,c.V)==(old.N,old.M,old.V)
    c,notes=import_project(WSplice(old.profile,N=123000.).to_dict())
    assert c.N==123000. and c.minimum_action_policy=='actual_actions_engineer_choice' and 'integralmente pelas mesas' in notes[0]
    biax=WBiaxial(old.profile,M_weak=1.)
    with pytest.raises(ValueError,match='não serão descartados'):import_project(biax.to_dict())
    c,notes=import_project(replace(biax,M_weak=0.).to_dict());assert notes and c.M==biax.M


@pytest.mark.parametrize('inner',[True,False])
def test_summary_word_two_tables_actual_topology_and_signs(inner):
    c=example(N=-123456.789,M=-25e6,V=-67890.,include_inner_flange_plates=inner,flange_bolt_gauge=170.)
    d=Document(BytesIO(report_docx(c,summary=True)))
    assert len(d.tables)==2
    text='\n'.join(cell.text for t in d.tables for row in t.rows for cell in row.cells)
    assert 'Momento no eixo fraco' not in text
    assert ('Tira interna · 4 peças' in text)==inner
    assert 'M · eixo forte' in text and 'V · plano da alma' in text and 'compressão' in text
    assert input_digest(c) in '\n'.join(p.text for p in d.paragraphs)


def test_current_drawing_and_all_three_views():
    c=example(N=9810.,M=0.,V=0.,flange_rows=5,flange_pitch=70.)
    svg=image_bytes(c,fmt='svg').decode()
    assert 'eixo fraco' not in svg and 'WS-NMV-R03' in svg
    assert '730' in svg # gap + 2*(40+4*70+40)
    for view in ('corte','alma','mesa'):assert image_bytes(c,view=view).startswith(b'\x89PNG')


@pytest.mark.parametrize('rows,levels',[(2,2),(2,4),(3,2),(3,3),(4,4)])
@pytest.mark.parametrize('V',[24000.,-24000.])
def test_variable_grid_against_independent_minimum_energy_group(rows,levels,V):
    import numpy as np
    c=example(web_rows=rows,web_levels=levels,web_height=(levels-1)*70.+80.,web_pitch=60.,V=V)
    r=evaluate(c)
    assert r['load_model'] and not any(i['severity']=='numerical_failure' for i in r['issues'])
    n=rows*levels
    assert r['bolts']['total_bolts']==8*c.flange_rows+2*n
    for gr in r['load_model']['web_groups']:
        bolts=gr['bolts'];assert len(bolts)==n
        # Independent constrained minimum-energy solution, not the closed-form
        # centroid/polar-sum formula used by the implementation.
        B=np.zeros((3,2*n));B[0,::2]=1;B[1,1::2]=1
        B[2,::2]=[-b['y_mm'] for b in bolts]
        B[2,1::2]=[b['x_mm']-gr['center_x_mm'] for b in bolts]
        target=np.array([0.,(-1 if gr['side']=='left' else 1)*V,-abs(gr['center_x_mm'])*V])
        expected=B.T@np.linalg.solve(B@B.T,target)
        actual=np.array([q for b in bolts for q in (b['qx_N'],b['qy_N'])])
        assert actual==pytest.approx(expected,abs=1e-8)
        assert B@actual==pytest.approx(target,abs=1e-8)
    for name in ('cover_residual_Fx_N','cover_residual_Fy_N','cover_residual_M_Nmm'):
        assert r['load_model'][name]==pytest.approx(0.,abs=1e-7)
    # Every contiguous pair of shear-leg columns, both free side prefixes,
    # every height prefix and both actual top/bottom edges must be present.
    from math import comb
    paths=r['web_block_paths'];assert len(paths)==2*levels*(comb(2*rows,2)+4*rows)
    assert max(p['k'] for p in paths)==levels
    assert len({p['id'] for p in paths})==len(paths)
    bolts=[b for gr in r['load_model']['web_groups'] for b in gr['bolts']]
    for p in paths:
        chosen=[b for b in bolts if b['x_mm'] in p['columns_mm'] and b['level_index'] in p['level_ids']]
        assert len(chosen)==p['subset_bolt_count']
        assert p['subset_Fx_N']==pytest.approx(sum(b['qx_N']/2 for b in chosen))
        assert p['subset_Fy_N']==pytest.approx(sum(b['qy_N']/2 for b in chosen))
    net=next(q for q in r['checks'] if q['id']=='actual:member_web_shear_net')
    assert net['details']['An_mm2']==pytest.approx((c.profile.d-2*c.profile.tf-levels*r['geometry']['dn'])*c.profile.tw)


def test_user_example_preserves_sources_and_corrects_only_declared_inputs():
    source=json.loads((ROOT/'tests/fixtures/w_splice_w200_user_v3.json').read_text())
    imported,notes=import_project(source)
    assert (imported.N,imported.M,imported.V)==(-509945.8,1961330.,1961.33)
    assert imported.minimum_action_policy=='actual_actions_engineer_choice' and notes
    assert evaluate(imported)['status']=='INVALID_GEOMETRY'
    c=conventional_w200_example();r=evaluate(c)
    allowed={'project','notes','db','hole_diameter','web_height','web_levels','web_pitch','web_gauge','minimum_action_policy','minimum_reference'}
    original=source['connection'];current=c.to_dict()['connection']
    assert all(current[k]==v for k,v in original.items() if k not in allowed)
    assert (c.web_height,c.web_rows,c.web_levels,c.web_pitch,c.web_gauge)==(150.,2,2,80.,90.)
    assert r['status']=='LOCAL_CHECKS_PASS_WITHIN_SCOPE'
    assert not any(i.get('category')=='ASSEMBLY_WARNING' for i in r['issues'])
    assert (c.db,c.hole_diameter)==(19.05,20.6375)
    assert r['summary']['governing_utilization']==pytest.approx(.5603315575670024)
    older=replace(c,db=20.,hole_diameter=22.)
    assert evaluate(older)['summary']['governing_utilization']==pytest.approx(.5083643076748977)
    assert r['bolts']['total_bolts']==32 and len(r['web_block_paths'])==56
    assert r['summary']['global_member_status']=='EXTERNAL_NOT_SUPPLIED'
    restored,notes=import_project(json.loads(json.dumps(c.to_dict())))
    assert restored==c and not notes
    for summary in (True,False):
        doc=Document(BytesIO(report_docx(c,summary=summary)))
        assert len(doc.tables)==(2 if summary else 3)
        text='\n'.join(cell.text for t in doc.tables for row in t.rows for cell in row.cells)
        assert '2 × 2' in text and '150' in text


def test_r01_contract_is_read_explicitly_without_resetting_grid():
    c=example(web_rows=3,web_levels=2)
    data=c.to_dict();data['component_version']='WS-NMV-R01'
    data['fixed_assumptions']=c.previous_fixed_assumptions
    restored,notes=import_project(data)
    assert restored==c and notes
    assert restored.to_dict()['fixed_assumptions']['web_grid']==[3,2]
    data['fixed_assumptions']['web_grid']=[3,2]
    with pytest.raises(ValueError,match='premissas'):import_project(data)


@pytest.mark.parametrize('db,dh,edge,ftb', [(12.7,14.2875,19,53),(15.875,17.4625,22,85),
    (19.05,20.6375,25,125),(22.225,23.8125,28,173),(25.4,28.575,32,227),
    (28.575,31.75,38,286),(31.75,34.925,41,363),(34.925,38.1,43.65625,433),(38.1,41.275,47.625,527)])
def test_inch_size_propagates_to_steel_and_service_checks(db,dh,edge,ftb):
    c=example(db=db,hole_diameter=dh-.2,no_slip_required=True,slip_action_basis='normal_uls_70',slip_surface_class='A')
    r=evaluate(c)
    assert r['geometry']['dn']==pytest.approx(dh+2.)
    assert r['bolts']['Ab_mm2']==pytest.approx(math.pi*db**2/4)
    row=next(q for q in r['geometry']['detailing_checks'] if q['id']=='flange_member_end_emin')
    assert row['limit']==edge
    assert r['slip']['minimum_pretension_N']==ftb*1000


def test_figure_footer_covers_service_failure_no_load_and_all_views():
    from lro.w_splice_nmv_drawing import maximum_index
    c=example(no_slip_required=True,slip_action_basis='rare_service',slip_surface_class='A',slip_service_V=1e7)
    r=evaluate(c)
    assert maximum_index(r)[0]==r['slip']['governing_check']['utilization']
    for view in ('conjunto','corte','alma','mesa'):
        svg=image_bytes(c,fmt='svg',view=view,result=r).decode()
        assert 'Índice máximo de utilização' in svg and 'NÃO ATENDE AO DESLIZAMENTO' in svg
    zero=example(N=0.,M=0.,V=0.)
    assert 'sem índice calculado' in image_bytes(zero,fmt='svg',result=r).decode()
