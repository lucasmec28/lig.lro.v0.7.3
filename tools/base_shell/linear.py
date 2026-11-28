"""Reuse an LU factor as a GMRES preconditioner for successive Newton systems.

Every accepted linear solution checks the current matrix residual. A failed
iteration triggers fresh factorization, never a relaxed equilibrium criterion.
"""
import time
import numpy as np
from scipy.sparse import diags
from scipy.sparse.linalg import splu,gmres,LinearOperator


class NewtonLinearSolver:
    def __init__(self):
        self.scaling=None;self.factor=None
        self.statistics={'factorizations':0,'preconditioned_solves':0,'gmres_iterations':0,'seconds':0.}

    def solve(self,H,b):
        start=time.perf_counter();b=np.asarray(b)
        if self.scaling is None:
            diagonal=np.abs(H.diagonal())
            if np.any(diagonal<=0):raise RuntimeError('Unrestrained Newton degree of freedom')
            self.scaling=diags(1/np.sqrt(diagonal))
        S=self.scaling;A=(S@H@S).tocsc();rhs=S@b
        if not np.linalg.norm(rhs):return np.zeros_like(b)
        candidate=None
        if self.factor is not None:
            M=LinearOperator(A.shape,matvec=self.factor.solve)
            counts=[0];iteration_start=time.perf_counter()
            def monitor(value):
                counts[0]+=1
                if time.perf_counter()-iteration_start>15.:raise TimeoutError('Refresh numerical preconditioner')
            try:
                x,info=gmres(A,rhs,M=M,rtol=1e-11,atol=0.,restart=30,maxiter=3,
                             callback=monitor,callback_type='pr_norm')
                trial=S@x
                if info==0 and np.linalg.norm(H@trial-b,np.inf)<=1e-9*max(np.linalg.norm(b,np.inf),1e-20):
                    candidate=trial;self.statistics['preconditioned_solves']+=1
            except TimeoutError:pass
            self.statistics['gmres_iterations']+=counts[0]
        if candidate is None:
            self.factor=splu(A,permc_spec='MMD_AT_PLUS_A')
            candidate=S@self.factor.solve(rhs);self.statistics['factorizations']+=1
        residual=np.linalg.norm(H@candidate-b,np.inf)/max(np.linalg.norm(b,np.inf),1e-20)
        if not np.isfinite(candidate).all() or residual>1e-8:
            raise RuntimeError('Linear Newton solve did not satisfy current equilibrium equations')
        self.statistics['seconds']+=time.perf_counter()-start
        return np.asarray(candidate)
