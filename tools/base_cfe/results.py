"""Read completed CCX nodal resultants without extrapolated surface stresses.

RF is the external nodal force, as defined by CalculiX NODE FILE. On unloaded
rod-end nodes it gives the tie action. Mortar contact forces are NOT included
in that field: the bed resultant below is explicitly inferred from equilibrium,
not presented as an independent integration of contact pressure. SECTION PRINT
uses stress extrapolation and must not silently replace rod-end tie reactions.
"""
from pathlib import Path
import re
import numpy as np


def frd_nodal(path, field):
    """Read the final ASCII FRD block for a three-component nodal field."""
    if field not in ('DISP','FORC'):raise ValueError('Unsupported nodal field')
    out={};active=False
    with Path(path).open() as source:
        for line in source:
            if line.startswith(' -4'):
                active=line.split()[1]==field
                if active:out={}
            elif active and line.startswith(' -1'):
                out[int(line[3:13])]=np.array([float(line[j:j+12]) for j in (13,25,37)])
            elif line.startswith(' -3'):active=False
    if not out or not np.isfinite(list(out.values())).all():raise ValueError('Absent or nonfinite '+field)
    return out


def dat_nodal(path, heading):
    lines=Path(path).read_text().splitlines()
    starts=[i for i,line in enumerate(lines) if heading in line]
    if not starts:raise ValueError('Missing nodal table: '+heading)
    out={}
    for line in lines[starts[-1]+1:]:
        words=line.split()
        if len(words)==4 and words[0].isdigit():out[int(words[0])]=np.array([float(v) for v in words[1:]])
        elif out:break
    if not out or not np.isfinite(list(out.values())).all():raise ValueError('Invalid nodal table')
    return out


def resultant(ids, forces, nodes, *, origin=(0.,0.,0.)):
    ids=sorted(set(ids));origin=np.asarray(origin,float)
    force=sum((forces[n] for n in ids),start=np.zeros(3))
    moment=sum((np.cross(np.asarray(nodes[n])-origin,forces[n]) for n in ids),start=np.zeros(3))
    return {'force_N':force.tolist(),'moment_Nmm':moment.tolist()}


def lift_summary(directory,meta):
    directory=Path(directory);nodes={int(n):np.asarray(xyz) for n,xyz in meta['nodes'].items()}
    fixed=dat_nodal(directory/'lift.dat','forces (fx,fy,fz) for set FIXED')
    disp=dat_nodal(directory/'lift.dat','displacements (vx,vy,vz) for set ALL_NODES')
    forces=frd_nodal(directory/'lift.frd','FORC')
    support=resultant(fixed,fixed,nodes)
    balance=np.r_[np.asarray(support['force_N'])+[0,0,meta['force_N']],
                  np.asarray(support['moment_Nmm'])+[0,meta['moment_Nmm'],0]]
    length=float(np.ptp(np.array(list(nodes.values())),axis=0).max())
    scale=max(abs(meta['force_N']),abs(meta['moment_Nmm'])/length,1.)
    # Transverse forces / antisymmetric moments cancel in the mirrored half.
    compared=balance.copy()
    if meta.get('symmetry_y'):compared[[1,3,5]]=0.
    error=float(max(np.max(np.abs(compared[:3]))/scale,np.max(np.abs(compared[3:]))/(scale*length)))
    gaps=[disp[a][2]-disp[b][2] for a,b in meta['contact_node_pairs']]
    anchors={str(i):resultant(ids,forces,nodes) for i,ids in meta['rod_end_nodes'].items()}
    bed_f=-(sum((np.asarray(a['force_N']) for a in anchors.values()),start=np.zeros(3))+[0,0,meta['force_N']])
    bed_m=-(sum((np.asarray(a['moment_Nmm']) for a in anchors.values()),start=np.zeros(3))+[0,meta['moment_Nmm'],0])
    bed={'force_N':bed_f.tolist(),'moment_Nmm':bed_m.tolist()}
    if meta.get('symmetry_y'):
        bed['force_N'][1]=None
        bed['moment_Nmm'][0]=bed['moment_Nmm'][2]=None
    return {'support':support,'balance_residual':balance.tolist(),
            'normalized_equilibrium_error':error,'numerically_equilibrated':error<1e-4,
            'anchor_end_actions':anchors,
            'bed_from_steel_equilibrium':bed,
            'nodal_gap_range_mm':[min(gaps),max(gaps)],
            'gap_note':'Mortar enforces weak contact; nodal gaps are diagnostic, not a pointwise design criterion.'}


def base_summary(directory,model):
    """Numerical diagnostics of the actual W mesh, not a resistance approval."""
    directory=Path(directory)
    nodes={int(n):np.asarray(xyz) for n,xyz in model['nodes'].items()}
    forces=frd_nodal(directory/'base.frd','FORC')
    disp=frd_nodal(directory/'base.frd','DISP')
    fixed=dat_nodal(directory/'base.dat','forces (fx,fy,fz) for set FIXED')
    b=model['input']['base']['connection'];fraction=.5 if model.get('symmetry_y') else 1.
    applied_f=fraction*np.array([b['V'],0.,-b['N']]);applied_m=fraction*np.array([0.,b['M'],0.])
    origin=(0.,0.,b['tp'])
    support=resultant(fixed,fixed,nodes,origin=origin)
    balance=np.r_[np.asarray(support['force_N'])+applied_f,np.asarray(support['moment_Nmm'])+applied_m]
    length=float(np.ptp(np.array(list(nodes.values())),axis=0).max())
    scale=max(np.linalg.norm(applied_f),np.linalg.norm(applied_m)/length,1.)
    compared=balance.copy()
    if model.get('symmetry_y'):compared[[1,3,5]]=0.
    error=float(max(np.max(np.abs(compared[:3]))/scale,np.max(np.abs(compared[3:]))/(scale*length)))
    anchors={name.removesuffix('_BOTTOM'):resultant({n for f in faces for n in f},forces,nodes,origin=origin)
             for name,faces in model['faces'].items() if re.fullmatch(r'A\d+_BOTTOM',name)}
    if not anchors:raise ValueError('No rod-end force sets')
    bed_f=-(sum((np.asarray(a['force_N']) for a in anchors.values()),start=np.zeros(3))+applied_f)
    bed_m=-(sum((np.asarray(a['moment_Nmm']) for a in anchors.values()),start=np.zeros(3))+applied_m)
    master={tuple(nodes[n]):n for f in model['faces']['GROUT_TOP'] for n in f}
    slave={n for f in model['faces']['PLATE_BOTTOM'] for n in f}
    if any(tuple(nodes[n]) not in master for n in slave):raise ValueError('Nonmatching interface; gap projection required')
    gaps=[disp[n][2]-disp[master[tuple(nodes[n])]][2] for n in slave]
    top={n for f in model['faces']['COLUMN_TOP'] for n in f}
    bed={'force_N':bed_f.tolist(),'moment_Nmm':bed_m.tolist()}
    if model.get('symmetry_y'):
        bed['force_N'][1]=None
        bed['moment_Nmm'][0]=bed['moment_Nmm'][2]=None
    current=model.get('formulation')=='frictionless_leveling_nut_contact_v1'
    bed_key='cement_contact_from_steel_equilibrium' if current else 'bed_from_steel_equilibrium'
    return {'qualified_for_design':False,'nodes':len(nodes),'elements':len(model['elements']),
            'mesh_factor':model.get('mesh_factor',1.),'support':support,
            'balance_residual':balance.tolist(),'normalized_equilibrium_error':error,
            'numerically_equilibrated':error<1e-4,'anchor_end_actions':anchors,
            bed_key:bed,
            'nodal_gap_range_mm':[float(min(gaps)),float(max(gaps))],
            'top_uz_range_mm':[float(min(disp[n][2] for n in top)),float(max(disp[n][2] for n in top))]}
