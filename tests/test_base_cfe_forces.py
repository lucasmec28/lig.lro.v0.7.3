"""Virtual-work and incomplete-output tests for stress-force recovery."""
from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.base_cfe.forces import EDGES,element_forces,read_stresses


def tetrahedron():
    corners=np.array([[2.,-1.,3.],[8.,0.,4.],[3.,5.,4.],[4.,2.,10.]])
    return np.vstack([corners,*[(corners[a]+corners[b])[None,:]/2 for a,b in EDGES]])


def test_integrated_forces_satisfy_independent_virtual_work_and_rigid_modes():
    xyz=tetrahedron();stress=np.array([10.,-4.,7.,2.,3.,-5.])
    tensor=np.array([[10.,2.,3.],[2.,-4.,-5.],[3.,-5.,7.]])
    # Arbitrary affine virtual displacement, including a rigid rotation.
    gradient=np.array([[.01,.03,-.02],[-.01,-.02,.04],[.05,.02,.03]])
    virtual=xyz@gradient.T+[.2,-.3,.4]
    volume=np.linalg.det((xyz[1:4]-xyz[0]).T)/6
    force=element_forces(xyz,np.tile(stress,(4,1)))
    exact=volume*np.sum(tensor*(gradient+gradient.T)/2)
    assert np.sum(force*virtual)==pytest.approx(exact,rel=1e-12)
    assert force.sum(axis=0)==pytest.approx([0.,0.,0.],abs=1e-10)
    assert np.cross(xyz,force).sum(axis=0)==pytest.approx([0.,0.,0.],abs=1e-9)


def test_stress_reader_preserves_order_and_rejects_missing_gauss_point(tmp_path):
    p=tmp_path/'base.dat';header='stresses (elem, integ.pnt.,sxx,syy,szz,sxy,sxz,syz) for set ALL_ELEMENTS and time 1.\n\n'
    rows=[f'42 {i} {i} 2 3 4 5 6\n' for i in range(1,5)]
    p.write_text(header+''.join(rows)+'\n')
    assert read_stresses(p)[42][:,0]==pytest.approx([1,2,3,4])
    p.write_text(header+''.join(rows[:3])+'\n')
    with pytest.raises(ValueError,match='Incomplete'):read_stresses(p)
