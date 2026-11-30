"""Analytical integrated N/V/M/T field checks."""
import math
import numpy as np
from tools.base_cfe.sections import circular_section


def test_shifted_circular_section_recovers_axial_shear_bending_and_torsion():
    x0,y0,z0=65.,30.,6.25;r=8.5
    def stress(x,y,z):
        x-=x0;y-=y0
        out=np.zeros((3,3))
        out[2,2]=10.+2.*x+3.*y
        out[0,2]=4.-5.*y;out[1,2]=-6.+5.*x
        out[2,0]=out[0,2];out[2,1]=out[1,2]
        return out
    s=circular_section(stress,[x0,y0,z0],r,radial_order=4,angular_order=16)
    area=math.pi*r*r;i=math.pi*r**4/4
    np.testing.assert_allclose(s['force_N'],np.array([4.,-6.,10.])*area,rtol=1e-12)
    np.testing.assert_allclose(s['moment_Nmm'],np.array([3.,-2.,10.])*i,rtol=1e-12)
    assert abs(s['area_mm2']-area)<1e-10
