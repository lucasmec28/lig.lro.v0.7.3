import itertools
from types import SimpleNamespace

import numpy as np
import pytest

from tools.base_cfe.forces import EDGES
from tools.base_cfe.global_fillets import washer_gap
from tools.base_cfe.global_weld_review import throat_cut, throats


def test_synthetic_washer_clearance_at_both_rib_families():
    c=SimpleNamespace(anchor_coordinates=[(65,30),(-65,30)],anchor_washer_side=40)
    for r in (SimpleNamespace(x=40,y=0,ux=1,uy=0,length=50,thickness=12.5),
              SimpleNamespace(x=35,y=30,ux=0,uy=1,length=40,thickness=12.5)):
        c.anchor_washer_side=40
        assert washer_gap(c,r,6)==pytest.approx(-2.25)
        c.anchor_washer_side=35
        assert washer_gap(c,r,6)==pytest.approx(.25)


def test_fused_corner_throat_with_uniform_hydrostatic_stress():
    # An enclosing cube extends past the requested throat in both directions.
    # Exact traction and nominal area verify the two clipping dimensions.
    leg=6.
    c=dict(column=dict(d=80.,bf=60.,tf=10.),tp=25.,stiffener_t=12.5,
           stiffener_height=40.,flange_stiffener_t=12.5)
    model={'input':{'base':{'connection':c},'local':{'plate_length':180.,'plate_width':140.}}}
    for name in ('W_NA1_M','W_NA2_P','W_NM2_M','W_NM4_P'):
        for _,root,span,outward,receiver in throats(model,name):
            corners=[]
            for order in itertools.permutations(range(3)):
                verts=np.vstack([np.zeros(3),np.cumsum(np.eye(3)[list(order)],axis=0)])
                if np.linalg.det(verts[1:]-verts[0])<0:
                    verts[[1,2]]=verts[[2,1]]
                corners.append(root + 130*(verts-.5))
            xyz=np.array([np.vstack([v,[(v[a]+v[b])/2 for a,b in EDGES]]) for v in corners])
            cuts=throat_cut(xyz,.0001*xyz,(200000.,.3),leg,root,span,outward,receiver)
            for cut in cuts.values():
                assert cut['area_mm2']==pytest.approx(np.linalg.norm(span)*leg/np.sqrt(2))
                assert cut['mean_MPa']==pytest.approx(50.)
                np.testing.assert_allclose(cut['force_N'],50*cut['area_mm2']*(outward-receiver)/np.sqrt(2),atol=1e-7)


def test_linear_gauss_stress_reconstructed_in_rotated_basis():
    from tools.base_cfe.forces import POINTS
    from tools.base_cfe.global_weld_review import gauss_vertices
    q=np.column_stack([1-POINTS.sum(axis=1),POINTS])
    components=np.arange(24.).reshape(4,6)
    rotation=np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
    reconstructed=gauss_vertices((q@components)[None,:,:],rotation)
    for n,(xx,yy,zz,xy,xz,yz) in enumerate(components):
        np.testing.assert_allclose(reconstructed[0,n],[[yy,-xy,yz],[-xy,xx,-xz],[yz,-xz,zz]],atol=1e-13)
