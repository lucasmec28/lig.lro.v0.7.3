"""Recover consistent component nodal forces from C3D10 integration stresses.

Uses f_i = integral(grad(N_i) . sigma) dV, in nominal geometry, for the
small-displacement elastic model. Quadrature order/weights and stress component
order are checked against the official CalculiX 2.24 gauss.f, shape10tet.f and
resultsmech.f. This is postprocessing, not a different structural solver.
No extrapolation or averaging across interfaces is used. No resistance is
inferred, and a force at a shared edge is not assigned to an individual weld.
"""
from pathlib import Path
import numpy as np
from .results import resultant

_B=(5.-np.sqrt(5.))/20.
_A=(5.+3.*np.sqrt(5.))/20.
POINTS=np.array([[_B,_B,_B],[_A,_B,_B],[_B,_A,_B],[_B,_B,_A]])
EDGES=((0,1),(1,2),(2,0),(0,3),(1,3),(2,3))
DL=np.array([[-1.,-1.,-1.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]])


def shape_grad(point):
    lam=np.r_[1.-sum(point),point]
    corners=(4*lam[:,None]-1)*DL
    mids=np.array([4*(lam[i]*DL[j]+lam[j]*DL[i]) for i,j in EDGES])
    return np.vstack([corners,mids])


def element_forces(xyz,stresses):
    """Return 10x3 forces from four six-component Gauss stresses (MPa)."""
    xyz=np.asarray(xyz,float);stresses=np.asarray(stresses,float)
    if xyz.shape!=(10,3) or stresses.shape!=(4,6) or not np.isfinite([*xyz.flat,*stresses.flat]).all():
        raise ValueError('C3D10 coordinates/stresses missing or nonfinite')
    forces=np.zeros((10,3))
    for point,s in zip(POINTS,stresses):
        natural=shape_grad(point);jac=xyz.T@natural;det=np.linalg.det(jac)
        if det<=0:raise ValueError('Nonpositive Jacobian in force recovery')
        gradient=natural@np.linalg.inv(jac)
        tensor=s[np.array([[0,3,4],[3,1,5],[4,5,2]])]
        forces+=gradient@tensor*det/24.
    return forces


def read_stresses(path, group="ALL_ELEMENTS"):
    """Final Gauss table for the requested element set; fail if any printed point is incomplete."""
    out={};active=False
    with Path(path).open() as source:
        for line in source:
            if 'stresses (elem, integ.pnt.' in line and f'for set {group} ' in line:
                active=True;out={};continue
            if not active:continue
            words=line.split()
            if len(words)==8 and words[0].isdigit() and words[1].isdigit():
                element,point=int(words[0]),int(words[1])
                if point not in (1,2,3,4):raise ValueError('Unsupported integration rule')
                arr=out.setdefault(element,np.full((4,6),np.nan))
                if not np.isnan(arr[point-1]).all():raise ValueError('Repeated integration point')
                arr[point-1]=[float(v) for v in words[2:]]
            elif out:active=False
    if not out or not all(np.isfinite(v).all() for v in out.values()):
        raise ValueError('Incomplete or nonfinite integration-point stresses')
    return out


def component_forces(model,stresses,element_ids):
    nodes={int(n):xyz for n,xyz in model['nodes'].items()}
    elements={int(e):conn for e,conn in model['elements'].items()}
    forces={}
    for eid in sorted(set(element_ids)):
        conn=elements[eid]
        if eid not in stresses:raise ValueError('No stresses for element '+str(eid))
        local=element_forces([nodes[n] for n in conn],stresses[eid])
        for n,f in zip(conn,local):forces[n]=forces.get(n,np.zeros(3))+f
    return forces


def check_interfaces(directory,model,diagnostics):
    """Independently compare rod ties and the plate-bed action with nodal forces."""
    stress=read_stresses(Path(directory)/'base.dat')
    nodes={int(n):xyz for n,xyz in model['nodes'].items()}
    origin=(0.,0.,model['input']['base']['connection']['tp'])
    output={'qualified_for_design':False,'method':'C3D10 integration-point consistent nodal forces'}
    if model.get('formulation')=='frictionless_leveling_nut_contact_v1':
        cement=set(model['sets']['GROUT'])|set(model['sets']['FOOTING'])
        steel=set(int(e) for e in model['elements'])-cement
        forces=component_forces(model,stress,steel)
        faces=[]
        for pair in model['contact_pairs']:
            s,m=pair['slave'],pair['master']
            s_cement=s.startswith(('GROUT_','FOOTING_'))
            m_cement=m.startswith(('GROUT_','FOOTING_'))
            if s_cement!=m_cement:faces.extend(model['faces'][m if s_cement else s])
        for name in diagnostics['anchor_end_actions']:faces.extend(model['faces'][name+'_BOTTOM'])
        ids={n for face in faces for n in face}
        recovered=resultant(ids,forces,nodes,origin=origin)
        # All support interfaces are combined: contact edge forces cannot be
        # arbitrarily assigned to the nut, grout or shank at shared FE nodes.
        reference=diagnostics['support']
        actual=np.r_[recovered['force_N'],recovered['moment_Nmm']]
        expected=np.r_[reference['force_N'],reference['moment_Nmm']]
        delta=actual-expected
        if model.get('symmetry_y'):delta[[1,3,5]]=0.
        length=float(np.ptp(np.asarray(list(nodes.values())),axis=0).max())
        scale=max(np.linalg.norm(expected[:3]),np.linalg.norm(expected[3:])/length,1.)
        error=float(max(np.max(abs(delta[:3]))/scale,np.max(abs(delta[3:]))/(scale*length)))
        return {**output,'steel_support_from_stresses':recovered,'support_reaction':reference,
                'normalized_difference':error,'force_recovery_checked':error<1e-4,
                'note':'Combined steel/support interfaces, not isolated plate-grout pressure or local rod design forces.'}
    comparisons={}
    for name,reference in diagnostics['anchor_end_actions'].items():
        forces=component_forces(model,stress,model['sets'][name])
        ids={n for face in model['faces'][name+'_BOTTOM'] for n in face}
        r=resultant(ids,forces,nodes,origin=origin)
        scale=max(np.linalg.norm(reference['force_N']),1.)
        error=np.linalg.norm(np.asarray(r['force_N'])-reference['force_N'])/scale
        comparisons[name]={'integrated_stresses':r,'relative_force_difference':float(error)}
    plate=component_forces(model,stress,model['sets']['PLATE'])
    ids={n for face in model['faces']['PLATE_BOTTOM'] for n in face}
    bed=resultant(ids,plate,nodes,origin=origin)
    # Only components in the analyzed plane are comparable in a half-model;
    # y forces and antisymmetric moments also contain symmetry-cut reactions.
    reference=diagnostics['bed_from_steel_equilibrium']
    computed=np.array([bed['force_N'][0],bed['force_N'][2],bed['moment_Nmm'][1]])
    expected=np.array([reference['force_N'][0],reference['force_N'][2],reference['moment_Nmm'][1]])
    comparisons['bed']={'integrated_stresses':bed,'plane_residual_N_N_Nmm':(computed-expected).tolist()}
    length=float(np.ptp(np.asarray(list(nodes.values())),axis=0).max())
    scale=max(abs(expected[0]),abs(expected[1]),abs(expected[2])/length,1.)
    residual=computed-expected
    bed_error=max(abs(residual[0])/scale,abs(residual[1])/scale,abs(residual[2])/(scale*length))
    comparisons['bed']['normalized_difference']=float(bed_error)
    output['comparisons']=comparisons
    # Numerical reconstruction tolerance accommodates printed stress precision;
    # it is not a mesh-convergence or structural resistance acceptance limit.
    output['force_recovery_checked']=bool(bed_error<1e-4 and
        all(v['relative_force_difference']<1e-4 for k,v in comparisons.items() if k!='bed'))
    return output
