"""Numerical safeguards for the development continuum adapter.

These tests do not qualify connection resistance or replace experimental and
mesh-convergence comparisons. No synthetic input is a project default.
"""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.base_cfe.deck import section_loads
from tools.base_cfe.deck import write as write_deck
from tools.base_cfe import run


def test_zero_actions_do_not_launch_a_contact_solver_or_generate_design_results(tmp_path,monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError('No external solver should run without actions')
    monkeypatch.setattr(run.subprocess,'run',forbidden)
    model={'input':{'base':{'connection':{'N':0.,'M':0.,'V':0.}}}}
    with pytest.raises(ValueError,match='N/M/V nulos'):
        run.solve(model,tmp_path,tmp_path/'unused_ccx')
    assert not (tmp_path/'solver_result.json').exists()


def section_model(n,m,v,half=False):
    d,bf,tw,tf,h=300.,200.,10.,15.,1500.
    z=25.+h
    boxes=[(-d/2,-d/2+tf,-bf/2,bf/2),
           (d/2-tf,d/2,-bf/2,bf/2),(-d/2+tf,d/2-tf,-tw/2,tw/2)]
    nodes={};faces=[]
    for x0,x1,y0,y1 in boxes:
        if half:y0=0.
        corners=[np.array(p) for p in ((x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z))]
        for a,b,c in ((0,1,2),(0,2,3)):
            pts=[corners[i] for i in (a,b,c)]
            pts.extend([(pts[0]+pts[1])/2,(pts[1]+pts[2])/2,(pts[2]+pts[0])/2])
            face=[]
            for pt in pts:
                tag=len(nodes)+1;nodes[tag]=pt.tolist();face.append(tag)
            faces.append(face)
    return {'nodes':nodes,'elements':{},'faces':{'COLUMN_TOP':faces},'symmetry_y':half,
            'input':{'base':{'connection':{'column':{'d':d,'bf':bf,'tw':tw,'tf':tf},
                                          'N':n,'M':m,'V':v,'tp':25.}}}}


@pytest.mark.parametrize('n,m,v',[(50000.,0.,0.),(-40000.,0.,0.),
                                (50000.,1e7,2500.),(-10000.,-1e7,-2500.)])
def test_consistent_surface_loading_preserves_input_resultants(n,m,v):
    model=section_model(n,m,v)
    forces,_=section_loads(model)
    # Sum from application points, without reusing the deck's section constants.
    fx=sum(f[0] for f in forces.values());fz=sum(f[2] for f in forces.values())
    my=sum((model['nodes'][i][2]-25.)*f[0]-model['nodes'][i][0]*f[2] for i,f in forces.items())
    assert (fx,fz,my)==pytest.approx((v,-n,m),abs=1e-8)


def test_half_model_is_loaded_by_traction_not_full_force_on_half_area():
    full=section_loads(section_model(60000.,2e7,3000.))[1]
    half=section_loads(section_model(60000.,2e7,3000.,half=True))[1]
    assert half['loaded_area']==pytest.approx(full['loaded_area']/2)
    assert half['force']==pytest.approx(np.array(full['force'])/2)
    assert half['moment_at_plate_top'][1]==pytest.approx(full['moment_at_plate_top'][1]/2)


def test_incomplete_loaded_section_cannot_silently_change_applied_load():
    model=section_model(60000.,2e7,3000.)
    model['faces']['COLUMN_TOP'].pop()
    with pytest.raises(ValueError,match='superfície carregada'):section_loads(model)


def test_stale_outputs_cannot_qualify_a_failed_solver(tmp_path,monkeypatch):
    exe=tmp_path/'ccx';exe.write_bytes(b'synthetic test executable')
    for ext in ('dat','frd','sta'):(tmp_path/('base.'+ext)).write_text('old completed output'*20)
    (tmp_path/'solver_result.json').write_text('{"completed":true}')
    (tmp_path/'diagnostics.json').write_text('{"numerically_equilibrated":true}')
    (tmp_path/'interface_forces.json').write_text('{"force_recovery_checked":true}')
    def write(_model,d,**kwargs):
        (Path(d)/'base.inp').write_text('synthetic input')
        return {'force':[0.,0.,0.]}
    def fake_run(args,**kwargs):
        if args[-1]=='-v':return SimpleNamespace(returncode=201,stdout='Version 2.24')
        kwargs['stdout'].write('*ERROR simulated numerical failure\n')
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(run,'write',write)
    monkeypatch.setattr(run.subprocess,'run',fake_run)
    with pytest.raises(RuntimeError,match='incompleta'):run.solve({},tmp_path,exe)
    assert not (tmp_path/'base.dat').exists()
    assert not (tmp_path/'diagnostics.json').exists()
    assert not (tmp_path/'interface_forces.json').exists()
    report=json.loads((tmp_path/'solver_result.json').read_text())
    assert report['completed'] is False and report['qualified_for_design'] is False


@pytest.mark.parametrize('solver',['ITERATIVE SCALING','ITERATIVE CHOLESKY'])
def test_unvalidated_mortar_solver_cannot_repeat_a_known_failed_configuration(tmp_path,solver):
    with pytest.raises(ValueError,match='SPOOLES com mortar'):
        write_deck({},tmp_path,linear_solver=solver,contact_method='mortar')
