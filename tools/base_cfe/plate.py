"""Elastic plate stress resultants; no capacity or design approval.

DG1 D.7 asks for moments through the plate thickness and relevant directions,
not an isolated nodal stress peak. Here the same C3D10 displacement field is
sampled in nominal geometry. Through-thickness quadrature and spatial sampling
must be refined independently; a sampled maximum is not a proven global bound.
"""
import numpy as np
from .forces import shape_grad,POINTS,read_stresses
from .results import frd_nodal


def elastic_stress(xyz,displacements,point,E,nu):
    natural=shape_grad(point);jac=np.asarray(xyz).T@natural
    if np.linalg.det(jac)<=0:raise ValueError('Nonpositive field Jacobian')
    gradient=np.asarray(displacements).T@(natural@np.linalg.inv(jac))
    strain=(gradient+gradient.T)/2
    mu=E/(2*(1+nu));lam=E*nu/((1+nu)*(1-2*nu))
    return 2*mu*strain+lam*np.trace(strain)*np.eye(3)


def thickness_resultants(stress_at,x,y,thickness,*,order=16):
    if thickness<=0 or isinstance(order,bool) or not isinstance(order,int) or order<2:
        raise ValueError('Invalid plate thickness or integration order')
    points,weights=np.polynomial.legendre.leggauss(order)
    n=np.zeros((2,2));m=np.zeros((2,2))
    for xi,w in zip(points,weights):
        z=thickness*(1+xi)/2
        stress=np.asarray(stress_at(x,y,z))[:2,:2]
        if not np.isfinite(stress).all():raise ValueError('Nonfinite plate field')
        n+=stress*w*thickness/2
        m+=stress*(z-thickness/2)*w*thickness/2
    values,vectors=np.linalg.eigh(m)
    k=int(np.argmax(np.abs(values)))
    return {'x_mm':float(x),'y_mm':float(y),'membrane_N_per_mm':n.tolist(),
            'moment_Nmm_per_mm':m.tolist(),'principal_moments_Nmm_per_mm':values.tolist(),
            'max_abs_principal_moment_Nmm_per_mm':float(abs(values[k])),
            'principal_direction_degrees':float(np.degrees(np.arctan2(vectors[1,k],vectors[0,k]))),
            'quadrature_order':order,'qualified_for_design':False}


class PlateField:
    """Gmsh supplies element location, not a second analysis connectivity.

    The original MSH is only used to locate a tetrahedron and natural coordinates.
    Actual split nodes and displacements ALWAYS come from the analysis model/FRD.
    """
    def __init__(self,model,frd,msh):
        self.model=model;self.msh=str(msh)
        self.nodes={int(n):np.asarray(xyz) for n,xyz in model['nodes'].items()}
        self.elements={int(e):conn for e,conn in model['elements'].items()}
        self.plate=set(model['sets']['PLATE']);self.disp=frd_nodal(frd,'DISP')
        local=model['input']['local'];self.E=local['steel_E'];self.nu=local['steel_nu']
    def __enter__(self):
        import gmsh
        if gmsh.isInitialized():raise RuntimeError('Use an isolated Gmsh process')
        gmsh.initialize();gmsh.option.setNumber('General.Terminal',0)
        try:gmsh.open(self.msh)
        except Exception:gmsh.finalize();raise
        self.gmsh=gmsh;return self
    def __exit__(self,*args):self.gmsh.finalize()
    def in_element(self,eid,point):
        ids=self.elements[eid]
        return elastic_stress([self.nodes[n] for n in ids],[self.disp[n] for n in ids],point,self.E,self.nu)
    def __call__(self,x,y,z):
        eid,kind,_,u,v,w=self.gmsh.model.mesh.getElementByCoordinates(x,y,z,dim=3,strict=True)
        if kind!=11 or eid not in self.plate:raise ValueError('Point is not within the base plate')
        return self.in_element(eid,np.array([u,v,w]))
    def check_gauss(self,dat,*,sample_count=30):
        stresses=read_stresses(dat);ids=sorted(self.plate)
        chosen=[ids[i] for i in np.linspace(0,len(ids)-1,min(sample_count,len(ids)),dtype=int)]
        errors=[];reference=[]
        for eid in chosen:
            for point,s in zip(POINTS,stresses[eid]):
                tensor=s[np.array([[0,3,4],[3,1,5],[4,5,2]])]
                errors.append(float(np.linalg.norm(self.in_element(eid,point)-tensor)))
                reference.append(float(np.linalg.norm(tensor)))
        return {'sampled_elements':len(chosen),'max_stress_difference_MPa':max(errors),
                'difference_over_max_sampled_stress':max(errors)/max(max(reference),1e-12),
                'source':'FRD displacements compared with independently printed integration-point stresses',
                'qualified_for_design':False}
