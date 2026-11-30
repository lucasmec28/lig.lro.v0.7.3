"""Transfer a completed support displacement field as a numerical initial guess.

The shell mesh and all physical/contact inputs must match. Only the support
mesh may change. Hex8 shape functions interpolate support translations; no
material, force, reaction or committed friction history is transferred.
"""
from itertools import product
from pathlib import Path
import hashlib

import numpy as np

from .compare_sections import load_shell
from .foundation import SIGNS,shape8
from .mesh_study import invariant_inputs


def interpolate_hex_nodes(points,values,targets):
    points=np.asarray(points,dtype=float);values=np.asarray(values,dtype=float)
    targets=np.asarray(targets,dtype=float)
    if points.ndim!=2 or points.shape[1]!=3 or values.shape!=(len(points),3):
        raise ValueError('Invalid foundation field dimensions')
    if targets.ndim!=2 or targets.shape[1]!=3 or not all(np.isfinite(a).all() for a in (points,values,targets)):
        raise ValueError('Finite foundation coordinates and values required')
    grids=[np.unique(points[:,i]) for i in range(3)]
    if any(len(g)<2 for g in grids):raise ValueError('Three-dimensional support grid required')
    index={tuple(p):i for i,p in enumerate(points)}
    if len(index)!=len(points):raise ValueError('Repeated foundation grid node')
    answer=[]
    for p in targets:
        if tuple(p) in index:
            answer.append(values[index[tuple(p)]]);continue
        if any(v<g[0]-1e-8 or v>g[-1]+1e-8 for g,v in zip(grids,p)):
            raise ValueError('Initial field would extrapolate beyond support')
        cell=[min(len(g)-2,max(0,np.searchsorted(g,v,side='right')-1)) for g,v in zip(grids,p)]
        found=False
        for ijk in product(*[(i,i-1) for i in cell]):
            if any(i<0 or i>=len(g)-1 for g,i in zip(grids,ijk)):continue
            rs=np.array([2*(v-g[i])/(g[i+1]-g[i])-1 for g,v,i in zip(grids,p,ijk)])
            if max(abs(rs))>1+1e-8:continue
            corners=[tuple(g[i+int((sign+1)/2)] for g,i,sign in zip(grids,ijk,row)) for row in SIGNS]
            if not all(q in index for q in corners):continue
            answer.append(shape8(rs)@values[[index[q] for q in corners]])
            found=True;break
        if not found:raise ValueError('No complete Hex8 cell for initial-field interpolation')
    return np.asarray(answer)


def transfer_initial_field(directory,system,meta):
    directory=Path(directory);old,model,result=load_shell(directory)
    previous=model['input']
    if invariant_inputs(previous)!=invariant_inputs(meta):
        raise ValueError('Initial-field physical/contact inputs differ')
    if previous.get('foundation',{}).get('model')!='coupled_elastic_hex8':
        raise ValueError('Initial field requires a coupled Hex8 foundation')
    first=meta['foundation']['first_node'];old_first=previous['foundation']['first_node']
    if first!=old_first or system.elements!=old.elements or not np.array_equal(system.nodes[:first],old.nodes[:first]):
        raise ValueError('Initial field requires the identical shell mesh')
    u=np.zeros((len(system.nodes),6));u[:first]=old.displacements[:first]
    u[first:,:3]=interpolate_hex_nodes(old.nodes[old_first:],old.displacements[old_first:,:3],system.nodes[first:])
    for d in system.fixed-system.gauge_fixed:u.ravel()[d]=0.
    return u.ravel(),{'method':'completed_shell_and_trilinear_hex8_displacement_guess',
                      'source_directory':str(directory),
                      'source_sha256':{name:hashlib.sha256((directory/name).read_bytes()).hexdigest()
                                       for name in ('model.json','result.json','fields.npz')},
                      'source_field_integrity_checked':'fields_sha256' in result,
                      'friction_history_transferred':False,'equilibrium_required_at_every_increment':True}
