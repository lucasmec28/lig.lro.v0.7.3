"""Physical midsurfaces, real holes, and explicit offset connections."""
import math
import numpy as np
from .kernel import shape, derivatives, quadrature


class Mesher:
    def __init__(self):self.faces=[]

    def face(self,name,points,t,holes=()):
        self.faces.append((name,points,t,holes))

    def generate(self,system,size):
        import gmsh
        if gmsh.isInitialized():raise RuntimeError('Mesh in an isolated process')
        gmsh.initialize()
        groups={}
        try:
            gmsh.option.setNumber('General.Terminal',0)
            gmsh.option.setNumber('General.NumThreads',1)
            gmsh.model.add('base_shell')
            occ=gmsh.model.occ;entities=[]
            for name,points,t,holes in self.faces:
                ids=[occ.addPoint(*p) for p in points]
                lines=[occ.addLine(ids[i],ids[(i+1)%len(ids)]) for i in range(len(ids))]
                loops=[occ.addCurveLoop(lines)]
                for x,y,z,r in holes:
                    loops.append(occ.addCurveLoop([occ.addCircle(x,y,z,r)]))
                entities.append((name,occ.addPlaneSurface(loops),t))
            occ.synchronize()
            gmsh.option.setNumber('Mesh.MeshSizeMin',2*size)
            gmsh.option.setNumber('Mesh.MeshSizeMax',2*size)
            gmsh.option.setNumber('Mesh.RecombineAll',1)
            gmsh.option.setNumber('Mesh.RecombinationAlgorithm',1)
            gmsh.option.setNumber('Mesh.SubdivisionAlgorithm',1)
            gmsh.model.mesh.generate(2)
            tags,xyz,_=gmsh.model.mesh.getNodes()
            coordinates=dict(zip(map(int,tags),np.array(xyz).reshape(-1,3)))
            for name,entity,t in entities:
                mapping={};elements=[]
                types,etags,conn=gmsh.model.mesh.getElements(2,entity)
                for ty,tags,nodes in zip(types,etags,conn):
                    if ty!=3:raise ValueError(f'{name}: mesh is not entirely Quad4')
                    for row in np.asarray(nodes).reshape(-1,4):
                        ids=[]
                        for n in row:
                            n=int(n)
                            if n not in mapping:mapping[n]=system.node(coordinates[n])
                            ids.append(mapping[n])
                        system.quad(ids,t,name);elements.append(len(system.elements)-1)
                groups[name]={'nodes':list(mapping.values()),'elements':elements,'thickness':t}
        finally:gmsh.finalize()
        return groups


class Locator:
    def __init__(self,system,group):
        self.system=system
        self.elements=[system.elements[e][0] for e in group['elements']]
        self.xyz=np.array([[system.nodes[n] for n in ids] for ids in self.elements])
        self.minimum=self.xyz.min(1);self.maximum=self.xyz.max(1)

    def find(self,p):
        p=np.asarray(p)
        candidates=np.where(np.all(p>=self.minimum-1e-7,axis=1)&
                            np.all(p<=self.maximum+1e-7,axis=1))[0]
        for i in candidates:
            xyz=self.xyz[i];rs=np.zeros(2)
            for _ in range(15):
                delta=shape(*rs)@xyz-p
                j=derivatives(*rs)@xyz
                step=np.linalg.lstsq(j.T,delta,rcond=None)[0]
                rs-=step
                if np.linalg.norm(step)<1e-11:break
            if max(abs(rs))<=1+1e-7 and np.linalg.norm(shape(*rs)@xyz-p)<1e-6:
                return self.elements[i],shape(*rs)
        raise ValueError(f'MPC target not on the physical master surface: {p}')


def patch_weights(system,group,center,radius):
    """Area-weighted bearing patch, retaining its exact load centroid.

    A distributed force connector, not an infinitely rigid washer. Bearing
    integration area is reported for mesh sensitivity; no nodal stress check.
    """
    weights={};area=0.;count=0
    for e in group['elements']:
        ids,_,_=system.elements[e];xyz=np.array([system.nodes[n] for n in ids])
        for n,a,p in quadrature(xyz):
            if np.linalg.norm(p[:2]-center)<=radius:
                area+=a;count+=1
                for node,w in zip(ids,n):weights[node]=weights.get(node,0.)+a*w
    if count<4 or area<=0:raise ValueError('Bearing patch needs a finer mesh')
    ids=list(weights);w=np.array([weights[n] for n in ids])/area
    xy=np.array([system.nodes[n][:2]-center for n in ids])
    A=np.vstack((np.ones(len(ids)),xy.T))
    correction=np.linalg.solve((A*w)@A.T,np.array([1.,0.,0.]))
    w=w*(A.T@correction)
    if min(w)<-1e-10:raise ValueError('Bearing patch has nonpositive load weights')
    return {6*n+2:float(v) for n,v in zip(ids,w)},area


def published_concrete_stiffness(Ec,nu,h,B,Aeff):
    """Hassan (2022), Eq 3.5 / IDEA concrete-block reference, SI conversion.

    Aeff is EXPLICIT, never silently inferred from a partly lifted base.
    Output N/mm^3. Formula describes the concrete equivalent, not grout.
    """
    if not np.isfinite([Ec,nu,h,B,Aeff]).all() or min(Ec,h,B,Aeff)<=0 or not -1<nu<.5:
        raise ValueError('Invalid foundation parameters')
    k_si=Ec*1e6/((1.65+nu)*math.sqrt(Aeff/1e6))*(1/(h/(.5*B)+.3)+1.)
    return k_si/1e9


def create_base(c,assembly,*,size,bed_k,anchor_length,anchor_sense,shear_model='none'):
    """Diagnostic with N/M and an explicitly selected ideal sticking V path.

    Six ribs are the confirmed actual contours; offsets and holes are retained.
    Equivalent support/anchor properties must be explicit development inputs.
    """
    from .kernel import ShellSystem
    from lro.base_stiffeners import ribs
    errors=c.validate()
    if errors:raise ValueError('; '.join(errors))
    if shear_model not in ('none','ideal_sticking','coulomb_penalty'):raise ValueError('Unknown shear model')
    if c.V!=0 and shear_model=='none':raise ValueError('Select an explicit shear-transfer model; V was not discarded')
    if not assembly.washer_welded:raise ValueError('Seated washer contact is not implemented')
    if min(size,bed_k,anchor_length)<=0:raise ValueError('Positive mesh/stiffness/length required')
    assembly.validate(c)
    system=ShellSystem(c.steel_E,c.steel_nu);mesh=Mesher();p=c.column
    z=c.tp/2;L=c.L;B=c.B;top=c.tp+c.column_height
    mesh.face('PLATE',[(-L/2,-B/2,z),(L/2,-B/2,z),(L/2,B/2,z),(-L/2,B/2,z)],c.tp,
              [(x,y,z,assembly.plate_hole/2) for x,y in c.anchor_coordinates])
    for side in (-1,1):
        x=side*(p.d-p.tf)/2
        mesh.face(f'FLANGE{side}',[(x,-p.bf/2,c.tp),(x,p.bf/2,c.tp),
                     (x,p.bf/2,top),(x,-p.bf/2,top)],p.tf)
    w=(p.d-2*p.tf)/2
    mesh.face('WEB',[(-w,0,c.tp),(w,0,c.tp),(w,0,top),(-w,0,top)],p.tw)
    rib_list=ribs(c)
    for rib in rib_list:
        mesh.face(rib.id,[(rib.x+u*rib.ux,rib.y+u*rib.uy,c.tp+h) for u,h in rib.profile],rib.thickness)
    for i,(x,y) in enumerate(c.anchor_coordinates,1):
        b=c.anchor_washer_side/2;h=c.tp+c.anchor_washer_t/2
        mesh.face(f'WASHER{i}',[(x-b,y-b,h),(x+b,y-b,h),(x+b,y+b,h),(x-b,y+b,h)],
                  c.anchor_washer_t,[(x,y,h,assembly.washer_hole/2)])
    groups=mesh.generate(system,size)
    plate=Locator(system,groups['PLATE'])
    flanges={side:Locator(system,groups[f'FLANGE{side}']) for side in (-1,1)}
    # Bottom welds transmit forces at the top face, with midsurface offsets.
    for name,g in groups.items():
        if name=='PLATE' or name.startswith('WASHER'):continue
        for n in g['nodes']:
            x,y,zz=system.nodes[n]
            if abs(zz-c.tp)<1e-7:
                masters,weights=plate.find((x,y,z));system.tie(n,masters,weights)
            elif name=='WEB' and abs(abs(x)-w)<1e-7:
                side=1 if x>0 else -1
                masters,weights=flanges[side].find((side*(p.d-p.tf)/2,y,zz))
                system.tie(n,masters,weights)
            elif name in {r.id for r in rib_list}:
                rib=next(r for r in rib_list if r.id==name)
                if math.hypot(x-rib.x,y-rib.y)<1e-7:
                    side=1 if rib.x>0 else -1
                    masters,weights=flanges[side].find((side*(p.d-p.tf)/2,y,zz))
                    system.tie(n,masters,weights)
    bearing=[]
    nut_r=math.sqrt(assembly.nut_bearing_area/math.pi+(assembly.washer_hole/2)**2)
    for i,center in enumerate(c.anchor_coordinates,1):
        g=groups[f'WASHER{i}']
        for n in g['nodes']:
            x,y,zz=system.nodes[n]
            if math.hypot(x-center[0],y-center[1])>=assembly.plate_hole/2+1e-6:
                masters,weights=plate.find((x,y,z));system.tie(n,masters,weights)
        weights,area=patch_weights(system,g,np.array(center),nut_r)
        system.spring(f'A{i}',weights,c.steel_E*math.pi*c.rod_pitch_diameter**2/4/anchor_length,anchor_sense)
        bearing.append({'id':f'A{i}','sampled_area_mm2':area,'target_area_mm2':assembly.nut_bearing_area})
    # Lumped positive surface areas; no contact assigned inside bolt holes.
    areas={}
    for e in groups['PLATE']['elements']:
        ids,_,_=system.elements[e];xyz=np.array([system.nodes[n] for n in ids])
        for n,a,_ in quadrature(xyz):
            for node,wgt in zip(ids,n):areas[node]=areas.get(node,0.)+a*wgt
    for n,a in areas.items():system.spring(f'BED{n}',{6*n+2:1.},bed_k*a,'compression',a)
    # Only three in-plane rigid-body gauges, no transverse fictitious support.
    candidates=groups['PLATE']['nodes']
    n0=min(candidates,key=lambda n:np.linalg.norm(system.nodes[n][:2]))
    n1=max(candidates,key=lambda n:abs(system.nodes[n][0]-system.nodes[n0][0]))
    system.fixed.update((6*n0,6*n0+1,6*n1+1))
    system.gauge_fixed={6*n0,6*n0+1,6*n1+1}
    # Consistent top line tractions; coefficients enforce N and M exactly.
    segments=[]
    for name in ('WEB','FLANGE-1','FLANGE1'):
        for e in groups[name]['elements']:
            ids,t,_=system.elements[e]
            for a,b in zip(ids,ids[1:]+ids[:1]):
                if abs(system.nodes[a][2]-top)<1e-7 and abs(system.nodes[b][2]-top)<1e-7:
                    segments.append((a,b,t))
    samples=[]
    for a,b,t in segments:
        pa,pb=system.nodes[a],system.nodes[b];length=np.linalg.norm(pb-pa)
        for q in (-1/math.sqrt(3),1/math.sqrt(3)):
            n=np.array([(1-q)/2,(1+q)/2]);x=n@np.array([pa[0],pb[0]])
            samples.append((a,b,n,x,t*length/2))
    A=sum(v[4] for v in samples);S=sum(v[3]*v[4] for v in samples);I=sum(v[3]**2*v[4] for v in samples)
    ab=np.linalg.solve([[A,S],[S,I]],[-c.N,-(c.M-c.V*c.column_height)])
    for a,b,n,x,weight in samples:
        f=(ab[0]+ab[1]*x)*weight
        system.force(a,(n[0]*c.V*weight/A,0,n[0]*f,0,0,0))
        system.force(b,(n[1]*c.V*weight/A,0,n[1]*f,0,0,0))
    metadata={'type':'development_shell_components','qualified_for_design':False,
              'mesh_size_mm':size,'bed_stiffness_N_mm3':bed_k,'anchor_length_mm':anchor_length,
              'anchor_sense':anchor_sense,'bearing_patches':bearing,'meshed_bed_area_mm2':sum(areas.values()),
              'shear_model':shear_model,'plate_mid_z_mm':z,
              'reference_actions':{'N_N':c.N,'M_Nmm':c.M,'V_N':c.V},
              'limitations':['Contact formulation and friction parameters must be explicitly recorded in the diagnostic',
                  'Equivalent concrete bed stiffness supplied explicitly; grout compliance not included',
                  'Axial anchor connectors; no concrete motion at rod embedment',
                  'Welded washer overlap tied; axial force distributed over nut bearing patch',
                  'Elastic shells; no plastic redistribution, local stability or resistance qualification',
                  'Pynite drilling stabilization separately quantified']}
    return system,groups,metadata
