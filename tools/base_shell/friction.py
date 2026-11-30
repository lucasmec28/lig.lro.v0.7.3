"""Incremental elastic-stick/Coulomb-slip contact, with explicit parameters.

Independent return mapping and unsymmetric Newton tangent. References:
Abaqus Theory Guide, 'Coulomb friction', elastic stick and slip equations;
Abaqus Interaction Guide, 'Frictional Behavior', penalty enforcement.
These are numerical/constitutive references, not NBR resistance criteria.
"""
import time
import warnings
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve,MatrixRankWarning


def coulomb_return(gap,slip,plastic,kn,kt,mu):
    """Normal gap positive=open. Return resisting tangential force and tangent.

    Forces include tributary area. plastic is committed only after equilibrium.
    An open point carries no shear and resets its stress-free slip reference.
    """
    pressure=np.maximum(-kn*gap,0.)
    trial=kt[:,None]*(slip-plastic)
    magnitude=np.linalg.norm(trial,axis=1);limit=mu*pressure
    closed=gap<0.;sliding=closed&(magnitude>limit)
    force=np.where(closed[:,None],trial,0.)
    D=np.zeros((len(gap),2,2));D[closed]=kt[closed,None,None]*np.eye(2)
    cross=np.zeros((len(gap),2))
    direction=np.zeros_like(trial)
    direction[sliding]=trial[sliding]/magnitude[sliding,None]
    force[sliding]=limit[sliding,None]*direction[sliding]
    outer=direction[sliding,:,None]*direction[sliding,None,:]
    D[sliding]=(kt[sliding]*limit[sliding]/magnitude[sliding])[:,None,None]*(np.eye(2)-outer)
    cross[sliding]=-mu*kn[sliding,None]*direction[sliding]
    next_plastic=slip-force/kt[:,None]
    return force,D,cross,next_plastic,closed,sliding


def contact_operator(system,bed_nodes,offset_z):
    rows=[];cols=[];values=[];indices=[]
    allowed=set(bed_nodes)
    for i,s in enumerate(system.springs):
        if not s.name.upper().startswith('BED'):continue
        node=int(s.name[3:])
        if node not in allowed:continue
        if s.sense!='compression':raise ValueError('Friction requires compression-only normal contact')
        row_id=2*len(indices);indices.append(i)
        for direction,rotation,factor in ((0,4,-offset_z),(1,3,offset_z)):
            entries={6*node+direction:1.,6*node+rotation:factor}
            for n,w in system.contact_supports.get(node,{}).items():entries[6*n+direction]=-w
            for dof,value in entries.items():
                rows.append(row_id+direction);cols.append(dof);values.append(value)
    if not indices:raise ValueError('No friction contact points')
    full=coo_matrix((values,(rows,cols)),shape=(2*len(indices),6*len(system.nodes))).tocsr()
    return np.array(indices),full,(full@system.T).tocsr()


def solve_coulomb(system,bed_nodes,offset_z,*,mu,tangent_ratio,increments=4,
                  max_iterations=60,tolerance=1e-8,initial_full=None):
    """Proportional static loading, starting from stress-free, zero-gap contact.

    mu and tangent/normal penalty ratio MUST be explicit. No coefficient or
    shear path is inferred from project data. Final forces require all steps.
    An optional full-load displacement guess is scaled to the first increment;
    friction history starts at zero and every increment still equilibrates.
    """
    if not np.isfinite([mu,tangent_ratio]).all() or mu<=0 or tangent_ratio<=0:
        raise ValueError('Explicit positive friction/penalty parameters required')
    if type(increments) is not int or increments<1:raise ValueError('Positive integer increments required')
    if system.tangent_constraints:raise ValueError('Remove ideal sticking constraints before Coulomb solve')
    start=time.perf_counter();loads=dict(system.loads)
    # A normal predictor with temporary in-plane gauges initializes contact.
    # Its reactions are never accepted as the friction solution.
    if initial_full is None:
        system.loads={d:f/increments for d,f in loads.items()}
        original_constraints={d:dict(row) for d,row in system.constraints.items()}
        try:
            system.solve()
            # One no-slip predictor removes the arbitrary in-plane gauge motion.
            # Its reactions are discarded before the independent Coulomb solve.
            gaps,_,_=system.law(system.u)
            allowed=set(bed_nodes)
            contact=[int(s.name[3:]) for i,s in enumerate(system.springs)
                     if s.name.upper().startswith('BED') and int(s.name[3:]) in allowed and gaps[i]<0.]
            if len(contact)<3:raise RuntimeError('Insufficient compression contact for selected friction path')
            system.fixed-=system.gauge_fixed
            previous=system.U.copy()
            for node in contact:system.tangent_support(node,offset_z)
            system.solve(initial_full=previous)
        finally:
            system.loads=loads
            system.constraints=original_constraints
            system.tangent_constraints=set();system.ground_constraints=set()
        initial=system.U.copy()
    else:
        initial=np.asarray(initial_full,dtype=float)
        if initial.shape!=(6*len(system.nodes),) or not np.isfinite(initial).all():
            raise ValueError('Invalid full-load displacement guess')
        initial=initial.copy()/increments
    system.fixed-=system.gauge_fixed
    system.assemble();assembly=time.perf_counter()-start
    independent=[d for d in range(len(initial)) if d not in system.constraints and d not in system.fixed]
    u=initial[independent].copy()
    bed,Cfull,C=contact_operator(system,bed_nodes,offset_z)
    kn=system.ks[bed];kt=kn*tangent_ratio
    plastic=np.zeros((len(bed),2));history=[];step_history=[]
    from .linear import NewtonLinearSolver
    linear=NewtonLinearSolver() if system.reuse_linear else None
    system.contact_history=step_history
    def state(v,target,jacobian):
        gaps,active,q=system.law(v)
        tang=(C@v).reshape(-1,2)
        force,D,cross,updated,closed,sliding=coulomb_return(gaps[bed],tang,plastic,kn,kt,mu)
        g=system.K@v+system.B.T@q+C.T@force.ravel()-target
        H=None
        if jacobian:
            count=len(bed);idx=np.arange(2*count).reshape(-1,2)
            rr=np.repeat(idx,2,axis=1).ravel();cc=np.tile(idx,(1,2)).ravel()
            Dt=coo_matrix((D.ravel(),(rr,cc)),shape=(2*count,2*count)).tocsr()
            Dn=coo_matrix((cross.ravel(),(idx.ravel(),np.repeat(np.arange(count),2))),shape=(2*count,count)).tocsr()
            H=system.K+system.B.T@diags(system.ks*active)@system.B+C.T@Dt@C+C.T@Dn@system.B[bed]
        return g,H,force,updated,closed,sliding,gaps[bed],tang
    for load_step in range(1,increments+1):
        if load_step>1:
            # Proportional-load predictor only: committed slip stays unchanged,
            # and the full friction/equilibrium residual must converge again.
            u*=load_step/(load_step-1)
        target=system.F*(load_step/increments)
        force_scale=max(np.linalg.norm(target,np.inf),1.)
        step_start=time.perf_counter()
        for it in range(max_iterations):
            g,H,force,updated,closed,sliding,gaps,tang=state(u,target,True)
            residual=float(np.linalg.norm(g,np.inf)/force_scale)
            item={'load_fraction':load_step/increments,'iteration':it,'relative_residual':residual,
                  'closed_points':int(closed.sum()),'sliding_points':int(sliding.sum()),
                  'solve_seconds':time.perf_counter()-start}
            history.append(item)
            if system.trace:system.trace(item)
            if time.perf_counter()-step_start>system.solve_time_limit:
                raise TimeoutError('Coulomb load-step time limit; partial result rejected')
            if residual<=tolerance:break
            if closed.sum()<3:raise RuntimeError('Insufficient compression contact for selected friction path')
            diagonal=np.abs(H.diagonal())
            if np.any(diagonal<=0):raise RuntimeError('Unrestrained friction degree of freedom')
            S=diags(1/np.sqrt(diagonal))
            if linear is not None:delta=linear.solve(H,-g)
            else:
                with warnings.catch_warnings():
                    warnings.simplefilter('error',MatrixRankWarning)
                    delta=S@spsolve((S@H@S).tocsc(),-S@g,permc_spec='MMD_AT_PLUS_A')
            if not np.isfinite(delta).all():raise RuntimeError('Nonfinite friction solution')
            merit=np.linalg.norm(S@g);alpha=1.
            while np.linalg.norm(S@state(u+alpha*delta,target,False)[0])>(1-1e-4*alpha)*merit+1e-13:
                alpha*=.5
                if alpha<2**-24:raise RuntimeError('Coulomb residual line search failed')
            u+=alpha*delta
        else:raise RuntimeError('Coulomb contact did not converge; partial result rejected')
        plastic=updated.copy()
        step_history.append({'load_fraction':load_step/increments,'iterations':it+1,
                             'relative_residual':residual,'closed_points':int(closed.sum()),
                             'sliding_points':int(sliding.sum())})
    extra=Cfull.T@force.ravel()
    result=system.finish_solution(u,assembly,start,history,extra_internal=extra)
    if linear is not None:result['linear_solver_statistics']=linear.statistics
    result['friction']={'model':'incremental_coulomb_penalty','coefficient':mu,
                        'initialization':'displacement_guess' if initial_full is not None else 'normal_and_sticking_predictors',
                        'tangent_normal_penalty_ratio':tangent_ratio,'increments':increments,
                        'load_steps':step_history,'closed_points':int(closed.sum()),
                        'sliding_points':int(sliding.sum()),
                        'maximum_elastic_slip_mm':float(np.linalg.norm(force/kt[:,None],axis=1).max()),
                        'maximum_plastic_slip_mm':float(np.linalg.norm(plastic,axis=1).max()),
                        'maximum_limit_excess_N':float(np.max(np.linalg.norm(force,axis=1)-mu*np.maximum(-kn*gaps,0.))),
                        'qualified_for_design':False}
    system.friction_forces=force;system.friction_bed_indices=bed
    system.friction_plastic_slip=plastic
    return result
