"""Isolate quadratic solid contact in a small, analytically known problem.

Two prismatic blocks in uniform compression, with Poisson ratio zero so the
end restraints do not alter the one-dimensional exact solution. These are
synthetic numerical-test properties, never defaults for an actual base.
"""
import argparse
from itertools import permutations,product
import json
import os
from pathlib import Path
import re
import subprocess
import numpy as np

from .deck import TET_FACES


def compare_output(dat,log,result):
    """Compare with the exact series-bar solution, including penalty compliance.

    The tolerance below is for a numerical regression against an exact answer
    and six-digit printed output. It is not a structural acceptance criterion.
    """
    lines=dat.splitlines()
    start=max(i for i,s in enumerate(lines) if 'displacements (vx,vy,vz) for set TOP' in s)
    displacements=[]
    for s in lines[start+1:]:
        words=s.split()
        if len(words)==4 and words[0].isdigit():displacements.append(-float(words[3]))
        elif displacements:break
    index=max(i for i,s in enumerate(lines) if 'total force (fx,fy,fz) for set BOTTOM' in s)
    reaction=next([float(v) for v in s.split()] for s in lines[index+1:] if s.strip())
    if not displacements or len(reaction)!=3 or not np.isfinite([*displacements,*reaction]).all():
        raise ValueError('Missing or non-finite patch results')
    exact=result['exact_downward_displacement_mm']
    predicted=exact
    if result['method']=='penalty':
        stiffness=result.get('penalty_stiffness_N_per_mm3')
        if stiffness is None:
            match=re.search(r'K must\s+be strictly positive\s+the following default will be used:\s+([\d.Ee+-]+)',log)
            if not match:raise ValueError('Penalty stiffness was not identified in the actual solver log')
            stiffness=float(match[1])
        if stiffness<=0:raise ValueError('Invalid penalty stiffness')
        result['penalty_stiffness_N_per_mm3']=stiffness
        predicted+=result['pressure_MPa']/stiffness
    mean=float(np.mean(displacements))
    result.update(mean_downward_displacement_mm=mean,
                  downward_displacement_range_mm=[min(displacements),max(displacements)],
                  reaction_N=reaction,expected_with_contact_compliance_mm=predicted,
                  deviation_from_exact_hard_contact_percent=100*(mean-exact)/exact,
                  matches_analytical_patch=bool(
                      np.allclose(displacements,predicted,rtol=1e-5,atol=1e-10) and
                      np.allclose(reaction,[0.,0.,result['force_N']],rtol=1e-5,atol=1e-5)))


def make_input(contact_method, *, physical_gap=0., clearance_override=None, friction_coefficient=.45,normal_penalty=None,initial_increment=.25):
    if contact_method not in ('mortar','penalty'):raise ValueError('Unknown contact method')
    if not np.isfinite([physical_gap,friction_coefficient]).all() or min(physical_gap,friction_coefficient)<0:
        raise ValueError('Nonnegative finite gap and friction required')
    if clearance_override is not None and (not np.isfinite(clearance_override) or clearance_override<0):
        raise ValueError('Nonnegative finite contact clearance required')
    if normal_penalty is not None and (contact_method!='penalty' or not np.isfinite(normal_penalty) or normal_penalty<=0):
        raise ValueError('Positive finite penalty stiffness requires penalty contact')
    if not np.isfinite(initial_increment) or not 0<initial_increment<=1:
        raise ValueError('Initial increment must be in (0,1]')
    nodes={};elements={};sets={};maps={}
    width=50.;plate_t=5.;grout_t=10.;force=10000.
    e_plate=200000.;e_grout=30000.
    def node(xyz,body):
        key=(body,*xyz)
        if key not in maps:
            n=len(nodes)+1;maps[key]=n;nodes[n]=np.array(xyz,dtype=float)
        return maps[key]
    for body,zmin,height in [('PLATE',physical_gap,plate_t),('GROUT',-grout_t,grout_t)]:
        sets[body]=[]
        for i,j,k in product(range(4),range(4),range(2)):
            for order in permutations(range(3)):
                offsets=[np.zeros(3)];step=np.zeros(3)
                for axis in order:
                    step=step.copy();step[axis]+=1;offsets.append(step)
                pts=[(np.array([i,j,k])+o)*np.array([width/4,width/4,height/2])+
                     np.array([0.,0.,zmin]) for o in offsets]
                if np.linalg.det(np.array([p-pts[0] for p in pts[1:]]).T)<0:
                    pts[1],pts[2]=pts[2],pts[1]
                nn=[node(tuple(p),body) for p in pts]
                nn.extend(node(tuple((pts[a]+pts[b])/2),body)
                          for a,b in ((0,1),(1,2),(2,0),(0,3),(1,3),(2,3)))
                eid=len(elements)+1;elements[eid]=nn;sets[body].append(eid)
    faces={}
    for name,body,z in [('TOP','PLATE',physical_gap+plate_t),('SLAVE','PLATE',physical_gap),
                        ('MASTER','GROUT',0.),('BOTTOM','GROUT',-grout_t)]:
        faces[name]=[(eid,side) for eid in sets[body] for side,ii in enumerate(TET_FACES,1)
                     if all(abs(nodes[elements[eid][j]][2]-z)<1e-10 for j in ii)]
    top=sorted(n for n,xyz in nodes.items() if xyz[2]==physical_gap+plate_t)
    bottom=sorted(n for n,xyz in nodes.items() if xyz[2]==-grout_t)
    lines=['*HEADING','Synthetic C3D10 uniform-contact patch; N mm MPa','*NODE']
    lines.extend(str(n)+','+','.join(map(str,xyz)) for n,xyz in nodes.items())
    lines.append('*ELEMENT,TYPE=C3D10,ELSET=ALL')
    lines.extend(str(eid)+','+','.join(map(str,nn)) for eid,nn in elements.items())
    for name,ids in sets.items():
        lines.append('*ELSET,ELSET='+name)
        lines.extend(','.join(map(str,ids[i:i+16])) for i in range(0,len(ids),16))
    for name,ids in [('TOP',top),('BOTTOM',bottom)]:
        lines.append('*NSET,NSET='+name)
        lines.extend(','.join(map(str,ids[i:i+16])) for i in range(0,len(ids),16))
    for name,rows in faces.items():
        lines.append('*SURFACE,NAME='+name)
        lines.extend(f'{eid},S{side}' for eid,side in rows)
    for name,e in [('PLATE',e_plate),('GROUT',e_grout)]:
        lines.extend(['*MATERIAL,NAME='+name,'*ELASTIC',f'{e},0.',
                      f'*SOLID SECTION,ELSET={name},MATERIAL={name}'])
    lines.extend(['*BOUNDARY','BOTTOM,1,3','TOP,1,2',
                  '*CONTACT PAIR,INTERACTION=CONTACT,TYPE='+('MORTAR' if contact_method=='mortar' else 'SURFACE TO SURFACE'),
                  'SLAVE,MASTER','*SURFACE INTERACTION,NAME=CONTACT'])
    if contact_method=='penalty':
        if normal_penalty is None:lines.append('*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=HARD')
        else:lines.extend(['*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR',str(normal_penalty)])
    if friction_coefficient:lines.extend(['*FRICTION',str(friction_coefficient)])
    if clearance_override is not None:
        lines.append(f'*CLEARANCE,MASTER=MASTER,SLAVE=SLAVE,VALUE={clearance_override}')
    static='*STATIC,SOLVER=SPOOLES'+(',DIRECT' if initial_increment==1. else '')
    lines.extend(['*STEP,NLGEOM=NO,INC=100',static,f'{initial_increment},1.,1e-6,{initial_increment}','*DLOAD'])
    lines.extend(f'{eid},P{side},{force/width**2}' for eid,side in faces['TOP'])
    lines.extend(['*NODE PRINT,NSET=TOP,FREQUENCY=999','U',
                  '*NODE PRINT,NSET=BOTTOM,TOTALS=YES,FREQUENCY=999','RF',
                  '*SECTION PRINT,SURFACE=SLAVE,NAME=SLAVE,FREQUENCYF=999','SOF',
                  '*NODE FILE,FREQUENCY=999','U,RF','*EL FILE,FREQUENCY=999','S','*END STEP'])
    exact=force/width**2*(plate_t/e_plate+grout_t/e_grout)+(physical_gap if clearance_override is None else clearance_override)
    return '\n'.join(lines)+'\n',{'force_N':force,'pressure_MPa':force/width**2,
                                  'exact_downward_displacement_mm':exact,
                                  'nodes':len(nodes),'elements':len(elements),
                                  'physical_gap_mm':physical_gap,'clearance_override_mm':clearance_override,
                                  'penalty_stiffness_N_per_mm3':normal_penalty,
                                  'initial_increment':initial_increment,
                                  'qualified_for_design':False}


def check(executable,output_dir,library_dir=None,*,current_contact=False):
    executable=Path(executable).resolve();output_dir=Path(output_dir).resolve()
    env=os.environ.copy();env['OMP_NUM_THREADS']='2'
    if library_dir:env['LD_LIBRARY_PATH']=str(Path(library_dir).resolve())+(':'+env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
    results=[]
    cases=[(method,method,{}) for method in ('mortar','penalty')]
    if current_contact:
        cases=[(f'penalty_k{int(k)}_gap{int(gap)}','penalty',dict(
            physical_gap=gap,clearance_override=0.,friction_coefficient=0.,normal_penalty=k,initial_increment=1.))
            for k in (1e6,1e7) for gap in (0.,2.)]
    for label,method,options in cases:
        p=output_dir/label;p.mkdir(parents=True,exist_ok=True)
        inp,result=make_input(method,**options);(p/'patch.inp').write_text(inp)
        for ext in ('dat','frd','sta'):
            f=p/('patch.'+ext)
            if f.exists():f.unlink()
        with (p/'patch.log').open('w') as log:
            try:
                run=subprocess.run([str(executable),'-i','patch'],cwd=p,env=env,
                                   stdout=log,stderr=subprocess.STDOUT,timeout=40)
                result['returncode']=run.returncode
            except subprocess.TimeoutExpired:result['timeout']=True
        text=(p/'patch.log').read_text(errors='replace')
        sta=(p/'patch.sta').read_text() if (p/'patch.sta').exists() else ''
        rows=[r.split() for r in sta.splitlines() if re.match(r'^\s*\d+\s+\d+\s+',r)]
        result['method']=method
        result['completed']=bool(result.get('returncode')==0 and '*ERROR' not in text and
                                 rows and float(rows[-1][4])==1.)
        result['diagnostic_only']=True
        if result['completed']:compare_output((p/'patch.dat').read_text(),text,result)
        results.append(result)
    (output_dir/'summary.json').write_text(json.dumps(results,indent=2))
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable',required=True)
    parser.add_argument('--output-dir',required=True)
    parser.add_argument('--library-dir')
    parser.add_argument('--current-contact',action='store_true')
    args=parser.parse_args()
    results=check(args.executable,args.output_dir,args.library_dir,current_contact=args.current_contact)
    print(json.dumps(results,indent=2))
    raise SystemExit(0 if all(r['completed'] and r.get('matches_analytical_patch') for r in results) else 1)
