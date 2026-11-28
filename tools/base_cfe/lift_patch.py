"""Small synthetic solid-anchor assembly to diagnose separation and contact.

Rectangular rods and welded square heads deliberately simplify the geometry.
This fixture is not a project detail, a DG1 benchmark, or a resistance check.
All parts remain quadratic elastic solids; rod ends are tied to the footing.
"""
import argparse
from hashlib import sha256
from itertools import permutations, product
import json
import os
from pathlib import Path
import re
import subprocess
import time

import numpy as np
from .deck import TET_FACES
from .results import lift_summary


def make_input(method='mortar', case='tension', *, symmetry_y=False):
    if method not in ('mortar','penalty','open'):raise ValueError('Unknown contact diagnostic')
    if case not in ('tension','rocking'):raise ValueError('Unknown load case')
    xx=[-70,-60,-50,-40,-30,-20,0,20,30,40,50,60,70]
    yy=[-50,-30,-20,-10,0,10,20,30,50]
    zz=[-40,-30,-20,-10,0,5,10,15,20]
    if symmetry_y:yy=[v for v in yy if v>=0]
    nodes={};elements={};sets={};lookup={}
    def node(xyz,body):
        key=(body,*xyz)
        if key not in lookup:
            tag=len(nodes)+1;lookup[key]=tag;nodes[tag]=np.asarray(xyz,dtype=float)
        return lookup[key]
    def part(x,y,z):
        rod=next((i for i,cx in enumerate((-40,40),1) if abs(x-cx)<10 and abs(y)<10),None)
        hole=any(abs(x-cx)<20 and abs(y)<20 for cx in (-40,40))
        head=next((i for i,cx in enumerate((-40,40),1) if abs(x-cx)<30 and abs(y)<30),None)
        if z<0:
            if rod and z>-30:return 'A'+str(rod),'STEEL'
            return 'FOOTING' if z<-20 else 'GROUT','CEMENT'
        if z<10 and not hole:return 'PLATE','STEEL'
        if rod:return 'A'+str(rod),'STEEL'
        if z>=10 and head:return 'HEAD'+str(head),'STEEL'
        return None
    for i,j,k in product(range(len(xx)-1),range(len(yy)-1),range(len(zz)-1)):
        low=np.array([xx[i],yy[j],zz[k]],float)
        step=np.array([xx[i+1],yy[j+1],zz[k+1]],float)-low
        body=part(*(low+step/2))
        if body is None:continue
        name,domain=body;sets.setdefault(name,[])
        for order in permutations(range(3)):
            offsets=[np.zeros(3)];offset=np.zeros(3)
            for axis in order:
                offset=offset.copy();offset[axis]+=1;offsets.append(offset)
            pts=[low+q*step for q in offsets]
            if np.linalg.det(np.array([p-pts[0] for p in pts[1:]]).T)<0:pts[1],pts[2]=pts[2],pts[1]
            conn=[node(tuple(p),domain) for p in pts]
            conn.extend(node(tuple((pts[a]+pts[b])/2),domain) for a,b in ((0,1),(1,2),(2,0),(0,3),(1,3),(2,3)))
            eid=len(elements)+1;elements[eid]=conn;sets[name].append(eid)
    faces={}
    def plane(name,parts,z,filter_xy=lambda x,y:True):
        faces[name]=[(eid,side) for p in parts for eid in sets[p] for side,ii in enumerate(TET_FACES,1)
                     if all(abs(nodes[elements[eid][q]][2]-z)<1e-10 for q in ii)
                     and filter_xy(*np.mean([nodes[elements[eid][q]][:2] for q in ii],axis=0))]
    plane('SLAVE',['PLATE'],0)
    plane('MASTER',['GROUT'],0)
    plane('LOADED',['PLATE'],10,lambda x,y:abs(x)<20 and abs(y)<20)
    plane('BOTTOM',['FOOTING'],-40)
    for i,cx in enumerate((-40,40),1):
        plane('A'+str(i)+'_BOTTOM',['A'+str(i)],-30)
        plane('A'+str(i)+'_CONCRETE',['FOOTING'],-30,lambda x,y:abs(x-cx)<10 and abs(y)<10)
    if any(not v for v in faces.values()):raise ValueError('Missing diagnostic surface')
    lines=['*HEADING','Synthetic anchored lift patch; N mm MPa; NOT a design model','*NODE,NSET=ALL_NODES']
    lines.extend(str(n)+','+','.join(map(str,xyz)) for n,xyz in nodes.items())
    lines.append('*ELEMENT,TYPE=C3D10,ELSET=ALL')
    lines.extend(str(eid)+','+','.join(map(str,nn)) for eid,nn in elements.items())
    sets['STEEL']=sorted(e for name,ids in sets.items() if name not in ('GROUT','FOOTING') for e in ids)
    for name,ids in sets.items():
        lines.append('*ELSET,ELSET='+name)
        lines.extend(','.join(map(str,ids[i:i+16])) for i in range(0,len(ids),16))
    for name,e,nu in [('STEEL',200000,.3),('GROUT',33000,.2),('FOOTING',27000,.2)]:
        lines.extend(['*MATERIAL,NAME='+name,'*ELASTIC',f'{e},{nu}',f'*SOLID SECTION,ELSET={name},MATERIAL={name}'])
    for name,rows in faces.items():
        lines.append('*SURFACE,NAME='+name);lines.extend(f'{eid},S{side}' for eid,side in rows)
    fixed=sorted(n for (body,*xyz),n in lookup.items() if body=='CEMENT' and xyz[2]==-40)
    lines.append('*NSET,NSET=FIXED')
    lines.extend(','.join(map(str,fixed[i:i+16])) for i in range(0,len(fixed),16))
    lines.extend(['*BOUNDARY','FIXED,1,3'])
    for i in (1,2):lines.extend([f'*TIE,NAME=A{i},ADJUST=NO',f'A{i}_BOTTOM,A{i}_CONCRETE'])
    if symmetry_y:
        tied={n for (body,*xyz),n in lookup.items() if body=='STEEL' and xyz[2]==-30}
        sym=sorted(n for n,xyz in nodes.items() if xyz[1]==0 and n not in tied and n not in fixed)
        lines.append('*NSET,NSET=SYMMETRY')
        lines.extend(','.join(map(str,sym[i:i+16])) for i in range(0,len(sym),16))
        lines.extend(['*BOUNDARY','SYMMETRY,2,2'])
    if method!='open':
        lines.extend(['*CONTACT PAIR,INTERACTION=BED,TYPE='+('MORTAR' if method=='mortar' else 'SURFACE TO SURFACE'),
                      'SLAVE,MASTER','*SURFACE INTERACTION,NAME=BED'])
        if method=='penalty':lines.append('*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=HARD')
        lines.extend(['*FRICTION','0.45'])
    force,moment=(10000.,0.) if case=='tension' else (-20000.,800000.)
    loads={};area=40.*40.;inertia=40.*40.**3/12
    edges=((0,1),(1,2),(2,0),(0,3),(1,3),(2,3))
    quadrature=[((1/3,1/3,1/3),-27/48),((.6,.2,.2),25/48),((.2,.6,.2),25/48),((.2,.2,.6),25/48)]
    edge_nodes={frozenset(edge):4+i for i,edge in enumerate(edges)}
    def face_conn(eid,side):
        corners=TET_FACES[side-1]
        mids=[edge_nodes[frozenset((corners[a],corners[b]))] for a,b in ((0,1),(1,2),(2,0))]
        return [elements[eid][i] for i in (*corners,*mids)]
    slave_nodes=sorted({n for eid,side in faces['SLAVE'] for n in face_conn(eid,side)})
    for eid,side in faces['LOADED']:
        conn=face_conn(eid,side);xyz=np.array([nodes[n] for n in conn])
        a=np.linalg.norm(np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0]))/2
        for (l1,l2,l3),weight in quadrature:
            shape=np.array([l1*(2*l1-1),l2*(2*l2-1),l3*(2*l3-1),4*l1*l2,4*l2*l3,4*l3*l1])
            q=force/area-moment*(shape@xyz[:,0])/inertia
            for n,ni in zip(conn,shape):loads[n]=loads.get(n,0.)+ni*a*weight*q
    actual_force=sum(loads.values());actual_moment=-sum(nodes[n][0]*f for n,f in loads.items())
    fraction=.5 if symmetry_y else 1.
    if not np.allclose([actual_force,actual_moment],fraction*np.array([force,moment]),atol=1e-7):raise ValueError('Load imbalance')
    lines.extend(['*STEP,NLGEOM=NO,INC=100','*STATIC,SOLVER=SPOOLES','.25,1.,1e-6,.25','*CLOAD'])
    lines.extend(f'{n},3,{val:.12g}' for n,val in loads.items() if abs(val)>1e-10)
    lines.extend(['*NODE PRINT,NSET=FIXED,TOTALS=YES,FREQUENCY=999','RF',
                  '*NODE PRINT,NSET=ALL_NODES,FREQUENCY=999','U',
                  '*NODE FILE,FREQUENCY=999','U,RF','*EL FILE,FREQUENCY=999','S'])
    if method!='open':lines.extend(['*CONTACT FILE,FREQUENCY=999','CDIS,CSTR'])
    for name in ('A1_BOTTOM','A2_BOTTOM','SLAVE','LOADED'):
        lines.extend([f'*SECTION PRINT,SURFACE={name},NAME={name},FREQUENCYF=999','SOF'])
    lines.append('*END STEP')
    return '\n'.join(lines)+'\n',{'nodes':{str(n):xyz.tolist() for n,xyz in nodes.items()},
                'elements':len(elements),'force_N':force*fraction,'moment_Nmm':moment*fraction,
                'symmetry_y':symmetry_y,
                'method':method,'case':case,'diagnostic_only':True,'qualified_for_design':False,
                'rod_end_nodes':{str(i):sorted(n for (body,*xyz),n in lookup.items() if body=='STEEL' and xyz[2]==-30 and abs(xyz[0]-cx)<=10 and abs(xyz[1])<=10) for i,cx in enumerate((-40,40),1)},
                'slave_nodes':slave_nodes,
                'contact_node_pairs':[(n,lookup[('CEMENT',*nodes[n])]) for n in slave_nodes]}



def run(executable,output_dir,*,library_dir=None,method='mortar',case='tension',timeout=60,symmetry_y=False):
    p=Path(output_dir).resolve();p.mkdir(parents=True,exist_ok=True)
    inp,meta=make_input(method,case,symmetry_y=symmetry_y);(p/'lift.inp').write_text(inp);(p/'mesh.json').write_text(json.dumps(meta))
    for ext in ('dat','frd','sta','cvg'):
        f=p/('lift.'+ext)
        if f.exists():f.unlink()
    for f in p.glob('lift*Warn*.nam'):f.unlink()
    env=os.environ.copy();env['OMP_NUM_THREADS']='2'
    if library_dir:env['LD_LIBRARY_PATH']=str(Path(library_dir).resolve())
    started=time.monotonic()
    result={k:v for k,v in meta.items() if k not in ('nodes','contact_node_pairs','rod_end_nodes','slave_nodes')}
    result['nodes']=len(meta['nodes']);result['input_sha256']=sha256(inp.encode()).hexdigest()
    result['executable_sha256']=sha256(Path(executable).read_bytes()).hexdigest()
    with (p/'lift.log').open('w') as log:
        try:
            proc=subprocess.run([str(Path(executable).resolve()),'-i','lift'],cwd=p,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
            result['returncode']=proc.returncode
        except subprocess.TimeoutExpired:result['timeout']=True
    log=(p/'lift.log').read_text(errors='replace');sta=(p/'lift.sta').read_text() if (p/'lift.sta').exists() else ''
    rows=[r.split() for r in sta.splitlines() if re.match(r'^\s*\d+\s+\d+\s+',r)]
    result['completed']=bool(result.get('returncode')==0 and '*ERROR' not in log and rows and abs(float(rows[-1][4])-1)<1e-9 and not list(p.glob('*WarnNodeMissMasterIntersect.nam')))
    result['elapsed_seconds']=time.monotonic()-started
    if result['completed']:result.update(lift_summary(p,meta))
    (p/'summary.json').write_text(json.dumps(result,indent=2));return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable',required=True);parser.add_argument('--library-dir');parser.add_argument('--output-dir',required=True)
    parser.add_argument('--method',choices=['mortar','penalty','open'],default='mortar')
    parser.add_argument('--symmetry-y',action='store_true')
    parser.add_argument('--case',choices=['tension','rocking'],default='tension');parser.add_argument('--timeout',type=int,default=60)
    a=parser.parse_args();result=run(a.executable,a.output_dir,library_dir=a.library_dir,method=a.method,case=a.case,timeout=a.timeout,symmetry_y=a.symmetry_y)
    print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['completed'] and result.get('numerically_equilibrated') else 1)
