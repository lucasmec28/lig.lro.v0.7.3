from copy import deepcopy

import numpy as np
import pytest

from tools.base_cfe.rib_actions import mirror
from tools.base_cfe.rib_weld_lines import fillet_group, line_demands,load_packaged_weld_solver
from tools.base_cfe.section_review import compare


def test_fillet_lines_independent_force_couple_and_effective_length():
    load_packaged_weld_solver()
    lines=[([0,-5,0],[40,-5,0]),([0,5,0],[40,5,0])]
    force=[0,0,8000]
    # Fz / (2*40) = 100 N/mm. Mx adds +/- 50 N/mm on the two separated lines.
    a=fillet_group(lines,force,[20000,0,0],[20,0,0],6.)
    assert a['peak_line_N_per_mm']==pytest.approx(150.)
    assert a['peak_stress_MPa']==pytest.approx(150*np.sqrt(2)/6.)
    unit=fillet_group(lines,force,[20000,0,0],[20,0,0])
    assert unit['peak_line_N_per_mm']==pytest.approx(150.)
    assert unit['peak_stress_MPa'] is None
    shifted=fillet_group(lines,force,[20000,-160000,0],[0,0,0])
    assert shifted['peak_line_N_per_mm']==pytest.approx(150.)


def test_mirrored_free_body_transforms_couples_as_axial_vectors():
    f=np.array([1.,2.,3.])
    r=np.array([2.,-1.,3.])
    scale=np.array([1.,-1.,1.])
    w=mirror(np.r_[f,np.cross(r,f)])
    assert w[:3]==pytest.approx(f*scale)
    assert w[3:]==pytest.approx(np.cross(r*scale,f*scale))


def test_coplanar_interface_reports_its_wrench_at_the_face():
    model={'input':{'base':{'connection':{'tp':25.,'column':{'d':80.,'tf':10.,'bf':60.},
        'flange_stiffener_t':12.5,'flange_stiffener_height':40.}},'local':{'plate_width':140.}}}
    w=[0.,0.,100.,0.,0.,0.]
    actions={'NM2':{'plate':{'direct':w,'equilibrated':w},'column':{'direct':w,'equilibrated':w}}}
    load_packaged_weld_solver()
    result=line_demands(model,actions,{'NM_plate':{'effective_length_mm':32.,'leg_mm':6.}})['NM2']
    model['input']['base']['connection']['rib_fillet_leg'] = 8.
    saved = line_demands(model,actions)['NM2']
    method = saved['plate']['methods']['equilibrated']
    assert method['peak_stress_MPa'] == pytest.approx(method['peak_line_N_per_mm']*np.sqrt(2)/8)
    assert 'methods' not in saved['column']
    assert result['plate']['effective_length_mm']==32.
    assert result['column']['joint']=='coplanar'
    assert result['column']['actions_about_joint']['direct']['moment_Nmm']==pytest.approx([-3000.,-3500.,0.])
    with pytest.raises(ValueError,match='outside'):
        line_demands(model,actions,{'NM_plate':{'effective_length_mm':41.}})
    with pytest.raises(ValueError,match='coplanar'):
        line_demands(model,actions,{'NM_column':{'leg_mm':6.}})


def test_local_and_far_comparisons_check_which_parameter_changed():
    cut=dict(origin_mm=[0,0,0],normal_axis=0,width_mm=4.,
             limits={side:dict(Mnn_Nmm_per_mm=6.,Mnt_Nmm_per_mm=4.) for side in ('minus','plus')})
    a=dict(mesh_factor=1.,nodes=10,model_sha256='a',fixture_sha256='same',convergence_percent=5.,
           plate_cuts={'s':cut},local_mesh_control=dict(target_mm=3.,far_scale=1.))
    b=deepcopy(a); b.update(nodes=14,model_sha256='b');b['local_mesh_control']['target_mm']=2.
    c=deepcopy(b); c.update(nodes=12,model_sha256='c');c['local_mesh_control']['far_scale']=1.5
    assert compare(a,b,mode='local')['all_plate_strip_moments_within_tolerance']
    assert compare(b,c,mode='far')['all_plate_strip_moments_within_tolerance']
    for x,y,mode in [(a,c,'far'),(b,c,'local'),(a,b,'global')]:
        with pytest.raises(ValueError):
            compare(x,y,mode=mode)


def test_rib_actions_use_outward_normals_and_only_matching_physical_faces():
    from itertools import permutations
    from tools.base_cfe.forces import EDGES
    from tools.base_cfe.rib_actions import rib_actions
    points,ids,elements,stresses={}, {}, {}, {}
    groups={key:[] for key in ('NM2','PLATE','WEB','FLANGE1','FLANGE2')}
    def node(x):
        key=tuple(x)
        if key not in ids:
            ids[key]=len(ids)+1
            points[str(ids[key])]=list(key)
        return ids[key]
    for group,start in [('NM2',(0.,0.,0.)),('PLATE',(0.,0.,-1.)),('FLANGE1',(-1.,0.,0.))]:
        for perm in permutations(range(3)):
            verts=np.vstack([np.zeros(3),np.eye(3)[list(perm)].cumsum(axis=0)])+start
            if np.linalg.det(verts[1:]-verts[0])<0:
                verts[[1,2]]=verts[[2,1]]
            coords=[*verts,*[(verts[a]+verts[b])/2 for a,b in EDGES]]
            eid=len(elements)+1
            elements[str(eid)]=[node(x) for x in coords]
            groups[group].append(eid)
            stresses[eid]=np.tile([5.,0.,-8.,0.,3.,0.],(4,1))
    model=dict(nodes=points,elements=elements,sets=groups,symmetry_y=False,
               input=dict(local=dict(steel_E=100.,steel_nu=0.),base=dict(connection=dict(tp=0.))))
    u={int(n):np.array([.05*x+.06*z,0.,-.08*z]) for n,(x,y,z) in points.items()}
    action=rib_actions(model,stresses,u)['NM2']
    for k,force,centroid in [('plate',[-3,0,8],[.5,.5,0]),('column',[-5,0,-3],[0,.5,.5])]:
        assert action[k]['direct']==pytest.approx(np.r_[force,np.cross(centroid,force)])


def test_weld_solid_transfers_through_both_legs_and_releases_rib_bearing():
    pytest.importorskip('gmsh')
    from tools.base_cfe.rib_weld_submodel import mesh
    from tools.base_cfe.deck import TET_FACES
    nodes, elements, groups, bearing = mesh(1, 8., 3., 5., 9., 6., 2., 2.)
    connected = {name:{n for e in ids for n in elements[e]} for name,ids in groups.items()}
    shared = connected['rib'] & connected['plate']
    assert shared and all(abs(nodes[n][1]-3)<1e-8 and abs(nodes[n][2]-5)<1e-8 for n in shared)
    assert any(nodes[n][1]>3.1 for n in connected['fillet'] & connected['plate'])
    assert any(nodes[n][2]>5.1 for n in connected['fillet'] & connected['rib'])
    for facets in bearing.values():
        area = 0.
        for eid, face in facets:
            xyz = np.array([nodes[elements[eid][i]] for i in TET_FACES[face-1]])
            area += np.linalg.norm(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]))/2
        assert area == pytest.approx(24.)
