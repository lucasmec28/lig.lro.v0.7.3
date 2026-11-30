"""Sparse elastic shell assembly and unilateral springs (N, mm).

DKMQ bending and membrane matrices come from pinned PyniteFEA. The adapter
replaces grounded drilling springs by an explicit Hughes-Brezzi compatible
spin penalty; the unmodified weak-spring variant is retained for diagnosis.
Explicit MPC elimination preserves the work of geometric offsets.
"""
from dataclasses import dataclass
from functools import lru_cache
import math
import time
import warnings

import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, diags
from scipy.sparse.linalg import spsolve, MatrixRankWarning
from Pynite import FEModel3D


def shape(r, s):
    return .25*np.array([(1-r)*(1-s),(1+r)*(1-s),(1+r)*(1+s),(1-r)*(1+s)])


def derivatives(r, s):
    return .25*np.array([[-(1-s),1-s,1+s,-(1+s)],
                         [-(1-r),-(1+r),1+r,1-r]])


def quadrature(xyz):
    """Positive four-point area integration, with physical coordinates."""
    g=1/math.sqrt(3)
    for r,s in ((-g,-g),(g,-g),(g,g),(-g,g)):
        n=shape(r,s); dx=derivatives(r,s)@xyz
        a=np.linalg.norm(np.cross(dx[0],dx[1]))
        if not np.isfinite(a) or a<=0:raise ValueError('Invalid shell Jacobian')
        yield n,a,n@xyz


def skew(r):
    x,y,z=r
    return np.array([[0.,-z,y],[z,0.,-x],[-y,x,0.]])


def assemble_terms(terms, nd):
    """Assemble element matrices without Python objects for every coefficient.

    Keep the original element/DOF ordering and duplicate summation. Explicit
    zeros are omitted only after assembly; no small coefficient is truncated.
    This matters for the refined Hex8 support, which has millions of entries.
    """
    terms=list(terms)
    count=sum(len(dofs)**2 for dofs,_ in terms)
    index_type=np.int32 if max(nd,count)<=np.iinfo(np.int32).max else np.int64
    rows=np.empty(count,dtype=index_type);cols=np.empty(count,dtype=index_type)
    values=np.empty(count,dtype=float);start=0
    for dofs,matrix in terms:
        dofs=np.asarray(dofs);n=len(dofs);stop=start+n*n
        if matrix.shape!=(n,n):raise ValueError('Element matrix/DOF size mismatch')
        rows[start:stop]=np.repeat(dofs,n)
        cols[start:stop]=np.tile(dofs,n)
        values[start:stop]=matrix.ravel()
        start=stop
    assembled=coo_matrix((values,(rows,cols)),shape=(nd,nd)).tocsr()
    assembled.eliminate_zeros()
    return assembled


@lru_cache(maxsize=16384)
def element_matrices(relative, t, E, nu, drilling='compatible_spin',drill_ratio=.001):
    xyz=np.asarray(relative).reshape(4,3)
    m=FEModel3D();m.add_material('steel',E,E/(2*(1+nu)),nu,0.)
    for i,p in enumerate(xyz):m.add_node(str(i),*p)
    m.add_quad('q','0','1','2','3',t,'steel')
    q=m.quads['q']; local=q.ke();transform=q.T()
    gp=1/math.sqrt(3)
    if min(np.linalg.det(q.J(r,s)) for r in (-gp,gp) for s in (-gp,gp))<=0:
        raise ValueError('Nonpositive shell Jacobian')
    drill=np.zeros((24,24))
    for i in (5,11,17,23):drill[i,i]=local[i,i]
    if drilling=='compatible_spin':
        # Independently assembled Hughes-Brezzi displacement/rotation penalty:
        # gamma*t/2 * integral[(dv/dx-du/dy)/2-theta_z]^2 dA.
        # It vanishes for every rigid-body motion. Pynite's physical DKMQ and
        # membrane matrices are unchanged; its grounded weak springs are removed.
        local-=drill;drill=np.zeros((24,24))
        xy=np.array([[q.x1,q.y1],[q.x2,q.y2],[q.x3,q.y3],[q.x4,q.y4]])
        for r,s in ((-gp,-gp),(gp,-gp),(gp,gp),(-gp,gp)):
            dN=derivatives(r,s);J=dN@xy;gradient=np.linalg.solve(J,dN)
            b=np.zeros(24)
            b[0::6]=-.5*gradient[1];b[1::6]=.5*gradient[0];b[5::6]=-shape(r,s)
            drill+=drill_ratio*E/(2*(1+nu))*t*np.linalg.det(J)*np.outer(b,b)
        local+=drill
    elif drilling!='pynite_weak':raise ValueError('Unknown drilling treatment')
    return transform.T@local@transform, transform.T@drill@transform


@dataclass
class Spring:
    name: str
    weights: dict
    stiffness: float
    sense: str  # both, compression, tension
    area: float=0.


class ShellSystem:
    def __init__(self,E,nu,*,drilling='compatible_spin',drill_ratio=.001):
        if not np.isfinite([E,nu]).all() or E<=0 or not -1<nu<.5:
            raise ValueError('Invalid elastic properties')
        self.E,self.nu=E,nu
        if drilling not in ('compatible_spin','pynite_weak') or not 0<drill_ratio<=1:
            raise ValueError('Invalid numerical drilling treatment')
        self.drilling,self.drill_ratio=drilling,drill_ratio
        self.nodes=[];self.elements=[];self.constraints={};self.fixed=set()
        self.springs=[];self.loads={};self.ground_constraints=set();self.tangent_constraints=set()
        self.matrix_terms=[];self.contact_supports={};self.gauge_fixed=set()
        self.trace=None;self.solve_time_limit=120.;self.reuse_linear=False

    def node(self,xyz):
        if len(xyz)!=3 or not np.isfinite(xyz).all():raise ValueError('Invalid node')
        self.nodes.append(np.array(xyz,dtype=float));return len(self.nodes)-1

    def quad(self,nodes,t,group):
        if len(set(nodes))!=4 or t<=0 or not np.isfinite(t):raise ValueError('Invalid quad')
        self.elements.append((tuple(nodes),float(t),group))

    def tie(self,slave,masters,weights):
        """u_slave = interpolation(u_master + theta_master cross offset).

        Shell midsurface offsets are geometric, not arbitrary rigid zones.
        Recursive elimination also handles web -> flange -> plate constraints.
        """
        if not np.isclose(sum(weights),1.):raise ValueError('MPC partition of unity')
        p=np.array(weights)@np.array([self.nodes[i] for i in masters])
        a=np.eye(6);a[:3,3:]=-skew(self.nodes[slave]-p)
        for d in range(6):
            row={}
            for n,w in zip(masters,weights):
                for j in range(6):
                    v=w*a[d,j]
                    if abs(v)>1e-14:row[6*n+j]=row.get(6*n+j,0.)+v
            if 6*slave+d in self.constraints:raise ValueError('Repeated MPC slave')
            self.constraints[6*slave+d]=row

    def spring(self,name,weights,k,sense='both',area=0.):
        if sense not in ('both','compression','tension') or k<=0 or not np.isfinite(k):
            raise ValueError('Invalid spring')
        self.springs.append(Spring(name,weights,k,sense,area))

    def tangent_support(self,node,offset_z):
        """No-slip horizontal support at a physical plane below the midsurface."""
        for slave,master,factor in ((6*node,6*node+4,offset_z),
                                    (6*node+1,6*node+3,-offset_z)):
            if slave in self.constraints:raise ValueError('Repeated tangential constraint')
            row={master:factor}
            if node in self.contact_supports:
                direction=slave%6
                for n,w in self.contact_supports[node].items():row[6*n+direction]=w
            else:self.ground_constraints.add(slave)
            self.constraints[slave]=row;self.tangent_constraints.add(slave)

    def force(self,node,value):
        for d,f in enumerate(value):self.loads[6*node+d]=self.loads.get(6*node+d,0.)+f

    def transformation(self,keep_fixed=False):
        nd=6*len(self.nodes)
        if self.fixed.intersection(self.constraints):raise ValueError('Fixed MPC slave')
        free=[i for i in range(nd) if i not in self.constraints and (keep_fixed or i not in self.fixed)]
        index={d:i for i,d in enumerate(free)};memo={}
        def expand(d,trail):
            if d in memo:return memo[d]
            if d in trail:raise ValueError('Cyclic MPC')
            if d in self.fixed and not keep_fixed:return {}
            if d not in self.constraints:return {index[d]:1.}
            out={}
            for m,a in self.constraints[d].items():
                for j,v in expand(m,trail|{d}).items():out[j]=out.get(j,0.)+a*v
            memo[d]=out;return out
        rows=[];cols=[];vals=[]
        for d in range(nd):
            for j,v in expand(d,set()).items():rows.append(d);cols.append(j);vals.append(v)
        return coo_matrix((vals,(rows,cols)),shape=(nd,len(free))).tocsr()

    def assemble(self):
        nd=6*len(self.nodes);self.element_cache=[]
        for ids,t,group in self.elements:
            xyz=np.array([self.nodes[i] for i in ids])
            relative=tuple(np.round((xyz-xyz[0]).ravel(),10))
            k,kd=element_matrices(relative,t,self.E,self.nu,self.drilling,self.drill_ratio)
            dofs=np.array([6*i+j for i in ids for j in range(6)])
            self.element_cache.append((dofs,k,kd))
        self.Kfull=assemble_terms(((dofs,k) for dofs,k,_ in self.element_cache),nd)
        self.Dfull=assemble_terms(((dofs,kd) for dofs,_,kd in self.element_cache),nd)
        if self.matrix_terms:
            self.Kfull+=assemble_terms(self.matrix_terms,nd)
        self.T=self.transformation()
        self.K=(self.T.T@self.Kfull@self.T).tocsr()
        f=np.zeros(nd)
        for d,v in self.loads.items():f[d]=v
        self.Ffull=f;self.F=np.asarray(self.T.T@f).ravel()
        rr=[];cc=[];vv=[]
        for i,s in enumerate(self.springs):
            for j,v in s.weights.items():rr.append(i);cc.append(j);vv.append(v)
        self.Bfull=coo_matrix((vv,(rr,cc)),shape=(len(self.springs),nd)).tocsr()
        self.B=(self.Bfull@self.T).tocsr()
        self.ks=np.array([s.stiffness for s in self.springs])
        self.sense=np.array([{'both':0,'compression':-1,'tension':1}[s.sense] for s in self.springs])

    def law(self,u):
        d=self.B@u
        active=(self.sense==0)|((self.sense<0)&(d<=0))|((self.sense>0)&(d>=0))
        q=self.ks*d*active
        return d,active,q

    def solve(self,*,max_iterations=80,tolerance=1e-8,initial_full=None):
        start=time.perf_counter();self.assemble();assembly=time.perf_counter()-start
        independent=[i for i in range(6*len(self.nodes)) if i not in self.constraints and i not in self.fixed]
        u=np.zeros(self.K.shape[0]) if initial_full is None else np.asarray(initial_full)[independent].copy()
        history=[]
        from .linear import NewtonLinearSolver
        linear=NewtonLinearSolver() if self.reuse_linear else None
        def energy(v):
            d,a,q=self.law(v)
            return .5*v@(self.K@v)+.5*d@q-self.F@v
        scale=max(np.linalg.norm(self.F,np.inf),1.)
        for it in range(max_iterations):
            d,a,q=self.law(u);g=self.K@u+self.B.T@q-self.F
            residual=float(np.linalg.norm(g,np.inf)/scale)
            history.append({'iteration':it,'relative_residual':residual,
                            'active_springs':int(a.sum())})
            if self.trace:self.trace({**history[-1],'solve_seconds':time.perf_counter()-start,
                                      'contact_iteration':getattr(self,'contact_iteration',0),
                                      'independent_dofs':len(u)})
            if time.perf_counter()-start>self.solve_time_limit:
                raise TimeoutError('Diagnostic shell solve time limit; no completed result accepted')
            if residual<=tolerance:break
            H=self.K+self.B.T@diags(self.ks*a)@self.B
            diag=H.diagonal()
            if np.any(diag<=0):raise RuntimeError('Unrestrained degree of freedom')
            S=diags(1/np.sqrt(diag))
            if linear is not None:step=linear.solve(H,-g)
            else:
                with warnings.catch_warnings():
                    warnings.simplefilter('error',MatrixRankWarning)
                    step=S@spsolve((S@H@S).tocsc(),-S@g,permc_spec='MMD_AT_PLUS_A')
            if not np.isfinite(step).all():raise RuntimeError('Nonfinite shell solution')
            old=energy(u);alpha=1.
            while energy(u+alpha*step)>old+1e-4*alpha*(g@step)+1e-11*max(1.,abs(old)):
                alpha*=.5
                if alpha<2**-30:raise RuntimeError('Contact line search failed')
            u+=alpha*step
        else:raise RuntimeError('Contact did not converge')
        result=self.finish_solution(u,assembly,start,history)
        if linear is not None:result['linear_solver_statistics']=linear.statistics
        return result

    def finish_solution(self,u,assembly,start,history,extra_internal=None):
        """Recover physical/MPC reactions after a converged equilibrium solve."""
        self.U=np.asarray(self.T@u).ravel();self.u=u
        self.displacements=self.U.reshape(-1,6)
        d,a,q=self.law(u)
        self.spring_actions=-q
        # Constraint residuals carry actual reactions/MPC forces; drilling is
        # listed separately, never hidden in the reported physical foundation.
        extra=np.zeros_like(self.U) if extra_internal is None else np.asarray(extra_internal)
        self.constraint_residual=self.Kfull@self.U+self.Bfull.T@q+extra-self.Ffull
        # Support reactions include forces passed to fixed masters through MPCs.
        # Reading the raw full residual at a fixed node would miss those forces.
        independent=[i for i in range(len(self.U)) if i not in self.constraints]
        reduced_reaction=self.transformation(keep_fixed=True).T@self.constraint_residual
        self.support_actions=np.zeros_like(self.U)
        for i,dof in enumerate(independent):
            if dof in self.fixed:self.support_actions[dof]=reduced_reaction[i]
        self.tangent_actions=-extra
        if self.tangent_constraints:
            if extra_internal is not None:raise ValueError('Do not mix friction forces and sticking MPCs')
            # Recover multipliers for all MPC/support equations together. A
            # contact node can also be master of welded shells above it.
            cr=[];cc=[];cv=[];order=list(self.constraints)+sorted(self.fixed)
            for i,dof in enumerate(order):
                cr.append(i);cc.append(dof);cv.append(1.)
                for m,aij in self.constraints.get(dof,{}).items():
                    cr.append(i);cc.append(m);cv.append(-aij)
            C=coo_matrix((cv,(cr,cc)),shape=(len(order),len(self.U))).tocsr()
            lam=spsolve((C@C.T).tocsc(),C@self.constraint_residual)
            ground=np.array([d in self.tangent_constraints for d in order])
            self.tangent_actions=np.asarray(C.T@(lam*ground)).ravel()
            constraint_error=np.linalg.norm(C.T@lam-self.constraint_residual,np.inf)
            if constraint_error>1e-6*max(1.,np.linalg.norm(self.Ffull,np.inf)):
                raise RuntimeError('Constraint-force recovery did not equilibrate')
        self.drill_actions=-(self.Dfull@self.U)
        return {'completed':True,'qualified_for_design':False,
                'drilling_formulation':self.drilling,'drilling_ratio_G':self.drill_ratio,
                'nodes':len(self.nodes),'elements':len(self.elements),
                'independent_dofs':len(u),'assembly_seconds':assembly,
                'total_seconds':time.perf_counter()-start,'iterations':history,
                'spring_displacement':d.tolist(),'spring_force_on_shell':(-q).tolist(),
                'drilling_energy_fraction':float((self.U@(self.Dfull@self.U))/
                    max(abs(self.U@(self.Kfull@self.U)),1e-30))}

    def solve_sticking(self,bed_nodes,offset_z,*,max_contact_iterations=12):
        """Contact-state iteration for a declared ideal no-slip interface.

        This is NOT a Coulomb slip solver. Its global friction resistance is
        checked separately; it does not infer a shear path for an input model.
        """
        started=time.perf_counter();initial_fixed=self.fixed.copy()
        initial_constraints={k:dict(v) for k,v in self.constraints.items()}
        self.contact_iteration=0
        result=self.solve();history=[];previous=None;seen=set()
        self.contact_history=history
        for iteration in range(max_contact_iterations):
            self.contact_iteration=iteration+1
            d,_,_=self.law(self.u)
            active={int(s.name[3:]) for i,s in enumerate(self.springs)
                    if s.name.upper().startswith('BED') and int(s.name[3:]) in bed_nodes and d[i]<-1e-10}
            if len(active)<3:raise RuntimeError('Insufficient compressed contact for the selected friction path')
            if active==previous:
                result['sticking_iterations']=history
                result['total_seconds']=time.perf_counter()-started
                return result
            signature=frozenset(active)
            if signature in seen:
                raise RuntimeError('Normal/tangential contact cycle detected; no completed result accepted')
            seen.add(signature)
            previous=active
            previous_U=self.U.copy()
            self.constraints={k:dict(v) for k,v in initial_constraints.items()}
            self.fixed=initial_fixed-self.gauge_fixed;self.ground_constraints=set();self.tangent_constraints=set()
            for n in sorted(active):self.tangent_support(n,offset_z)
            result=self.solve(initial_full=previous_U)
            history.append({'iteration':iteration+1,'tangent_nodes':len(active),
                            'normal_iterations':len(result['iterations'])})
        self.fixed=initial_fixed
        raise RuntimeError('Normal/tangential contact states did not stabilize')

    def resultant(self,f,origin=(0,0,0)):
        f=np.asarray(f).reshape(-1,6);r=np.array(self.nodes)-origin
        return np.r_[f[:,:3].sum(0),(np.cross(r,f[:,:3])+f[:,3:]).sum(0)]

    def component_actions(self):
        """Unsmoothed nodal actions; shared corners retained by component."""
        result={}
        for (_,_,group),(dofs,k,kd) in zip(self.elements,self.element_cache):
            a=result.setdefault(group,np.zeros_like(self.U))
            a[dofs]+=(k-kd)@self.U[dofs]
        return result
