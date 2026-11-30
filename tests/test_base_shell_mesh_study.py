"""Numerical assembly equivalence and like-for-like mesh comparison guards."""
from copy import deepcopy
import hashlib
import json

import numpy as np
import pytest
pytest.importorskip('Pynite')

from tools.base_shell.kernel import ShellSystem,assemble_terms
from tools.base_shell.mesh_study import compare_runs,component_change,invariant_inputs


def test_sparse_assembly_matches_independent_overlapping_dense_sum():
    # Different block sizes, shared DOFs, asymmetric coupling and exact zeros.
    # Tiny coefficients must survive; this is not a drop-tolerance optimization.
    terms=[(np.array([3,0]),np.array([[2.,1e-30],[-4.,0.]])),
           (np.array([0,1,3]),np.array([[5.,2.,3.],[4.,0.,6.],[7.,8.,9.]])),
           (np.array([4]),np.array([[1e-30]]))]
    exact=np.zeros((5,5))
    for dofs,block in terms:
        for i,a in enumerate(dofs):
            for j,b in enumerate(dofs):exact[a,b]+=block[i,j]
    actual=assemble_terms(iter(terms),5)
    np.testing.assert_array_equal(actual.toarray(),exact)
    assert actual[4,4]==1e-30
    assert not np.any(actual.data==0)
    assert assemble_terms([],5).shape==(5,5)
    with pytest.raises(ValueError,match='size mismatch'):
        assemble_terms([(np.array([0,1]),np.ones((3,3)))],5)


def test_mesh_signature_preserves_physics_and_contact_parameters():
    original={'mesh_size_mm':6.,'foundation':{'nodes':100,'first_node':200,'elements':80,
                'mesh_size_mm':20.,'contact_penalty_factor':1000.},
              'fixture':{'local':{'steel_E':200000.}},'friction_coefficient':.45,
              'load_increments':4,'tangent_penalty_ratio':.001,
              'bearing_patches':[{'sampled_area_mm2':300.}],'versions':{'numpy':'2.4'}}
    before=deepcopy(original);refined=deepcopy(original)
    refined['foundation'].update(nodes=200,elements=160,mesh_size_mm=10.)
    refined['bearing_patches']=[{'sampled_area_mm2':301.}]
    refined['versions']['numpy']='2.5'
    assert invariant_inputs(original)==invariant_inputs(refined)
    assert original==before
    for key,value in [('friction_coefficient',.4),('load_increments',8),('tangent_penalty_ratio',1.)]:
        changed=deepcopy(refined);changed[key]=value
        assert invariant_inputs(original)!=invariant_inputs(changed)
    refined['fixture']['local']['steel_E']=210000.
    assert invariant_inputs(original)!=invariant_inputs(refined)


def test_signed_change_does_not_hide_reversal_or_invent_zero_denominator():
    result=component_change([-10.,0.,10.],[-8.,5.,-5.])
    assert result['absolute_change']==[2.,5.,-15.]
    assert result['relative_change_percent']==[20.,None,-150.]
    with pytest.raises(ValueError):component_change([1.],[float('nan')])


def completed_membrane_patch(directory,nx):
    """Two different meshes of an exact uniform membrane field, N=4000 N."""
    directory.mkdir();s=ShellSystem(200000.,0.)
    for y in (-10.,10.):
        for x in np.linspace(-50.,50.,nx+1):s.node((x,y,1.))
    for i in range(nx):s.quad([i,i+1,nx+2+i,nx+1+i],2.,'PLATE')
    u=np.zeros((len(s.nodes),6));u[:,0]=np.array(s.nodes)[:,0]*.0005
    meta={'fixture':{'local':{'plate_length':100.,'steel_E':s.E,'steel_nu':s.nu},
                     'base':{'connection':{'tp':2.}}},
          'mesh_size_mm':100./nx,'bearing_patches':[],'meshed_bed_area_mm2':2000.,
          'versions':{'fixture':'analytical_membrane'},'reference_actions':{'N_N':4000.}}
    model={'nodes':[p.tolist() for p in s.nodes],'elements':s.elements,'input':meta}
    (directory/'model.json').write_text(json.dumps(model))
    np.savez(directory/'fields.npz',displacements=u)
    result={'completed':True,'numerical_equilibrium_checked':True,
            'model_sha256':hashlib.sha256((directory/'model.json').read_bytes()).hexdigest(),
            'fields_sha256':hashlib.sha256((directory/'fields.npz').read_bytes()).hexdigest(),
            'anchors':{},'nodes':len(s.nodes),'elements':len(s.elements),
            'bed':{'compression_N':0.},'physical_balance_residual':[0.]*6,'wall_seconds':0.}
    (directory/'result.json').write_text(json.dumps(result))


def test_completed_meshes_compare_exact_section_and_reject_changed_loads(tmp_path):
    a=tmp_path/'coarse';b=tmp_path/'fine'
    completed_membrane_patch(a,2);completed_membrane_patch(b,4)
    report=compare_runs([a,b],[0.,17.])
    assert report['accepted_mesh'] is None and not report['qualified_for_design']
    for run in report['runs']:
        assert run['field_integrity_checked']
        for section in run['sections']:
            assert section['force_N']==pytest.approx([4000.,0.,0.],abs=1e-8)
            assert section['moment_Nmm']==pytest.approx([0.,0.,0.],abs=1e-8)
    change=report['runs'][1]['change_from_previous']['sections'][1]['force_N']['absolute_change']
    assert change==pytest.approx([0.]*3,abs=1e-8)
    model=json.loads((b/'model.json').read_text());model['input']['reference_actions']['N_N']=5000.
    (b/'model.json').write_text(json.dumps(model))
    result=json.loads((b/'result.json').read_text())
    result['model_sha256']=hashlib.sha256((b/'model.json').read_bytes()).hexdigest()
    (b/'result.json').write_text(json.dumps(result))
    with pytest.raises(ValueError,match='inputs differ'):compare_runs([a,b],[17.])


def test_mesh_comparison_rejects_incomplete_and_replaced_fields(tmp_path):
    a=tmp_path/'coarse';b=tmp_path/'fine'
    completed_membrane_patch(a,2);completed_membrane_patch(b,4)
    result=json.loads((b/'result.json').read_text());result['completed']=False
    (b/'result.json').write_text(json.dumps(result))
    with pytest.raises(ValueError,match='did not complete'):compare_runs([a,b],[17.])
    result['completed']=True;(b/'result.json').write_text(json.dumps(result))
    np.savez(b/'fields.npz',displacements=np.zeros((10,6)))
    with pytest.raises(ValueError,match='displacement field mismatch'):compare_runs([a,b],[17.])


def test_hex_initial_field_preserves_affine_displacements_and_rejects_voids():
    from tools.base_shell.initial_field import interpolate_hex_nodes
    from tools.base_shell.foundation import SIGNS
    points=(SIGNS+1)*np.array([20.,30.,10.])/2
    gradient=np.array([[.001,.002,.003],[-.004,.005,.006],[.007,-.008,.009]])
    shift=np.array([1.,-2.,3.]);values=points@gradient.T+shift
    targets=np.array([[0.,0.,0.],[20.,30.,10.],[7.,12.,4.],[20.,10.,5.]])
    actual=interpolate_hex_nodes(points,values,targets)
    assert actual==pytest.approx(targets@gradient.T+shift,abs=1e-12)
    with pytest.raises(ValueError,match='extrapolate'):
        interpolate_hex_nodes(points,values,[[20.1,0.,0.]])
    with pytest.raises(ValueError,match='complete Hex8'):
        interpolate_hex_nodes(points[:-1],values[:-1],[[7.,12.,4.]])


def test_restart_and_comparison_cannot_overwrite_their_source(tmp_path,monkeypatch):
    from tools.base_shell import diagnostic,mesh_study
    source=tmp_path/'source';source.mkdir()
    marker=source/'model.json';marker.write_text('preserve this completed model')
    monkeypatch.setattr('sys.argv',['diagnostic','--case','stiffened_nmv','--mesh-size','6',
                                   '--output-dir',str(source),'--initial-run',str(source)])
    with pytest.raises(ValueError,match='source and output directory must differ'):diagnostic.main()
    assert marker.read_text()=='preserve this completed model'
    monkeypatch.setattr('sys.argv',['mesh_study','--runs',str(source),str(source),
                                   '--cuts-x','45','--output',str(marker)])
    with pytest.raises(ValueError,match='must not replace'):mesh_study.main()
    assert marker.read_text()=='preserve this completed model'
