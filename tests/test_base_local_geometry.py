"""Local model preparation only; no qualification of base resistance."""
from dataclasses import replace
import json
import pytest
from test_base_external_rows import CASES
from lro.models import Profile
from lro.base_local_geometry import LocalBase,concrete_E_dg1,convergence


def local_case(**changes):
    # Synthetic geometry and explicitly selected elastic properties. These are
    # test inputs, not defaults for the user's project or normative values.
    p=Profile('Synthetic I','Soldado',1.,d=300.,bf=200.,tw=10.,tf=15.,clear=270.,area=8700.)
    b=replace(CASES[0],column=p,tp=25.,db=19.05,grout_t=40.,hef=300.,
              block_h=800.,block_xmin=-500.,block_xmax=500.,
              block_ymin=-400.,block_ymax=400.,anchor_washer_side=50.,
              anchor_washer_t=10.,stiffener_detail='both',stiffener_t=12.5,
              stiffener_height=120.,stiffener_flat=20.,flange_stiffener_t=19.05,
              flange_stiffener_height=120.,flange_stiffener_flat=20.,
              N=250000.,V=12000.,M=75000000.)
    c=LocalBase(b,600.,450.,'mixed',2,230.,140.,2,160.,130.,17.,
                200000.,.3,27000.,.2,33000.,.2,25.,5.)
    return replace(c,**changes)


def test_local_actions_preserve_base_force_and_moment_for_both_signs():
    for n in (-250000.,250000.):
        for v in (-12000.,12000.):
            for m in (-75000000.,75000000.):
                c=local_case();c=replace(c,base=replace(c.base,N=n,V=v,M=m))
                assert c.top_actions['Fz']==-n
                assert c.top_actions['Fx']==v
                assert c.top_actions['My']+c.column_height*v==m


@pytest.mark.parametrize('layout,external,inside,count',[
    ('external',2,2,4),('external',3,2,6),('external',4,2,8),
    ('internal',2,1,2),('internal',2,2,4),('internal',2,3,6),
    ('mixed',2,2,8),('mixed',4,3,14)])
def test_every_physical_anchor_is_explicit(layout,external,inside,count):
    c=local_case(anchor_layout=layout,external_per_row=external,internal_rows=inside)
    assert c.count==count and len(set(c.anchor_coordinates))==count
    assert sum(x for x,y in c.anchor_coordinates)==pytest.approx(0)
    assert sum(y for x,y in c.anchor_coordinates)==pytest.approx(0)


def test_valid_mixed_geometry_and_strict_json_round_trip():
    c=local_case()
    assert c.validate()==[]
    assert LocalBase.from_dict(json.loads(json.dumps(c.to_dict())))==c
    for change in ('extra','missing','type'):
        data=c.to_dict()
        if change=='extra':data['local']['invented_force_split']=.5
        elif change=='missing':del data['local']['concrete_nu']
        else:data['connection_type']='base_plate'
        with pytest.raises(ValueError):LocalBase.from_dict(data)


def test_local_geometry_does_not_expose_type1_resistances_or_assumptions():
    c=local_case()
    for field in ('effective_moment','sigma_rd','anchor_steel_rd','m','n','a','model_type'):
        with pytest.raises(AttributeError):getattr(c,field)
    assert c.L!=c.base.L and c.B!=c.base.B


def test_anchor_length_includes_grout_and_upper_steel_but_not_column_length():
    c=local_case()
    assert c.anchor_bottom_z==-340.
    assert c.washer_top_z==35.
    assert c.rod_length==375.
    assert c.footing_bottom_z==-840.


def test_real_internal_and_external_interferences_identify_bar():
    c=local_case(anchor_layout='external',external_per_row=3,external_pitch=100.)
    assert any('A2' in s and 'nervura' in s for s in c.validate())
    c=local_case(anchor_layout='internal',internal_gauge=20.)
    assert any('pilar' in s for s in c.validate())
    c=local_case(internal_pitch=460.,internal_gauge=140.)
    assert any('sobrepõem' in s for s in c.validate())


@pytest.mark.parametrize('change',[
    {'concrete_nu':.5},{'grout_E':0.},{'rod_pitch_diameter':30.},
    {'external_per_row':True},{'internal_rows':2.5},{'plate_width':float('nan')},
    {'convergence_percent':0.},{'mesh_size':-1.}])
def test_bad_local_inputs_return_errors_without_evaluation(change):
    assert local_case(**change).validate()


@pytest.mark.parametrize('field,value',[
    ('db',22.),('N',float('nan')),('tp',-1.),('block_h',0.),
    ('stiffener_t',float('inf')),('anchor_washer_side',10.)])
def test_bad_base_data_cannot_bypass_local_preparation(field,value):
    c=local_case();c=replace(c,base=replace(c.base,**{field:value}))
    assert c.validate()


def test_concrete_unit_conversion_and_mesh_comparison_are_explicit():
    psi=.006894757293168
    assert concrete_E_dg1(4000*psi)==pytest.approx(57000*4000**.5*psi)
    rows=convergence({'A1':0.,'A2':100.,'Mx':-50.},{'A1':10.,'A2':104.,'Mx':50.})
    values={r['quantity']:r['percent_change'] for r in rows}
    assert values['A1']==100 and values['A2']==pytest.approx(100*4/104)
    assert values['Mx']==200
    assert 'passed' not in rows[0]  # The function does not adopt a tolerance.
    with pytest.raises(ValueError):convergence({}, {})
    with pytest.raises(ValueError):convergence({'A1':1.},{'A2':1.})
