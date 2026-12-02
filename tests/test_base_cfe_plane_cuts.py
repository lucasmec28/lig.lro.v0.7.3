"""Manufactured elastic field with an analytical force and moment on a cut."""
from itertools import permutations

import numpy as np
import pytest

from tools.base_cfe.forces import EDGES
from tools.base_cfe.plane_cuts import SectionField
from tools.base_cfe.section_study import band_comparison


def cube(x0=0.):
    out = []
    for perm in permutations(range(3)):
        unit = np.eye(3)[list(perm)]
        c = np.vstack((np.zeros(3), unit.cumsum(axis=0))) + [x0, 0, 0]
        if np.linalg.det(c[1:] - c[0]) < 0:
            c[[1, 2]] = c[[2, 1]]
        out.append(np.vstack([c, [(c[a]+c[b])/2 for a, b in EDGES]]))
    return np.array(out)


def patch(xyz, factor=1):
    x, y, z = xyz.transpose(2, 0, 1)
    # E=100, nu=0. sigma_xx=100*(1+2z), tau_xz=10 everywhere.
    return factor*np.stack((x*(1+2*z), 0*y, -x*x+.2*x), axis=2)


def test_clipped_force_bending_and_shear_moment():
    xyz = cube()
    field = SectionField(xyz, patch(xyz), 100, 0)
    for side in ('minus','plus'):
        cut = field.cut(0, .37, [.37,.5,.5], bounds=[(1,.2,.8)], side=side, mean_tensor=True)
        np.testing.assert_allclose(cut['area_mean_tensor_MPa'], [[200,0,10],[0,0,0],[10,0,0]],atol=1e-12)
        assert cut['mises_of_mean_tensor_MPa'] == pytest.approx(np.sqrt(200**2 + 3*10**2))
        assert cut['area_mm2'] == pytest.approx(.6)
        assert cut['force_N'] == pytest.approx([120.,0.,6.])
        assert cut['moment_Nmm'] == pytest.approx([0.,10.,0.], abs=1e-12)
        assert cut['z_first_traction_Nmm'] == pytest.approx([10.,0.,0.], abs=1e-12)
    assert field.cut(2, .5, [0,0,.5])['force_N'] == pytest.approx([10.,0.,0.], abs=1e-12)


def test_shared_face_limits_do_not_duplicate_area_or_mix_stress():
    a, b = cube(0), cube(1)
    field = SectionField(np.vstack([a,b]), np.vstack([patch(a),patch(b,2)]), 100, 0)
    for side, f in [('minus',200.), ('plus',400.)]:
        result = field.cut(0,1,[1,.5,.5],side=side)
        assert result['area_mm2'] == pytest.approx(1)
        assert result['force_N'][0] == pytest.approx(f)
    a[0,4,0] += .03
    with pytest.raises(ValueError,match='Curved'):
        SectionField(a, patch(a), 100, 0).cut(0,.25,[0,0,0])


def test_band_work_with_independent_boundary_tractions():
    xyz = cube()
    field = SectionField(xyz, patch(xyz), 100, 0)
    # Unit cube, analytical boundary forces: x faces carry bending + shear,
    # z faces carry + / - tau_zx. Integrate the faces with tensor Gauss rules
    # subdivided at both knots of the virtual ramp.
    nodes, forces = [], []
    pts, ws = np.polynomial.legendre.leggauss(3)
    ys = (pts+1)/2
    for sign, level in ((-1.,0.), (1.,1.)):
        for y, wy in zip(ys, ws/2):
            for z, wz in zip(ys, ws/2):
                nodes.append([level,y,z])
                forces.append(sign*wy*wz*np.array([100*(1+2*z),0,10]))
        for start,end in [(0,.25),(.25,.75),(.75,1.)]:
            for x, wx in zip(start+(pts+1)*(end-start)/2, ws*(end-start)/2):
                for y, wy in zip(ys,ws/2):
                    nodes.append([x,y,level])
                    forces.append(sign*wx*wy*np.array([10,0,0]))
    comparison = band_comparison(field,np.array(nodes),np.array(forces),.5,.25,1.,1.)
    assert comparison['difference'] == pytest.approx(np.zeros(6), abs=1e-12)


def test_anchor_free_body_orientation_and_moment_transport():
    from tools.base_cfe.anchor_equilibrium import at_origin, levels
    cuts = levels('A2',25.,8.,12.,30.)
    assert [len(row[3]) for row in cuts] == [1,2,4,5]
    assert cuts[2][3][2] == ('PLATE_A2_LOWER','A2_LOWER_TOP',-1)
    assert at_origin([0.,0.,10.,0.,-40.,0.], [4.,0.,2.]) == pytest.approx([0.,0.,10.,0.,0.,0.])


def test_weld_patch_recovers_linear_traction_and_correct_split():
    from tools.base_cfe.weld_face import project
    # Two equal triangles of the unit square. Independent polynomial integrals
    # of Ni*(1+x) give consistent nodal loads for each triangle.
    xy = [(0,0),(1,0),(1,1),(0,1),(.5,0),(1,.5),(.5,.5),(.5,1),(0,.5)]
    nodes = {i:[x,y,2.] for i,(x,y) in enumerate(xy)}
    tri = {'a':[[0,1,2,4,5,6]],'b':[[0,2,3,6,7,8]]}
    # Analytic formula using barycentric monomial integrals, including the
    # signed corner integrals for a six-node quadratic triangle.
    from math import factorial
    def integral(p):
        return np.prod([factorial(v) for v in p])/factorial(sum(p)+2)
    rhs = {i:np.zeros(3) for i in nodes}
    for (ids,) in tri.values():
        unit = np.eye(3, dtype=int)
        vals = np.array([1+nodes[n][0] for n in ids[:3]])
        for j,n in enumerate(ids):
            terms = [(2,2*unit[j]),(-1,unit[j])] if j < 3 else [(4,unit[j-3]+unit[(j-2)%3])]
            rhs[n][2] += sum(k*value*integral(power+u) for k,power in terms
                             for value,u in zip(vals,unit))
    out = project(tri,nodes,rhs,[0,0,2.],symmetry_y=False)
    assert out['a']['force_N'][2] == pytest.approx(5/6)
    assert out['b']['force_N'][2] == pytest.approx(2/3)
    assert np.array(out['a']['moment_Nmm'])+out['b']['moment_Nmm'] == pytest.approx([.75,-5/6,0.])


def test_mesh_review_preserves_sign_and_rejects_different_fixture():
    from copy import deepcopy
    from tools.base_cfe.section_review import compare
    cut = dict(origin_mm=[40,0,12.5], normal_axis=0, width_mm=20.,
               limits={side:dict(Mnn_Nmm_per_mm=100., Mnt_Nmm_per_mm=-10.) for side in ('minus','plus')})
    first = dict(fixture_sha256='fixture', mesh_factor=1., nodes=100, model_sha256='a',
                 convergence_percent=5.,plate_cuts={'a':cut})
    second = deepcopy(first)
    second.update(mesh_factor=.8, nodes=200, model_sha256='b')
    assert compare(first,second)['all_plate_strip_moments_within_tolerance']
    second['plate_cuts']['a']['limits']['plus']['Mnt_Nmm_per_mm']=10.
    r=compare(first,second)
    assert r['above_tolerance'][0]['percent'] == pytest.approx(200.)
    assert not r['qualified_for_design']
    second.update(fixture_sha256='different')
    with pytest.raises(ValueError,match='same fixture'):
        compare(first,second)


def test_partial_grout_contact_uses_reported_area_and_final_load(tmp_path):
    from tools.base_cfe.section_review import grout_contact
    def record(time,area,normal):
        return (f'statistics for slave set PLATE_BOTTOM, master set GROUT_TOP and time {time}\n'
                f'area,  normal force (+ = tension) and shear force (size)\n\n{area} {normal} 0\n')
    path = tmp_path/'case.dat'
    path.write_text(record(.5,2,-5)+record(1,4,-20))
    assert grout_contact(path)['mean_compression_MPa'] == 5.
    path.write_text(record(1,0,0))
    assert grout_contact(path)['mean_compression_MPa'] is None


def test_batch_full_cut_matches_independent_triangle_quadrature():
    # Skew the cells to exercise triangular and quadrilateral slices and the
    # one-sided branch at a vertex. The quadratic field yields linear tractions.
    xyz = cube() @ np.array([[1., .3, .1], [.4, 1., .2], [.15, -.15, 1.1]])
    field = SectionField(xyz, patch(xyz), 100., .24)
    origin = np.array([1., -.3, 1.3])
    for axis in range(3):
        for level in (.05, .37, .94, xyz[0, 2, axis]):
            reference = field.cut(axis, level, origin)
            batched = field.full_cut(axis, level, origin)
            for name in ('area_mm2', 'force_N', 'moment_Nmm'):
                assert batched[name] == pytest.approx(reference[name], abs=1e-10)


def test_cut_centroid_and_second_moment_for_translated_reference():
    xyz = cube()
    field = SectionField(xyz, patch(xyz), 100., 0.)
    val = field.cut(0, 0.5, [0.5, 0., 9.], z_geometry=True)
    assert val["centroid_z_mm"] == pytest.approx(0.5)
    assert val["centroidal_int_z2_mm4"] == pytest.approx(1/12)
