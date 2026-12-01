"""Area integration on the actual quadratic-tetrahedral shank section."""
import math
import numpy as np
from .forces import DL, EDGES

EDGE_I, EDGE_J = np.asarray(EDGES).T


def shape(natural):
    L = np.column_stack((1-natural.sum(axis=1),natural))
    values = np.column_stack((L*(2*L-1),4*L[:,EDGE_I]*L[:,EDGE_J]))
    grads = np.concatenate(((4*L[:,:,None]-1)*DL,
                            4*(L[:,EDGE_I,None]*DL[EDGE_J]+L[:,EDGE_J,None]*DL[EDGE_I])),axis=1)
    return values, grads


class SolidInterpolator:
    """Point location in C3D10 solids using a quadratic Bernstein bounding box."""
    def __init__(self,coordinates,displacements,low,high):
        corners=coordinates[:,:4,:]
        controls=2*coordinates[:,4:,:]-(corners[:,EDGE_I,:]+corners[:,EDGE_J,:])/2
        hull=np.concatenate((corners,controls),axis=1)
        lo=hull.min(axis=1)-1e-8
        hi=hull.max(axis=1)+1e-8
        keep=np.all((lo<=high)&(hi>=low),axis=1)
        if not keep.any():
            raise ValueError('No solid elements in requested bounding box')
        self.lo,self.hi=lo[keep],hi[keep]
        self.xyz,self.u=coordinates[keep],displacements[keep]
        self.corner_inverse=np.linalg.inv((self.xyz[:,1:4]-self.xyz[:,:1]).transpose(0,2,1))

    def locate(self,points):
        candidates=np.all((points[:,None,:]>=self.lo)&(points[:,None,:]<=self.hi),axis=2)
        idx,el=np.where(candidates)
        ids=np.full(len(points),-1,dtype=int)
        local=np.zeros((len(points),3))
        if not len(el):
            return ids,local
        xyz=self.xyz[el]
        natural=np.einsum('pij,pj->pi',self.corner_inverse[el],points[idx]-xyz[:,0])
        for _ in range(12):
            weights,grad=shape(natural)
            residual=np.einsum('pi,pij->pj',weights,xyz)-points[idx]
            update=np.max(abs(residual),axis=1)>1e-9
            if not update.any():
                break
            jac=xyz[update].transpose(0,2,1)@grad[update]
            natural[update]-=np.linalg.solve(jac,residual[update,:,None])[:,:,0]
        weights,_=shape(natural)
        err=np.max(abs(np.einsum('pi,pij->pj',weights,xyz)-points[idx]),axis=1)
        valid=(err<1e-8)&(natural.min(axis=1)>=-1e-10)&(natural.sum(axis=1)<=1+1e-10)
        ids[idx[valid]]=el[valid]
        local[idx[valid]]=natural[valid]
        return ids,local

class RodCut(SolidInterpolator):
    """Horizontal cut of a solid shank with its own analysis connectivity."""
    def __init__(self,coordinates,displacements,center,E,nu):
        self.center=np.asarray(center,float)
        z=self.center[2]
        super().__init__(coordinates,displacements,[-np.inf,-np.inf,z],[np.inf,np.inf,z])
        self.mu=E/(2*(1+nu))
        self.lame=E*nu/((1+nu)*(1-2*nu))

    def integrate(self,radius,order,phase=.5,*,current_origin=None):
        if not math.isfinite(radius) or radius<=0 or order<2 or not 0<=phase<1:
            raise ValueError('Invalid shank radius or quadrature.')
        if current_origin is not None:
            current_origin=np.asarray(current_origin,float)
            if current_origin.shape!=(3,) or not np.isfinite(current_origin).all():
                raise ValueError("Invalid current moment origin")
        count=order*4
        theta=(np.arange(count)+phase)*2*np.pi/count
        direction=np.column_stack((np.cos(theta),np.sin(theta),np.zeros(count)))
        # Bracket the edge of this solid, star-shaped circular shank. A check
        # at the nominal high-order station may lie outside its meshed surface.
        lo,hi=np.full(count,.90*radius),np.full(count,1.10*radius)
        if (self.locate(self.center+direction*lo[:,None])[0]<0).any() or (
                self.locate(self.center+direction*hi[:,None])[0]>=0).any():
            raise ValueError('Shank section boundary is not bracketed around the nominal radius.')
        for _ in range(31):
            mid=(lo+hi)/2
            inside=self.locate(self.center+direction*mid[:,None])[0]>=0
            lo=np.where(inside,mid,lo)
            hi=np.where(inside,hi,mid)
        q,w=np.polynomial.legendre.leggauss(order)
        R=(lo+hi)/2
        r=R[:,None]*(q+1)/2
        weights=(R[:,None]/2*w*r*2*np.pi/count).ravel()
        offsets=(direction[:,None,:]*r[:,:,None]).reshape(-1,3)
        f=np.zeros(3);m=np.zeros(3);current_moment=np.zeros(3)
        for start in range(0,len(weights),256):
            sl=slice(start,start+256)
            ids,pts=self.locate(self.center+offsets[sl])
            if (ids<0).any():
                raise ValueError('Integration point outside the meshed shank.')
            values,grad=shape(pts)
            jac=self.xyz[ids].transpose(0,2,1)@grad
            if (np.linalg.det(jac)<=0).any():
                raise ValueError('Nonpositive section Jacobian.')
            du=self.u[ids].transpose(0,2,1)@grad@np.linalg.inv(jac)
            traction=self.mu*(du[:,:,2]+du[:,2,:])
            traction[:,2]+=self.lame*np.trace(du,axis1=1,axis2=2)
            df=traction*weights[sl,None]
            f+=df.sum(axis=0)
            m+=np.cross(offsets[sl],df).sum(axis=0)
            if current_origin is not None:
                moved=self.center+offsets[sl]+np.einsum('ij,ijk->ik',values,self.u[ids])
                current_moment+=np.cross(moved-current_origin,df).sum(axis=0)
        result = {'center_mm':self.center.tolist(),'radius_mm':radius,'area_mm2':float(weights.sum()),
                'meshed_radius_range_mm':[float(R.min()),float(R.max())],
                'force_N':f.tolist(),'moment_Nmm':m.tolist(),'radial_order':order,
                'angular_order':count,'angular_phase':phase,'qualified_for_design':False}
        if current_origin is not None:
            result['current_origin_mm']=current_origin.tolist()
            result['moment_at_current_origin_Nmm']=current_moment.tolist()
        return result
