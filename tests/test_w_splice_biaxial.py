"""Physical-group and serialization tests, separate from strength qualification."""
from copy import deepcopy
from dataclasses import replace
import json
import math
from pathlib import Path
import sys
import tempfile
import zipfile

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXTRACT = tempfile.TemporaryDirectory(prefix='test_ws_biaxial_')
for name in ('codigo_lro.zip', 'dg39_candidate.zip'):
    with zipfile.ZipFile(ROOT/name) as z:
        z.extractall(EXTRACT.name)
sys.path.insert(0, EXTRACT.name)
import lro
lro.__path__.insert(0, str(Path(EXTRACT.name)/'lro'))
lro.__path__.insert(0, str(ROOT/'w_splice_overlay/lro'))
from lro.models import profiles
from lro.w_splice_biaxial import WBiaxial, action_cases, distributed_project, import_project, input_digest
from lro.w_splice_conventional import WConventional
from lro.w_splice import WSplice
from lro.w_splice_biaxial_checks import evaluate, bearing


def example(**kw):
    return replace(WBiaxial(profiles()['W 310 x 97,0 (H)']), **kw)


@pytest.mark.parametrize('inner', [True, False])
def test_physical_bolt_planes_and_whole_cover_equilibrium(inner):
    c=example(include_inner_flange_plates=inner, flange_bolt_gauge=170.,
              N=-40000., M=4e6, M_weak=-7e6, V=15000., V_flange=18000.)
    result=distributed_project(c)
    assert result['resistance_evaluated'] is False
    for case in result['cases']:
        for flange in case['flanges'].values():
            for piece in flange['distribution']['pieces']:
                assert max(abs(v) for v in piece['residual_complete_cover'].values()) < 1e-7
                for group in piece['groups']:
                    assert max(abs(v) for v in group['residual'].values()) < 1e-7
            for bolts in flange['member_bolts'].values():
                assert len(bolts)==2*c.flange_rows
                for bolt in bolts:
                    assert len(bolt['planes'])==(2 if inner else 1)
                    assert bolt['qx']+sum(p['qx'] for p in bolt['planes'])==pytest.approx(0,abs=1e-9)
                    assert bolt['qz']+sum(p['qz'] for p in bolt['planes'])==pytest.approx(0,abs=1e-9)
        assert max(abs(v) for v in case['web']['residual_complete_cover'].values()) < 1e-7


def test_unequal_planes_do_not_become_half_complete_bolt():
    r=distributed_project(example(N=0.,M=0.,M_weak=12e6,V=0.,V_flange=20000.))
    bolts=r['cases'][0]['flanges']['top']['member_bolts']['right']
    assert any(not math.isclose(b['planes'][0]['resultant'],b['planes'][1]['resultant']) for b in bolts)
    for b in bolts:
        assert len(b['planes'])==2


def test_midspan_actions_recovered_from_actual_bolt_rows():
    r=distributed_project(example(M_weak=10e6,V_flange=-25000.))
    for flange in r['cases'][0]['flanges'].values():
        for piece in flange['distribution']['pieces']:
            cut=next(v for v in piece['cuts'] if v['x']==0. and not v['after'])
            assert cut['N']==pytest.approx(piece['N'])
            assert cut['V']==pytest.approx(piece['V'])
            assert cut['moment']==pytest.approx(piece['moment_mid'])
            end=piece['cuts'][-1]
            assert max(abs(end[k]) for k in ('N','V','moment'))<1e-7


def test_force_floor_three_components_preserves_both_couples_and_signs():
    c=example(N=-3000.,V=4000.,V_flange=-12000.,M=17e6,M_weak=-8e6)
    actual,minimum=action_cases(c)
    assert math.hypot(minimum['N'],minimum['V_web'],minimum['V_flange'])==pytest.approx(45000.)
    assert minimum['force_scale']==pytest.approx(45000/13000)
    assert minimum['M_strong']==actual['M_strong']==17e6
    assert minimum['M_weak']==actual['M_weak']==-8e6
    assert (actual['N'],actual['V_web'],actual['V_flange'])==(-3000,4000,-12000)
    assert len(action_cases(replace(c,N=0.,V=0.,V_flange=0.)))==1


def test_geometry_drives_centroids_and_cut_field():
    c=example(flange_rows=5,flange_pitch=70.,flange_member_end=45.,gap=12.)
    r=distributed_project(c)
    assert r['cases'][0]['flange_group_half_length']==pytest.approx(6+45+2*70)
    assert r['geometry']['flange_length_mm']==pytest.approx(12+2*(45+4*70+40))
    assert len(r['cases'][0]['flanges']['top']['member_bolts']['right'])==10


def test_json_exact_signed_roundtrip_and_stale_change_digest():
    c=example(M_weak=-13579991.357,V_flange=12459.887654,N=-12345.67891)
    data=json.loads(json.dumps(c.to_dict(),allow_nan=False))
    imported,notices=import_project(data)
    assert imported==c and notices==[]
    assert input_digest(imported)==input_digest(c)
    assert input_digest(replace(c,M_weak=c.M_weak+1))!=input_digest(c)


@pytest.mark.parametrize('key,value',[('M_weak',True),('V_flange',float('nan')),('minimum_M_weak','8')])
def test_bad_signed_values_rejected_before_loading(key,value):
    data=example().to_dict();data['connection'][key]=value
    with pytest.raises(ValueError):import_project(data)


def test_legacy_conventional_migration_does_not_change_known_actions():
    old=WConventional(profiles()['W 310 x 97,0 (H)'],N=-77777.,M=-22e6,V=-33333.)
    c,notices=import_project(old.to_dict())
    assert (c.N,c.M,c.V)==(old.N,old.M,old.V)
    assert c.M_weak==c.V_flange==0
    assert notices


def test_legacy_axial_change_of_load_path_is_explicit():
    old=WSplice(profiles()['W 310 x 97,0 (H)'])
    c,notices=import_project(old.to_dict())
    assert c.N==old.N and c.minimum_action_policy=='pending'
    assert any('modelo mudou' in n for n in notices)
    assert distributed_project(c)['cases'][0]['allocation']['web_shear']==0


def test_reversing_all_actions_reverses_every_physical_vector():
    c=example(N=50000.,M=3e6,M_weak=-2e6,V=12000.,V_flange=-9000.)
    a=distributed_project(c)['cases'][0]
    b=distributed_project(replace(c,N=-c.N,M=-c.M,M_weak=-c.M_weak,V=-c.V,V_flange=-c.V_flange))['cases'][0]
    for pos in ('top','bottom'):
        for pa,pb in zip(a['flanges'][pos]['distribution']['pieces'],b['flanges'][pos]['distribution']['pieces']):
            for ga,gb in zip(pa['groups'],pb['groups']):
                for ba,bb in zip(ga['bolts'],gb['bolts']):
                    assert bb['qx']==pytest.approx(-ba['qx'])
                    assert bb['qy']==pytest.approx(-ba['qy'])


def test_axial_bolt_resistance_hand_value_and_thread_option():
    c=example(N=160000.,M=0.,V=0.)
    r=evaluate(c)
    checks=[v for v in r['checks'] if v['details'].get('mechanism')=='bolt_shear' and v['component']=='top_outer']
    # 80 kN in upper flange; 40 kN outer / 8 bolts on each end = 5 kN/plane.
    assert {v['demand'] for v in checks}=={5000.}
    assert checks[0]['capacity']==pytest.approx(.45*math.pi*20**2/4*830/1.35)
    r2=evaluate(replace(c,threads_excluded_verified=True))
    assert r2['bolt_resistance']['per_plane']/r['bolt_resistance']['per_plane']==pytest.approx(.56/.45)


def test_directional_bearing_without_unsupported_xy_interaction():
    c=example();out=dict(checks=[],issues=[])
    # A 3:4 force points to y=50 at ray length 62.5; subtract physical r=11.
    bearing(out,c,'case','plate',[(0.,0.)],[(3000.,4000.)],(-100.,100.,-50.,50.),10.,400.)
    q=out['checks'][0]
    assert len(out['checks'])==1
    assert q['demand']==5000.
    assert q['details']['clear_distance']==pytest.approx(51.5)
    assert q['capacity']==pytest.approx(min(1.2*51.5*10*400,2.4*20*10*400)/1.35)


def test_mixed_block_pending_is_not_complete_approval_and_failures_are_kept():
    c=example(N=0.,M=0.,M_weak=15e6,V=0.,V_flange=20000.)
    r=evaluate(c)
    assert not r['complete_local_checks']
    assert any(i.get('code')=='FLANGE_MIXED_BLOCK_AND_NET_PENDING' for i in r['pending'])
    overloaded=evaluate(replace(c,M_weak=1500e6))
    assert overloaded['status']=='RESISTANCE_FAIL'
    assert overloaded['summary']['failed_count']>0
    assert not overloaded['complete_local_checks']


def test_display_envelope_preserves_the_entire_governing_row_and_case():
    r=evaluate(example(N=80000.,M=0.,V=0.,M_weak=-5e6,V_flange=5000.,
                       minimum_action_policy='provided_envelope',minimum_reference='Test fixture',
                       minimum_N=-150000.,minimum_M=3e6,minimum_V=-10000.,minimum_M_weak=8e6,minimum_V_flange=-6000.))
    for row in r['result_rows']:
        same=[q for q in r['checks'] if q['component_family']==row['component_family'] and q['mechanism']==row['mechanism']]
        assert row==max(same,key=lambda q:q['utilization'])
        assert row['utilization']==pytest.approx(row['demand']/row['capacity'])


def test_summary_word_has_exactly_two_tables_and_all_five_actions():
    import io
    from docx import Document
    from lro.w_splice_biaxial_report import report_docx
    c=example(M_weak=-11e6,V_flange=12345.)
    doc=Document(io.BytesIO(report_docx(c,summary=True)))
    assert len(doc.tables)==2
    inputs=' '.join(cell.text for row in doc.tables[0].rows for cell in row.cells)
    for phrase in ('eixo forte','eixo fraco','plano da alma','paralelo às mesas','compressão'):
        assert phrase in inputs
    assert 'Pendente' in ' '.join(cell.text for row in doc.tables[1].rows for cell in row.cells)


def test_dynamic_svg_has_current_dimensions_and_no_old_axial_only_claim():
    from lro.w_splice_biaxial_drawing import image_bytes
    c=example(flange_rows=5,flange_pitch=70.,M_weak=-11e6,V_flange=12345.)
    svg=image_bytes(c,fmt='svg').decode()
    assert 'M fraco = -11.000' in svg and 'V mesas = +12.345' in svg
    assert 'L mesas = 730' in svg
    assert 'TRAÇÃO AXIAL' not in svg and 'N &gt; 0' not in svg
