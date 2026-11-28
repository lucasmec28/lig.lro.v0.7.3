"""Integrated shell section actions, in physical global force/moment axes.

Use cuts perpendicular to the shell midsurface. Fields are interpolated from
local element integration points; no nodal peak or section is a design check.
"""
import math
import numpy as np
from Pynite import FEModel3D
from .kernel import shape,derivatives


def shell_model(system):
    model=FEModel3D();model.add_material('steel',system.E,system.E/(2*(1+system.nu)),system.nu,0.)
    for i,p in enumerate(system.nodes):
        name=model.add_node(str(i),*p);node=model.nodes[name]
        for attr,value in zip(('DX','DY','DZ','RX','RY','RZ'),system.displacements[i]):
            getattr(node,attr)['RESULT']=float(value)
    return model


def cut_segment(xyz,normal,offset,tol=1e-8):
    d=xyz@normal-offset
    if np.min(d)>tol or np.max(d)<-tol:return None
    points=[]
    if max(abs(d))<=tol:raise ValueError('Cut plane coincides with an entire shell')
    # A cut on a common element edge is integrated from its negative side once.
    if np.sum(abs(d)<=tol)>=2 and np.mean(d)>0:return None
    for i,j in ((0,1),(1,2),(2,3),(3,0)):
        if abs(d[i])<=tol:points.append(xyz[i])
        if d[i]*d[j]<-tol**2:points.append(xyz[i]+d[i]/(d[i]-d[j])*(xyz[j]-xyz[i]))
    unique=[]
    for p in points:
        if all(np.linalg.norm(p-q)>tol for q in unique):unique.append(p)
    if len(unique)<2:return None
    if len(unique)>2:raise ValueError('Ambiguous shell cut')
    return unique


def natural_point(xyz,p):
    rs=np.zeros(2)
    for _ in range(12):
        step=np.linalg.lstsq((derivatives(*rs)@xyz).T,shape(*rs)@xyz-p,rcond=None)[0]
        rs-=step
        if np.linalg.norm(step)<1e-11:break
    if max(abs(rs))>1+1e-7 or np.linalg.norm(shape(*rs)@xyz-p)>1e-6:
        raise ValueError('Section sample outside shell element')
    return rs


def section_resultant(system,groups,normal,offset,*,origin=(0,0,0),order=4):
    normal=np.asarray(normal,dtype=float);norm=np.linalg.norm(normal)
    if not np.isfinite(normal).all() or abs(norm-1)>1e-10:raise ValueError('Unit cut normal required')
    if type(order) is not int or order<2:raise ValueError('Invalid section quadrature')
    model=shell_model(system);force=np.zeros(3);moment=np.zeros(3);length=0.;elements=0
    gp,gw=np.polynomial.legendre.leggauss(order)
    for e,(ids,t,group) in enumerate(system.elements):
        if group not in groups:continue
        xyz=np.array([system.nodes[n] for n in ids]);segment=cut_segment(xyz,normal,offset)
        if segment is None:continue
        a,b=segment;span=np.linalg.norm(b-a)
        if span<1e-10:continue
        name=model.add_quad(str(e),*[str(i) for i in ids],t,'steel');q=model.quads[name]
        q._local_coords();R=q.T()[:3,:3];n=R@normal
        if abs(n[2])>1e-8:raise ValueError('Section must be perpendicular to the shell midsurface')
        for xi,w in zip(gp,gw):
            p=(a+b)/2+xi*(b-a)/2;rs=natural_point(xyz,p)
            Nx,Ny,Nxy=t*q.membrane(*rs,combo_name='RESULT').ravel()
            Mx,My,Mxy=q.moment(*rs,combo_name='RESULT').ravel()
            Qx,Qy=q.shear(*rs,combo_name='RESULT').ravel()
            local_force=np.array([Nx*n[0]+Nxy*n[1],Nxy*n[0]+Ny*n[1],Qx*n[0]+Qy*n[1]])
            local_moment=np.array([-Mxy*n[0]-My*n[1],Mx*n[0]+Mxy*n[1],0.])
            f=R.T@local_force;c=R.T@local_moment
            force+=f*w*span/2
            moment+=(c+np.cross(p-np.asarray(origin),f))*w*span/2
        length+=span;elements+=1
    if not elements:raise ValueError('Cut intersects no selected shell')
    return {'force_N':force.tolist(),'moment_Nmm':moment.tolist(),'origin_mm':list(origin),
            'normal':normal.tolist(),'offset_mm':offset,'length_mm':length,'elements':elements,
            'quadrature_order':order,'qualified_for_design':False}
