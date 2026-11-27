"""Independent statics and stiffness witnesses. No resistance qualification."""
from pathlib import Path
import importlib.util
import math
import sys

import numpy as np
import pytest

PATH=Path(__file__).resolve().parents[1]/'w_splice_overlay/lro/w_splice_distribution.py'
spec=importlib.util.spec_from_file_location('w_splice_distribution_tested',PATH)
module=importlib.util.module_from_spec(spec)
sys.modules[spec.name]=module
spec.loader.exec_module(module)
Cover=module.Cover


def test_eccentric_group_independent_hand_values():
    # 2x3 grid; J=4*60²+6*40²=24000. Force (12,18) kN; C=2.4 kNm.
    r=module.bolt_group([(x,y) for x in (-40,40) for y in (-60,0,60)],Fx=12000,Fy=18000,moment=2400000)
    assert r['J']==24000
    assert [(b['qx'],b['qy']) for b in r['bolts']]==[(8000,-1000),(2000,-1000),(-4000,-1000),(8000,7000),(2000,7000),(-4000,7000)]
    assert max(abs(x) for x in r['residual'].values())<1e-9


def test_group_translation_rotation_and_reversal():
    points=[(-30,-50),(40,-45),(25,70),(-15,60)]
    a=module.bolt_group(points,Fx=20000,Fy=-30000,moment=7000000)
    t=.37;co=math.cos(t);si=math.sin(t)
    rotate=lambda x,y:(co*x-si*y,si*x+co*y)
    fx,fy=rotate(20000,-30000)
    points2=[(rotate(x,y)[0]+910,rotate(x,y)[1]-308) for x,y in points]
    b=module.bolt_group(points2,Fx=fx,Fy=fy,moment=7000000)
    rev=module.bolt_group(points,Fx=-20000,Fy=30000,moment=-7000000)
    for p,q,s in zip(a['bolts'],b['bolts'],rev['bolts']):
        assert (q['qx'],q['qy'])==pytest.approx(rotate(p['qx'],p['qy']))
        assert (s['qx'],s['qy'])==pytest.approx((-p['qx'],-p['qy']))
    assert max(abs(x) for x in b['residual'].values())<1e-7


def test_parallel_covers_hand_witness():
    covers=[Cover('outer',200,10,0),Cover('minus',100,10,-60),Cover('plus',100,10,60)]
    r=module.flange_covers(covers,axial=40000,shear=15000,moment=4660000,half_length=150)
    # A=4000, I=46.6e6/3. Gradient C/I=.3 MPa/mm.
    # Io=25e6/3. Shear shares .8/.1/.1, NOT area .5/.25/.25.
    p=r['pieces']
    assert [x['N'] for x in p]==pytest.approx([20000,28000,-8000])
    assert [x['V'] for x in p]==pytest.approx([12000,1500,1500])
    assert [x['moment_mid'] for x in p]==pytest.approx([2000000,250000,250000])
    assert max(abs(x) for x in r['residual'].values())<1e-7


def independent_frame(covers,L,F,Q,C):
    # Full 6x6 Euler-Bernoulli element and rigid-offset transformation.
    # Derivation uses the stiffness equations, not the production partition.
    K=np.zeros((6,6));data=[];E=200000.
    zc=sum(c.area*c.z for c in covers)/sum(c.area for c in covers)
    for c in covers:
        a=E*c.area/L;b=12*E*c.own_inertia/L**3
        d=6*E*c.own_inertia/L**2;e=4*E*c.own_inertia/L;f=2*E*c.own_inertia/L
        k=np.array([[a,0,0,-a,0,0],[0,b,d,0,-b,d],[0,d,e,0,-d,f],[-a,0,0,a,0,0],[0,-b,-d,0,b,-d],[0,d,f,0,-d,e]])
        T=np.eye(6);T[0,2]=T[3,5]=-(c.z-zc)
        K+=T.T@k@T;data.append((k,T))
    u=np.zeros(6);u[3:]=np.linalg.solve(K[3:,3:],np.array([F,Q,C-Q*L/2]))
    return [k@T@u for k,T in data]


@pytest.mark.parametrize('F,Q,C',[(40000,15000,4660000),(-60000,-10000,-3600000),(0,18000,0),(0,0,5000000),(-60000,0,0)])
@pytest.mark.parametrize('covers',[[Cover('outer',200,10,0)],[Cover('outer',200,10,0),Cover('minus',100,10,-60),Cover('plus',100,10,60)]])
def test_against_independent_full_stiffness_matrix(F,Q,C,covers):
    e=155.;r=module.flange_covers(covers,axial=F,shear=Q,moment=C,half_length=e)
    expected=independent_frame(covers,2*e,F,Q,C)
    for p,forces in zip(r['pieces'],expected):
        actual=[p['ends'][0][k] for k in ('Fx','Fy','moment')]+[p['ends'][1][k] for k in ('Fx','Fy','moment')]
        assert actual==pytest.approx(forces,abs=1e-7)


def test_five_signed_actions_and_no_strength_claim():
    r=module.flange_actions(N=-600000,M_strong=120e6,M_weak=-20e6,V_web=100000,V_flange=-30000,h0=300)
    assert r['top']==dict(N=-700000,moment=-10e6,shear=-15000)
    assert r['bottom']==dict(N=100000,moment=-10e6,shear=-15000)
    assert r['web_shear']==100000
    assert all(v==0 for v in r['residual'].values())
    p=module.flange_covers([Cover('only',200,10,0)],axial=0,shear=0,moment=1,half_length=100)
    assert p['resistance_evaluated'] is False
    assert 'status' not in p


@pytest.mark.parametrize('invalid',[float('nan'),float('inf'),True,'3'])
def test_invalid_numbers_never_become_zero(invalid):
    with pytest.raises(ValueError):module.bolt_group([(0,0),(1,1)],Fx=invalid,Fy=0,moment=0)
    with pytest.raises(ValueError):Cover('bad',invalid,10,0)
