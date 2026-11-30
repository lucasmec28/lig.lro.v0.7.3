"""Analytical membrane/bending fields, not base resistance acceptance."""
from pathlib import Path
import sys
import numpy as np
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.base_cfe.plate import elastic_stress,thickness_resultants,adaptive_thickness_resultants
from tools.base_cfe.forces import EDGES


def test_biaxial_bending_and_membrane_integrate_per_unit_width():
    t=12.;membrane=np.array([[20.,3.],[3.,-10.]])
    curvature_stress=np.array([[2.,.5],[.5,-1.]])
    def stress(x,y,z):
        out=np.zeros((3,3));out[:2,:2]=membrane+(z-t/2)*curvature_stress
        return out
    r=thickness_resultants(stress,0.,0.,t,order=4)
    np.testing.assert_allclose(r['membrane_N_per_mm'],membrane*t,rtol=1e-13)
    np.testing.assert_allclose(r['moment_Nmm_per_mm'],curvature_stress*t**3/12,rtol=1e-13)
    np.testing.assert_allclose(r['principal_moments_Nmm_per_mm'],np.linalg.eigvalsh(curvature_stress)*t**3/12,rtol=1e-13)


def test_elastic_field_recovers_uniaxial_stress_with_poisson_contraction():
    corners=np.array([[1.,2.,3.],[5.,2.,3.],[2.,8.,3.],[2.,3.,9.]])
    xyz=np.vstack([corners,*[(corners[a]+corners[b])[None,:]/2 for a,b in EDGES]])
    strain=.001;E=200000.;nu=.3
    displacement=xyz@np.diag([strain,-nu*strain,-nu*strain])+[1.,2.,3.]
    s=elastic_stress(xyz,displacement,np.array([.2,.3,.1]),E,nu)
    np.testing.assert_allclose(s,np.diag([200.,0.,0.]),atol=1e-8)


def test_adaptive_thickness_integration_handles_a_noncentral_stress_jump():
    def stress(x,y,z):
        out=np.zeros((3,3));out[0,0]=10. if z<3.7 else -4.
        return out
    result=adaptive_thickness_resultants(stress,0.,0.,12.)
    n=10*3.7-4*(12-3.7)
    m=10*(3.7**2/2-6*3.7)-4*((12**2-3.7**2)/2-6*(12-3.7))
    np.testing.assert_allclose(result['membrane_N_per_mm'][0][0],n,rtol=1e-6)
    np.testing.assert_allclose(result['moment_Nmm_per_mm'][0][0],m,rtol=1e-6)
