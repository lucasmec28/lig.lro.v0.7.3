"""Compare completed shell meshes with unchanged physical/numerical inputs.

This is a diagnostic of the existing local-force qualification, not a new
resistance check. No convergence tolerance, accepted mesh or extrapolated
design force is chosen automatically. Original run files are read-only.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

import numpy as np

from .compare_sections import load_shell
from .sections import section_resultant


def invariant_inputs(meta):
    """Remove only mesh, runtime, version and derived sampling metadata."""
    data=deepcopy(meta)
    for key in ('mesh_size_mm','bearing_patches','meshed_bed_area_mm2',
                'step_time_limit_seconds','reuse_linear_factorization','versions','initial_field'):
        data.pop(key,None)
    support=data.get('foundation',{})
    for key in ('nodes','first_node','elements','mesh_size_mm'):
        support.pop(key,None)
    return data


def component_change(previous,current):
    """Signed changes; relative changes are absent for a zero reference."""
    previous=np.asarray(previous,dtype=float);current=np.asarray(current,dtype=float)
    if previous.shape!=current.shape or not np.isfinite([previous,current]).all():
        raise ValueError('Invalid comparison components')
    delta=current-previous
    return {'absolute_change':delta.tolist(),
            'relative_change_percent':[float(100*d/abs(p)) if p!=0 else None
                                       for p,d in zip(previous.ravel(),delta.ravel())]}


def compare_runs(directories,cuts_x,*,order=4):
    if len(directories)<2:raise ValueError('At least two completed meshes are required')
    if not cuts_x or not np.isfinite(cuts_x).all():raise ValueError('Explicit finite section cuts required')
    baseline=None;records=[]
    for directory in map(Path,directories):
        system,model,result=load_shell(directory)
        meta=model['input'];invariants=invariant_inputs(meta)
        if baseline is None:baseline=invariants
        elif invariants!=baseline:
            raise ValueError('Mesh study inputs differ beyond mesh/runtime metadata: '+str(directory))
        L=meta['fixture']['local']['plate_length']
        tp=meta['fixture']['base']['connection']['tp']
        if any(not -L/2<x<L/2 for x in cuts_x):raise ValueError('Cut outside base plate')
        sections=[section_resultant(system,{'PLATE'},[1.,0.,0.],x,
                                    origin=(x,0.,tp/2),order=order) for x in cuts_x]
        anchors={name:float(row['force_on_shell_N']) for name,row in sorted(result['anchors'].items())}
        record={'directory':str(directory),'shell_mesh_mm':meta['mesh_size_mm'],
                'foundation_mesh_mm':meta.get('foundation',{}).get('mesh_size_mm'),
                'nodes':result['nodes'],'elements':result['elements'],
                'anchors_force_on_shell_N':anchors,'sections':sections,
                'bed_compression_N':result['bed']['compression_N'],
                'physical_balance_residual':result['physical_balance_residual'],
                'wall_seconds':result['wall_seconds'],'versions':meta['versions'],
                'bearing_patches':meta['bearing_patches'],
                'meshed_bed_area_mm2':meta['meshed_bed_area_mm2'],
                'field_integrity_checked':'fields_sha256' in result,
                'input_sha256':{name:hashlib.sha256((directory/name).read_bytes()).hexdigest()
                                for name in ('model.json','result.json','fields.npz')}}
        if records:
            previous=records[-1]
            if anchors.keys()!=previous['anchors_force_on_shell_N'].keys():
                raise ValueError('Anchor identities differ between meshes')
            changes={'anchors':{name:component_change([previous['anchors_force_on_shell_N'][name]],[value])
                                for name,value in anchors.items()},'sections':[]}
            for before,after in zip(previous['sections'],sections):
                if not np.isclose(before['length_mm'],after['length_mm'],rtol=1e-9,atol=1e-8):
                    raise ValueError('Section material length differs between meshes; check holes and cuts')
                changes['sections'].append({'offset_mm':after['offset_mm'],
                    'force_N':component_change(before['force_N'],after['force_N']),
                    'moment_Nmm':component_change(before['moment_Nmm'],after['moment_Nmm'])})
            record['change_from_previous']=changes
        records.append(record)
    return {'qualified_for_design':False,'convergence_tolerance':None,'accepted_mesh':None,
            'note':'Successive differences only; no automatic convergence or resistance approval.',
            'unchanged_inputs':baseline,'runs':records}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs',type=Path,nargs='+',required=True)
    parser.add_argument('--cuts-x',type=float,nargs='+',required=True)
    parser.add_argument('--order',type=int,default=4)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if any(args.output.resolve()==(d/name).resolve() for d in args.runs
           for name in ('model.json','result.json','fields.npz','plate_gauss.json','rib_actions.json','progress.json')):
        raise ValueError('Mesh-study output must not replace a source run file')
    result=compare_runs(args.runs,args.cuts_x,order=args.order)
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({'completed_runs':len(result['runs']),'qualified_for_design':False,
                      'output':str(args.output)}))


if __name__=='__main__':main()
