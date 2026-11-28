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
lro.__path__.insert(0,str(Path(EXTRACT.name)/'lro'))
lro.__path__.insert(0,str(ROOT/'w_splice_overlay/lro'))
from lro.models import profiles
from lro.w_splice_nmv import WConventional,evaluate,import_project,input_digest
from lro.w_splice_conventional import WConventional as Old,evaluate as old_evaluate
from lro.w_splice_biaxial import WBiaxial
from lro.w_splice import WSplice
from lro.w_splice_nmv_report import report_docx,verification_rows
from lro.w_splice_nmv_drawing import image_bytes


def example(**kw):
    return replace(WConventional(profiles()['W 310 x 97,0 (H)'],minimum_action_policy='actual_actions_engineer_choice',minimum_reference='Caso de teste hipotético'),**kw)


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
    r=evaluate(example(web_rows=3))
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
    assert c.N==123000. and c.minimum_action_policy=='pending' and 'integralmente pelas mesas' in notes[0]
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
    assert 'eixo fraco' not in svg and 'WS-NMV-R01' in svg
    assert '730' in svg # gap + 2*(40+4*70+40)
    for view in ('corte','alma','mesa'):assert image_bytes(c,view=view).startswith(b'\x89PNG')
