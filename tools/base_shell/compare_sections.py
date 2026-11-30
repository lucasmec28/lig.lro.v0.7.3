"""Compare completed shell and solid runs at explicit plate section cuts.

A numerical comparison, not a resistance gate. Original files are read-only.
The solid field is integrated over the physical thickness and a declared grid.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from .kernel import ShellSystem
from .sections import section_resultant
from tools.base_cfe.plate import PlateField


def load_shell(directory):
    directory=Path(directory);result=json.loads((directory/'result.json').read_text())
    if not result.get('completed') or not result.get('numerical_equilibrium_checked'):
        raise ValueError('Shell run did not complete/equilibrate')
    model_path=directory/'model.json'
    if hashlib.sha256(model_path.read_bytes()).hexdigest()!=result['model_sha256']:
        raise ValueError('Shell result/model mismatch')
    if 'fields_sha256' in result and hashlib.sha256((directory/'fields.npz').read_bytes()).hexdigest()!=result['fields_sha256']:
        raise ValueError('Shell result/displacement field mismatch')
    model=json.loads(model_path.read_text());local=model['input']['fixture']['local']
    s=ShellSystem(local['steel_E'],local['steel_nu'])
    s.nodes=[np.array(p) for p in model['nodes']]
    s.elements=[(tuple(ids),t,group) for ids,t,group in model['elements']]
    with np.load(directory/'fields.npz',allow_pickle=False) as fields:s.displacements=fields['displacements']
    if s.displacements.shape!=(len(s.nodes),6) or not np.isfinite(s.displacements).all():
        raise ValueError('Invalid completed shell field')
    return s,model,result


def solid_x_section(field,x,width,thickness,*,cell_size,order=4,half_model=False):
    """Integrate sigma*n and r cross sigma*n at x=constant, n=+X.

    Reflection is valid only for the declared web-plane symmetry. Cuts must
    avoid holes; the field locator rejects any void instead of filling it.
    """
    if not np.isfinite([x,width,thickness,cell_size]).all() or min(width,thickness,cell_size)<=0:
        raise ValueError('Finite positive section geometry/quadrature size required')
    if type(order) is not int or order<2:raise ValueError('Invalid quadrature order')
    ymin=0. if half_model else -width/2;ymax=width/2
    ys=np.linspace(ymin,ymax,max(1,math.ceil((ymax-ymin)/cell_size))+1)
    zs=np.linspace(0.,thickness,max(1,math.ceil(thickness/cell_size))+1)
    gp,gw=np.polynomial.legendre.leggauss(order)
    force=np.zeros(3);moment=np.zeros(3);samples=0
    for ya,yb in zip(ys,ys[1:]):
        for za,zb in zip(zs,zs[1:]):
            for u,wu in zip(gp,gw):
                for v,wv in zip(gp,gw):
                    y=(ya+yb+u*(yb-ya))/2;z=(za+zb+v*(zb-za))/2
                    f=np.asarray(field(x,y,z))[:,0]
                    weight=wu*wv*(yb-ya)*(zb-za)/4
                    force+=weight*f;moment+=weight*np.cross([0,y,z-thickness/2],f);samples+=1
    if half_model:
        force=np.array([2*force[0],0.,2*force[2]])
        moment=np.array([0.,2*moment[1],0.])
    return {'force_N':force.tolist(),'moment_Nmm':moment.tolist(),
            'origin_mm':[x,0.,thickness/2],'normal':[1.,0.,0.],'offset_mm':x,
            'cell_size_mm':cell_size,'quadrature_order':order,'samples':samples,
            'half_model_reflected':half_model,'qualified_for_design':False}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--shell-dir',type=Path,required=True)
    ap.add_argument('--solid-dir',type=Path,required=True)
    ap.add_argument('--solid-model',type=Path,required=True)
    ap.add_argument('--solid-mesh',type=Path,required=True)
    ap.add_argument('--cuts-x',type=float,nargs='+',required=True)
    ap.add_argument('--cell-size',type=float,required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();s,sm,sr=load_shell(args.shell_dir)
    solid=json.loads(args.solid_model.read_text());ss=json.loads((args.solid_dir/'solver_result.json').read_text())
    if not ss.get('completed') or not ss.get('numerically_equilibrated'):raise ValueError('Solid run incomplete')
    inp=args.solid_dir/'base.inp'
    if hashlib.sha256(inp.read_bytes()).hexdigest()!=ss['input_sha256']:raise ValueError('Solid input/result mismatch')
    a=sm['input']['reference_actions'];b=solid['input']['base']['connection']
    if not all(abs(a[k]-b[t])<1e-8 for k,t in [('N_N','N'),('M_Nmm','M'),('V_N','V')]):
        raise ValueError('Compared load cases differ')
    shell_fixture=sm['input']['fixture'];solid_fixture=solid['input']
    for key in ('plate_length','plate_width','steel_E','steel_nu'):
        if abs(shell_fixture['local'][key]-solid_fixture['local'][key])>1e-8:
            raise ValueError('Compared plate geometry/material differs: '+key)
    if abs(shell_fixture['base']['connection']['tp']-b['tp'])>1e-8:
        raise ValueError('Compared plate thickness differs')
    L=shell_fixture['local']['plate_length'];B=shell_fixture['local']['plate_width'];tp=b['tp']
    if any(not -L/2<x<L/2 for x in args.cuts_x):raise ValueError('Cut outside base plate')
    result={'qualified_for_design':False,'same_applied_actions':a,'comparisons':[],
            'note':'Coarse solid and shell solutions both remain unqualified. Section differences are recorded, not automatically accepted.',
            'input_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in
                [args.shell_dir/'result.json',args.shell_dir/'fields.npz',args.solid_model,
                 args.solid_dir/'solver_result.json',args.solid_dir/'base.frd',args.solid_mesh]}}
    with PlateField(solid,args.solid_dir/'base.frd',args.solid_mesh) as field:
        for x in args.cuts_x:
            shell=section_resultant(s,{'PLATE'},[1.,0.,0.],x,origin=(x,0.,tp/2))
            reference=solid_x_section(field,x,B,tp,cell_size=args.cell_size,half_model=solid['symmetry_y'])
            result['comparisons'].append({'x_mm':x,'shell':shell,'solid':reference})
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result['comparisons'],indent=2))


if __name__=='__main__':main()
