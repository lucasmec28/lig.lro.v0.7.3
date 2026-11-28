"""Independent mechanical patch cases, not structural design qualification."""
import math
import numpy as np
import pytest
pytest.importorskip('Pynite')
from tools.base_shell.kernel import ShellSystem,quadrature
from tools.base_shell.geometry import published_concrete_stiffness


def panel(nx,ny,L=100.,B=20.,t=2.,nu=0.):
    s=ShellSystem(200000.,nu)
    nodes={}
    for j in range(ny+1):
        for i in range(nx+1):nodes[i,j]=s.node((i*L/nx,j*B/ny,0.))
    for j in range(ny):
        for i in range(nx):s.quad([nodes[i,j],nodes[i+1,j],nodes[i+1,j+1],nodes[i,j+1]],t,'plate')
    return s,nodes


@pytest.mark.parametrize('load',('membrane','bending','shear'))
def test_cantilever_analytic(load):
    s,n=panel(20,2)
    for j in range(3):s.fixed.update(6*n[0,j]+d for d in range(6))
    F=100.;L=100.;B=20.;t=2.;E=s.E;I=B*t**3/12
    for j in range(3):
        w=.25 if j in (0,2) else .5
        f=np.zeros(6);f[{'membrane':0,'bending':4,'shear':2}[load]]=F*w
        s.force(n[20,j],f)
    r=s.solve()
    if load=='membrane':actual=np.mean([s.displacements[n[20,j],0] for j in range(3)]);exact=F*L/(E*B*t)
    elif load=='bending':actual=-np.mean([s.displacements[n[20,j],2] for j in range(3)]);exact=F*L**2/(2*E*I)
    else:actual=np.mean([s.displacements[n[20,j],2] for j in range(3)]);exact=F*L**3/(3*E*I)+F*L/((5/6)*(E/2)*B*t)
    assert actual==pytest.approx(exact,rel=.001)
    assert r['completed'] and not r['qualified_for_design']


def test_uniform_compression_on_unilateral_bed():
    s,n=panel(4,2);areas={};k=300.;p=4.
    for ids,_,_ in s.elements:
        for N,a,_ in quadrature(np.array([s.nodes[i] for i in ids])):
            for i,w in zip(ids,N):areas[i]=areas.get(i,0.)+a*w
    s.fixed.update((0,1,6*n[4,0]+1))
    for i,a in areas.items():
        s.spring(f'bed{i}',{6*i+2:1.},k*a,'compression',a)
        s.force(i,(0,0,-p*a,0,0,0))
    result=s.solve()
    assert np.max(abs(s.displacements[:,2]+p/k))<1e-10
    assert sum(result['spring_force_on_shell'])==pytest.approx(p*100*20,rel=1e-9)


def test_offset_mpc_preserves_rigid_motion_and_work():
    s,n=panel(1,1)
    slave=s.node((25.,5.,12.5))
    ids=[n[0,0],n[1,0],n[1,1],n[0,1]]
    s.tie(slave,ids,[.5625,.1875,.0625,.1875])
    T=s.transformation();rot=np.array([.1,-.2,.3]);trans=np.array([2.,3.,-4.])
    u=np.array([np.r_[trans+np.cross(rot,p),rot] for p in s.nodes[:-1]]).ravel()
    v=T@u
    assert v[-6:]==pytest.approx(np.r_[trans+np.cross(rot,s.nodes[-1]),rot])
    f=np.arange(len(v),dtype=float)
    assert v@f==pytest.approx(u@(T.T@f))


def test_contact_law_signs_and_release():
    s=ShellSystem(200000.,.3);s.node((0,0,0))
    s.spring('compression',{2:1.},200.,'compression')
    s.spring('tension',{2:1.},300.,'tension')
    s.assemble()
    for dz,expected in ((-.2,[-40,0]),(.2,[0,60])):
        u=np.zeros(6);u[2]=dz
        assert s.law(u)[2]==pytest.approx(expected)


def test_foundation_si_conversion_is_explicit():
    # Independent arithmetic in metres and Pascals, then N/mm^3.
    expected=(27e9/(1.85*math.sqrt(.0252)))*(1/(.12/(.5*.14)+.3)+1)/1e9
    assert published_concrete_stiffness(27000.,.2,120.,140.,25200.)==pytest.approx(expected)
    with pytest.raises(ValueError):published_concrete_stiffness(27000,.2,120,140,0)


def test_mpc_support_reactions_include_slave_load_transfer():
    s,n=panel(2,1)
    for j in (0,1):s.fixed.update(6*n[0,j]+d for d in range(6))
    slave=s.node((100.,10.,12.5))
    s.tie(slave,[n[2,0],n[2,1]],[.5,.5])
    s.force(slave,(100.,0.,-100.,0.,0.,0.))
    s.solve()
    balance=s.resultant(s.Ffull+s.support_actions+s.drill_actions)
    assert balance==pytest.approx(np.zeros(6),abs=1e-7)


def test_gauss_membrane_and_bending_resultants():
    from tools.base_shell.recovery import gauss_fields
    s,n=panel(2,1);s.displacements=np.zeros((len(s.nodes),6))
    # Exact constant curvature: w=-k*x*x/2, theta_y=k*x; Nx=E*t*eps.
    eps=.001;k=.0002
    for i,(x,y,z) in enumerate(s.nodes):
        s.displacements[i]=[eps*x,0.,-k*x*x/2,0.,k*x,0.]
    result=gauss_fields(s)
    assert len(result)==8
    for p in result:
        assert p['membrane_local_N_per_mm']==pytest.approx([400.,0.,0.],abs=1e-7)
        assert abs(p['moment_local_Nmm_per_mm'][0])==pytest.approx(200000*2**3/12*k,rel=1e-8)
        assert p['moment_local_Nmm_per_mm'][1:]==pytest.approx([0.,0.],abs=1e-7)


def test_ideal_sticking_recovers_shear_at_physical_contact_plane():
    s,n=panel(4,2);areas={}
    for ids,_,_ in s.elements:
        for N,a,_ in quadrature(np.array([s.nodes[i] for i in ids])):
            for i,w in zip(ids,N):areas[i]=areas.get(i,0.)+a*w
    s.fixed.update((0,1,6*n[4,0]+1))
    s.gauge_fixed=s.fixed.copy()
    for i,a in areas.items():
        s.spring(f'bed{i}',{6*i+2:1.},300*a,'compression',a)
        s.force(i,(.1*a,0.,-4*a,0.,0.,0.))
    result=s.solve_sticking(list(areas),1.)
    contact=s.Bfull.T@s.spring_actions
    reaction=s.resultant(s.tangent_actions)
    assert reaction[0]==pytest.approx(-200.,abs=1e-7)
    assert reaction[4]==pytest.approx(200.,abs=1e-7)  # horizontal force at z=-1
    assert s.resultant(s.Ffull+contact+s.tangent_actions+s.drill_actions)==pytest.approx(np.zeros(6),abs=1e-7)
    assert result['sticking_iterations']


def test_shell_stiffness_has_six_rigid_modes_and_balanced_forces():
    from tools.base_shell.kernel import element_matrices
    xyz=np.array([[0,0,0],[20,0,0],[18,12,0],[0,10,0]],dtype=float)
    # Arbitrary 3D orientation, including a normal not on a global axis.
    a=.4;b=.7
    R=np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1]])
    R=R@np.array([[1,0,0],[0,math.cos(b),-math.sin(b)],[0,math.sin(b),math.cos(b)]])
    xyz=xyz@R.T
    K,D=element_matrices(tuple(xyz.ravel()),2.,200000.,.3)
    for i in range(6):
        t=np.eye(3)[i] if i<3 else np.zeros(3)
        r=np.eye(3)[i-3] if i>=3 else np.zeros(3)
        u=np.array([np.r_[t+np.cross(r,p),r] for p in xyz]).ravel()
        assert np.linalg.norm(K@u,np.inf)<2e-7
        assert abs(u@(D@u))<1e-8
    f=(K@np.random.default_rng(9).normal(size=24)).reshape(-1,6)
    assert f[:,:3].sum(0)==pytest.approx(np.zeros(3),abs=2e-8)
    assert (np.cross(xyz,f[:,:3])+f[:,3:]).sum(0)==pytest.approx(np.zeros(3),abs=2e-7)


def test_hex8_affine_energy_and_rigid_modes():
    from tools.base_shell.foundation import hex_matrix,SIGNS
    E=27000.;nu=.2;dims=np.array([20.,30.,10.]);xyz=(SIGNS+1)*dims/2
    K=hex_matrix(*dims,E,nu)
    for d in range(6):
        if d<3:u=np.tile(np.eye(3)[d],(8,1)).ravel()
        else:u=np.cross(np.eye(3)[d-3],xyz).ravel()
        assert np.linalg.norm(K@u,np.inf)<1e-8
    strain=np.array([[.001,.0002,.0001],[.0002,-.0001,0],[.0001,0,.0003]])
    u=(xyz@strain.T).ravel();G=E/(2*(1+nu));lam=E*nu/((1+nu)*(1-2*nu))
    energy=(lam*np.trace(strain)**2+2*G*np.sum(strain**2))*np.prod(dims)
    assert u@K@u==pytest.approx(energy,rel=1e-12)


def test_hex8_uniform_pressure_compression():
    from tools.base_shell.foundation import hex_matrix,SIGNS
    from scipy.sparse.linalg import spsolve
    from scipy.sparse import csr_matrix
    E=30000.;h=10.;p=4.;area=20.*30.
    K=hex_matrix(20.,30.,h,E,0.);f=np.zeros(24)
    free=np.array([3*i+2 for i in range(4,8)])
    f[free]=-p*area/4
    u=spsolve(csr_matrix(K[np.ix_(free,free)]),f[free])
    assert u==pytest.approx(np.full(4,-p*h/E),rel=1e-12)


def test_warm_start_preserves_solution():
    s,n=panel(4,1)
    for j in (0,1):s.fixed.update(6*n[0,j]+d for d in range(6))
    for j in (0,1):s.force(n[4,j],(0,0,50,0,0,0))
    s.solve();original=s.U.copy()
    result=s.solve(initial_full=original)
    assert s.U==pytest.approx(original,rel=1e-12,abs=1e-12)
    assert len(result['iterations'])==1
