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
            cuts=throat_cut(xyz,.0001*xyz,(200000.,.3),leg,root,span,outward,receiver,unit_lengths=True)
            for cut in cuts.values():
                for row in cut["unit_lengths"]:
                    assert row["resultant_N_per_mm"] == pytest.approx(leg/np.sqrt(2)*50.)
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


def test_curved_window_uses_true_strains_and_the_entire_plate_depth():
    from test_base_cfe_plane_cuts import cube
    from tools.base_cfe.curved_plate_window import checked_window
    from tools.base_cfe.plane_cuts import SectionField
    xyz=cube()
    xyz[:,:,1]+=.08*xyz[:,:,1]*(1-xyz[:,:,1])
    u=.0001*xyz
    u[:,:,1]+=.001*xyz[:,:,0]*xyz[:,:,2]
    material=(200000.,.3)
    shear=material[0]/(2*(1+material[1]))
    field=SectionField(xyz,u,*material)
    result=checked_window(field,u,material,1,.37,0.,1.,1.)
    assert result['curved_integration']['subdivision_depth']>=3
    for v in result['limits'].values():
        assert v['area_mm2']==pytest.approx(1.)
        np.testing.assert_allclose(v['force_N'],[.0005*shear,50.,.0005*shear],atol=1e-8)
        assert v['Mnt_Nmm_per_mm']==pytest.approx(.001*shear/12)
        assert abs(v['Mnn_Nmm_per_mm'])<1e-8


def test_global_comparison_requires_matching_area_and_physical_fixture():
    from copy import deepcopy
    from tools.base_cfe.global_weld_review import compare
    a=dict(fixture_sha256='washer35-leg6',model_sha256='meshA',mesh_mm=2.,nodes=100,
           convergence_percent=5.,plate_cuts={},neighboring_cuts={},
           throats={'w':{s:dict(mean_MPa=19.,area_mm2=212.) for s in ('minus','plus')}})
    b=deepcopy(a)
    b.update(model_sha256='meshB',mesh_mm=1.5,nodes=150)
    b['throats']['w']['plus']['mean_MPa']=20.
    assert compare(a,b)['throats']['w/mean_MPa']['plus']['percent']==pytest.approx(5.)
    with pytest.raises(ValueError,match='same global welded fixture'):
        compare(a,dict(b,fixture_sha256='washer40-leg6'))
    b['throats']['w']['minus']['area_mm2']=169.
    with pytest.raises(ValueError,match='throat areas'):
        compare(a,b)


def test_washer_gap_at_the_rib_end_and_diagonal():
    c = SimpleNamespace(anchor_coordinates=[(24.,7.)],anchor_washer_side=4.)
    r = SimpleNamespace(x=0.,y=0.,ux=1.,uy=0.,length=20.,thickness=4.)
    # Beyond the end by 2 and outside the toe by 1 after deducting washer half-side.
    assert washer_gap(c,r,2.) == pytest.approx(np.sqrt(5))
    c.anchor_coordinates = [(22.,0.)]
    assert washer_gap(c,r,2.) == pytest.approx(0.)


def test_fixed_weld_target_accepts_only_finer_section_bands():
    from tools.base_cfe.global_weld_review import compare
    base = dict(fixture_sha256='case',model_sha256='C',mesh_mm=1.2,nodes=100,
                convergence_percent=5.,plate_cuts={},neighboring_cuts={},throats={})
    band = dict(target_mm=.85,plate_depth_mm=1.,shank_half_depth_mm=.5,growth=.45)
    fine = dict(base, model_sha256='D',nodes=120,section_refinement=band)
    assert 'plate_cuts' in compare(base,fine)
    for modified in (dict(target_mm=.9),dict(plate_depth_mm=2.,target_mm=.65)):
        with pytest.raises(ValueError):
            compare(fine,dict(fine,model_sha256='E',nodes=150,section_refinement=band|modified))


def test_lateral_cjp_unit_lengths_preserve_a_uniform_traction():
    from tools.base_cfe.lateral_cjp import section
    from tools.base_cfe.plane_cuts import SectionField
    corners=[]
    for order in itertools.permutations(range(3)):
        v=np.vstack([np.zeros(3),np.cumsum(np.eye(3)[list(order)],axis=0)])
        if np.linalg.det(v[1:]-v[0])<0:
            v[[1,2]]=v[[2,1]]
        corners.append(4*v)
    xyz=np.array([np.vstack([v,[(v[a]+v[b])/2 for a,b in EDGES]]) for v in corners])
    field=SectionField(xyz,.0001*xyz,200000.,.3)
    for face in ('minus','plus'):
        out=section(field,face,2.,2.,.5,2.5,2.)
        assert out['area_mm2']==pytest.approx(5.)
        assert out['force_N']==pytest.approx([0.,250.,0.])
        assert len(out['unit_lengths'])==3
        for row in out['unit_lengths']:
            assert row['normal_N_per_mm']==pytest.approx(100.)
            assert row['shear_N_per_mm']==pytest.approx(0.,abs=1e-12)


def test_individual_plate_ligaments_use_real_fabrication_diameter_and_parent_stress():
    from test_base_cfe_plane_cuts import cube
    from tools.base_cfe.plate_strength_field import curved_tensor_cut, net_ligaments
    from tools.base_cfe.plane_cuts import SectionField
    assert list(net_ligaments(1, 30., -30., 30., [(0.,30.)], 11.)) == [(-30.,-11.),(11.,30.)]
    # Overlapping projections are merged, and tangent holes remove zero width.
    assert list(net_ligaments(1, 0., -10., 10., [(-2.,0.),(1.,0.),(9.,3.)], 3.)) == [(-10.,-5.),(4.,10.)]
    xyz = cube()
    xyz[:,:,1] += .08*xyz[:,:,1]*(1-xyz[:,:,1])
    u = np.zeros_like(xyz)
    field = SectionField(xyz,u,2.,0.)
    field.stress = np.zeros((len(xyz),4,3,3))
    field.stress[:,:,0,0] = 10 + 4*xyz[:,:4,2]
    field.stress[:,:,1,1] = -3
    field.stress[:,:,0,1] = field.stress[:,:,1,0] = 2
    result, integration = curved_tensor_cut(field,u,(2.,0.),1,.37,.11,.91,1.)
    assert integration['depth'] >= 3
    for tr in result.values():
        for side,expected in [('bottom',10.),('top',14.)]:
            face=tr['faces'][side]
            np.testing.assert_allclose([face['sigma_x_MPa'],face['sigma_y_MPa'],face['tau_xy_MPa']], [expected,-3.,2.], atol=1e-9)
