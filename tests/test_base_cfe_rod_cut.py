"""Independent section area, force and moment on a displaced solid shank."""
import math
import numpy as np
import pytest
from tools.base_cfe.rod_cut import RodCut
from tools.base_cfe.forces import EDGES


def prism(curved):
    elements=[]
    angle=2*np.pi/12
    for i in range(12):
        a=np.array([np.cos(i*angle),np.sin(i*angle),0.])
        b=np.array([np.cos((i+1)*angle),np.sin((i+1)*angle),0.])
        h=np.array([0.,0.,2.])
        for four in ([0*h,a,b,h],[a,b,h,a+h],[b,h,a+h,b+h]):
            corners=np.array(four)
            if np.linalg.det(corners[1:]-corners[0])<0:
                corners[[1,2]]=corners[[2,1]]
            nodes=list(corners)
            for j,k in EDGES:
                mid=(corners[j]+corners[k])/2
                if curved and min(np.linalg.norm(corners[v,:2]) for v in (j,k))>.99:
                    mid[:2]/=np.linalg.norm(mid[:2])
                nodes.append(mid)
            elements.append(nodes)
    return np.array(elements)


def test_force_and_moment_on_actual_polygonal_section():
    xyz=prism(False)
    x,y,z=xyz.transpose(2,0,1)
    u=np.stack((.004*z-.012*z*y-.002*z*z/2,
                -.006*z+.012*z*x-.003*z*z/2,(.01+.002*x+.003*y)*z),axis=-1)
    c=np.array([65.,30.,5.])
    cut=RodCut(xyz+c,u,c+[0.,0.,.6],1000.,0.)
    result=cut.integrate(1.,96)
    angle=2*np.pi/12
    area=6*math.sin(angle)
    I=12*math.sin(angle)*(2+math.cos(angle))/24
    assert result['area_mm2']==pytest.approx(area,rel=1e-4)
    np.testing.assert_allclose(result['force_N'],np.array([2.,-3.,10.])*area,rtol=1e-4)
    np.testing.assert_allclose(result['moment_Nmm'],np.array([3.,-2.,12.])*I,rtol=2e-4)


def test_quadratic_surface_area_and_invalid_radius():
    xyz=prism(True)
    u=np.zeros_like(xyz);u[:,:,2]=xyz[:,:,2]*.001
    cut=RodCut(xyz,u,[0.,0.,.6],1000.,0.)
    r=cut.integrate(1.,24)
    # Green's theorem on the twelve identical quadratic boundary curves.
    pts,weights=np.polynomial.legendre.leggauss(4)
    q=(pts+1)/2
    a=np.array([1.,0.]);m=np.array([math.cos(math.pi/12),math.sin(math.pi/12)])
    b=np.array([math.cos(math.pi/6),math.sin(math.pi/6)])
    curve=(1-q)[:,None]*(1-2*q)[:,None]*a+4*(q*(1-q))[:,None]*m+(q*(2*q-1))[:,None]*b
    tangent=(4*q-3)[:,None]*a+(4-8*q)[:,None]*m+(4*q-1)[:,None]*b
    area=3*sum(weights*(curve[:,0]*tangent[:,1]-curve[:,1]*tangent[:,0]))
    assert r['area_mm2']==pytest.approx(area,rel=2e-5)
    np.testing.assert_allclose(r['force_N'],[0.,0.,area],atol=5e-5)
    with pytest.raises(ValueError,match='bracketed'):
        cut.integrate(1.8,12)


def test_current_moment_uses_position_and_displacement_at_each_quadrature_point():
    xyz=prism(True)
    u=np.zeros_like(xyz)
    u[:,:,0]=.15
    u[:,:,2]=.001*xyz[:,:,2]
    cut=RodCut(xyz,u,[0,0,1],200.,0.)
    result=cut.integrate(1.,12,.5,current_origin=[.05,.1,0.])
    expected=np.cross([.1,-.1,1.001],result['force_N'])
    np.testing.assert_allclose(result['moment_at_current_origin_Nmm'],expected,atol=1e-8)


def test_free_cylinder_volume_recovers_the_same_force_and_moment_for_three_weights():
    from tools.base_cfe.rod_transfer import free_span_wrenches

    xyz = prism(True)
    u = np.zeros_like(xyz)
    u[:, :, 0] = 0.15
    u[:, :, 2] = 0.001 * xyz[:, :, 2]
    for order in (3, 5, 7):
        volume, estimates = free_span_wrenches(
            xyz, u, (200.0, 0.0), 0.0, 2.0, np.array([0.05, 0.1, 0.0]), 1.0, order
        )
        assert volume == pytest.approx(2 * np.pi, rel=0.002)
        force = np.array([0.0, 0.0, 0.2 * volume / 2])
        wrench = np.r_[force, np.cross([0.1, -0.1, 0.0], force)]
        for estimate in estimates:
            np.testing.assert_allclose(estimate, wrench, atol=1e-10)
