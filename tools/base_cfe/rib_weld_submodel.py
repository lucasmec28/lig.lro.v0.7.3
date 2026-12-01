"""Local C3D10 model of a central rib fillet, driven by an equilibrated R04 solution."""
import argparse
import hashlib
import json
import math
import os
import subprocess
from pathlib import Path

import gmsh
import numpy as np

from .contact_actions import read_pairs
from .deck import TET_FACES
from .inspect_current import verified_run
from .plane_cuts import SectionField
from .results import frd_nodal
from .rod_cut import RodCut, shape
from .section_study import plate_window


def mesh(side, length, half_rib, thickness, width, height, leg, size):
    """Mesh the positive-y half. Release bearing surfaces under the rib with a fillet."""
    gmsh.initialize()
    try:
        gmsh.option.setNumber('General.Terminal', 0)
        gmsh.option.setNumber('General.NumThreads', 1)
        gmsh.model.add('rib_foot')
        occ = gmsh.model.occ
        # Each wing starts at the outer flange face of the 80 mm test column.
        xmin = 40. if side == 1 else -40.-length
        bodies = {'plate': occ.addBox(xmin, 0., 0., length, width, thickness),
                  'rib': occ.addBox(xmin, 0., thickness, length, half_rib, height)}
        if leg:
            points = [occ.addPoint(xmin, half_rib+y, thickness+z) for y,z in ((0,0),(leg,0),(0,leg))]
            lines = [occ.addLine(p,points[(i+1)%3]) for i,p in enumerate(points)]
            face = occ.addPlaneSurface([occ.addCurveLoop(lines)])
            bodies['fillet'] = next(i for d,i in occ.extrude([(2,face)],length,0,0) if d==3)
        tags = [(3,i) for i in bodies.values()]
        _, mapping = occ.fragment(tags[:1],tags[1:])
        occ.synchronize()
        gmsh.option.setNumber('Mesh.MeshSizeMin', size)
        gmsh.option.setNumber('Mesh.MeshSizeMax', size)
        gmsh.model.mesh.generate(3)
        gmsh.model.mesh.setOrder(2)
        tags,coords,_ = gmsh.model.mesh.getNodes()
        nodes = dict(zip(map(int,tags), np.asarray(coords).reshape(-1,3)))
        elements, groups, bearing = {}, {}, {'plate':[], 'rib':[]}
        duplicates = {}
        last_original = int(max(tags))
        for name, volumes in zip(bodies, mapping):
            group = []
            for dim,volume in volumes:
                types,etags,conn = gmsh.model.mesh.getElements(dim,volume)
                if list(types) != [11]:
                    raise ValueError('Expected quadratic tetrahedra')
                for eid,row in zip(etags[0],np.asarray(conn[0]).reshape(-1,10)):
                    ids = [int(row[i]) for i in (0,1,2,3,4,5,6,7,9,8)]
                    xyz = np.array([nodes[n] for n in ids])
                    if leg and name in bearing:
                        for face_id,face in enumerate(TET_FACES,1):
                            face_xyz = xyz[list(face)]
                            if np.all(abs(face_xyz[:,2]-thickness)<1e-7) and max(face_xyz[:,1]) <= half_rib+1e-7:
                                bearing[name].append((int(eid),face_id))
                        if name == 'rib':
                            for i,(n,(_,y,z)) in enumerate(zip(ids,xyz)):
                                if abs(z-thickness)<1e-7 and y<half_rib-1e-7:
                                    if n not in duplicates:
                                        new = len(duplicates)+last_original+1
                                        duplicates[n] = new
                                        nodes[new] = nodes[n]
                                    ids[i] = duplicates[n]
                    elements[int(eid)] = ids
                    group.append(int(eid))
            groups[name] = group
        if leg and (not bearing['rib'] or len(bearing['rib'])!=len(bearing['plate'])):
            raise ValueError('Unmatched rib–plate contact patch')
        return nodes,elements,groups,bearing
    finally:
        gmsh.finalize()


def boundary_data(parent, disp, nodes, side, width, height, thickness):
    """Interpolate the parent displacement on cuts, preserving traction-free faces."""
    groups = {}
    symmetry = []
    for n,(x,y,z) in nodes.items():
        if abs(y)<1e-7:
            symmetry.append(n)
        if abs(z)<1e-7 or abs(y-width)<1e-7:
            source = 'PLATE'
        elif abs(abs(x)-40)<1e-7:
            source = 'PLATE' if z<=thickness+1e-7 else ('FLANGE2' if side==1 else 'FLANGE1')
        elif abs(z-thickness-height)<1e-7:
            source = 'NA2' if side==1 else 'NA1'
        else:
            continue
        groups.setdefault(source,{}).setdefault(round(z,8),[]).append(n)
    values = {}
    for source,levels in groups.items():
        rows = [parent['elements'][str(e)] for e in parent['sets'][source]]
        xyz = np.array([[parent['nodes'][str(n)] for n in row] for row in rows])
        u = np.array([[disp[n] for n in row] for row in rows])
        for z,ids in levels.items():
            field = RodCut(xyz,u,[0.,0.,z],200000.,.3)
            for start in range(0,len(ids),128):
                chunk = ids[start:start+128]
                p = np.array([nodes[n] for n in chunk])
                found,natural = field.locate(p)
                if min(found)<0:
                    raise ValueError(f'Cut node outside parent {source}: {p[found<0][0]}')
                weights,_ = shape(natural)
                values.update(zip(chunk,np.einsum('ij,ijk->ik',weights,field.u[found])))
    return values,set(symmetry)


def solve(directory, executable, library_dir, nodes, elements, bearing, values, symmetry, E, nu):
    lines = ['*HEADING','Elastic rib weld submodel','*NODE']
    lines.extend(f'{n},{x:.12g},{y:.12g},{z:.12g}' for n,(x,y,z) in nodes.items())
    lines.append('*ELEMENT,TYPE=C3D10,ELSET=STEEL')
    lines.extend(str(e)+','+','.join(map(str,row)) for e,row in elements.items())
    lines.extend(['*MATERIAL,NAME=STEEL','*ELASTIC',f'{E},{nu}','*SOLID SECTION,ELSET=STEEL,MATERIAL=STEEL'])
    if bearing['rib']:
        for name,facets in bearing.items():
            lines.append('*SURFACE,NAME='+name)
            lines.extend(f'{e},S{f}' for e,f in facets)
        lines.extend(['*CONTACT PAIR,INTERACTION=BED,TYPE=SURFACE TO SURFACE','rib,plate',
                      '*SURFACE INTERACTION,NAME=BED','*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR','1000000.'])
    lines.extend(['*STEP,NLGEOM=NO,INC=100','*STATIC','1.,1.,0.000001,1.','*BOUNDARY'])
    lines.extend(f'{n},2,2,0.' for n in sorted(symmetry))
    for n,v in values.items():
        for i,ui in enumerate(v,1):
            if i!=2 or n not in symmetry:
                lines.append(f'{n},{i},{i},{ui:.12g}')
    lines.extend(['*NODE FILE,FREQUENCY=999','U,RF'])
    if bearing['rib']:
        lines.extend(['*CONTACT PRINT,SLAVE=rib,MASTER=plate','CF'])
    lines.append('*END STEP')
    directory.mkdir(parents=True,exist_ok=False)
    deck=directory/'weld.inp'
    deck.write_text('\n'.join(lines)+'\n')
    env=dict(os.environ,OMP_NUM_THREADS='1',CCX_NPROC_RESULTS='1')
    if library_dir:
        env['LD_LIBRARY_PATH']=str(library_dir)
    version=subprocess.run([str(executable),'-v'],env=env,capture_output=True,text=True,timeout=20)
    if 'Version 2.24' not in version.stdout:
        raise ValueError('Expected CalculiX 2.24')
    with (directory/'solver.log').open('w') as log:
        subprocess.run([str(executable),'-i','weld'],cwd=directory,env=env,stdout=log,
                       stderr=subprocess.STDOUT,timeout=1800,check=True)
    final=(directory/'weld.sta').read_text().splitlines()[-1].split()
    if float(final[4])!=1. or '*ERROR' in (directory/'solver.log').read_text():
        raise ValueError('Incomplete local solution')
    return frd_nodal(directory/'weld.frd','DISP')


def reaction_balance(directory, nodes, prescribed, symmetry, center):
    rf = frd_nodal(directory/'weld.frd','FORC')
    ids = sorted(set(prescribed) | symmetry)
    forces = np.array([rf[n] if n in prescribed else [0.,rf[n][1],0.] for n in ids])
    moments = np.cross(np.array([nodes[n] for n in ids])-center, forces)
    errors = [np.linalg.norm(v.sum(axis=0))/np.linalg.norm(v,axis=1).sum() for v in (forces,moments)]
    if not np.isfinite(errors).all() or max(errors)>1e-5:
        raise ValueError('The reactions of the cut model do not balance')
    return dict(force_residual_N=forces.sum(axis=0).tolist(),moment_residual_Nmm=moments.sum(axis=0).tolist(),
                normalized_force=errors[0],normalized_moment=errors[1])


def study(parent_dir, directory, executable, library_dir, side, leg, h, width=18., height=12.):
    run,parent=verified_run(parent_dir)
    c=parent['input']['base']['connection']
    local=parent['input']['local']
    if leg is None:
        leg=c.get('rib_fillet_leg')
        if leg is None:
            raise ValueError('Informe a perna no projeto ou no caso de teste.')
    t,e,L=c['tp'],c['stiffener_t']/2,(local['plate_length']-c['column']['d'])/2
    if (not parent['symmetry_y'] or c['column']['d']!=80. or c['stiffener_detail']!='both'
            or not all(map(math.isfinite,(leg,h,width,height))) or side not in (-1,1) or not 0<=leg<min(width-e,height)
            or not 0<h<=height or not 0<height<c['stiffener_flat']):
        raise ValueError('Unsupported central rib study geometry')
    nodes,elements,groups,bearing=mesh(side,L,e,t,width,height,leg,h)
    b,sym=boundary_data(parent,frd_nodal(parent_dir/'base.frd','DISP'),nodes,side,width,height,t)
    E,nu=local['steel_E'],local['steel_nu']
    u=solve(directory,executable,library_dir,nodes,elements,bearing,b,sym,E,nu)
    if not set(b)<=set(u) or max(np.linalg.norm(u[n]-b[n]) for n in b)>1e-5:
        raise ValueError('Inconsistent mapped boundary displacements')
    def field(group,transform):
        conn=[elements[i] for i in groups[group]]
        xyz=np.array([[nodes[n] for n in row] for row in conn])
        dis=np.array([[u[n] for n in row] for row in conn])
        return SectionField(xyz@transform.T,dis@transform.T,E,nu)
    plate=field('plate',np.eye(3))
    lo,hi=sorted((side*40.,side*(40.+L)))
    cuts={}
    for y in sorted({e-2.,e-1.,e,e+1.,e+2.,e+leg}):
        cuts[f'{y:g}']=plate_window(plate,1,y,lo,hi,t)
    throat=None
    if leg:
        # In the (y,z) section the geometric throat follows z-t = y-e.
        # Rotate to a right-handed basis with its second axis normal to that plane.
        cs=1/math.sqrt(2)
        rotation=np.array([[1.,0.,0.],[0.,cs,-cs],[0.,cs,cs]])
        weld=field('fillet',rotation)
        center=rotation@np.array([side*(40.+L/2), e+leg/4,t+leg/4])
        throat={}
        for face in ('minus','plus'):
            cut=weld.cut(1,center[1],center,side=face)
            if not np.isclose(cut['area_mm2'],L*leg*cs,rtol=1e-6):
                raise ValueError('Incomplete throat')
            force=rotation.T@np.array(cut['force_N'])
            throat[face]=dict(area_mm2=cut['area_mm2'],force_N=force.tolist(),
                              resultant_mean_MPa=np.linalg.norm(force)/cut['area_mm2'])
    balance=reaction_balance(directory,nodes,b,sym,[(lo+hi)/2,0.,t])
    contact=(read_pairs(directory/'weld.dat',[('RIB','PLATE')])[('RIB','PLATE')].tolist() if leg else None)
    def digest(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    return dict(side=side,leg_mm=leg,mesh_mm=h,width_mm=width,height_mm=height,
                nodes=len(nodes),elements=len(elements),parent_model_sha256=run['model_sha256'],
                parent_output_sha256=run['output_sha256']['frd'],solver_sha256=digest(executable),
                input_sha256=digest(directory/'weld.inp'),output_sha256=digest(directory/'weld.frd'),
                plate_cuts=cuts,throat=throat,reactions=balance,contact_on_half_rib_N_Nmm=contact,complete_load=True,qualified_for_design=False)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('parent_dir',type=Path)
    p.add_argument('directory',type=Path)
    p.add_argument('--executable',type=Path,required=True)
    p.add_argument('--library-dir',type=Path)
    p.add_argument('--side',type=int,choices=(-1,1),required=True)
    p.add_argument('--leg',type=float,help='Test override in mm. Zero selects the bonded reference without a fillet.')
    p.add_argument('--size',type=float,required=True)
    p.add_argument('--width',type=float,default=18.)
    p.add_argument('--height',type=float,default=12.)
    args=p.parse_args()
    out=study(args.parent_dir,args.directory,args.executable,args.library_dir,args.side,args.leg,args.size,args.width,args.height)
    (args.directory/'study.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
