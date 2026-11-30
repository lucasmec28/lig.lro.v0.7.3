"""Compare local fields without selecting a structural acceptance tolerance."""
import argparse
import json
from pathlib import Path
import numpy as np


def difference(a,b):
    """Preserve component changes: a large N must not hide a change in V."""
    a=np.asarray(a,float);b=np.asarray(b,float)
    if a.shape!=b.shape or a.ndim<2 or a.size==0 or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError('Different, empty or nonfinite sampled fields')
    delta=b-a;scale=max(float(np.max(abs(a))),float(np.max(abs(b))),1e-12)
    component_scale=np.maximum(np.max(abs(a),axis=0),np.max(abs(b),axis=0))
    component_delta=np.max(abs(delta),axis=0)
    percent=np.divide(100*component_delta,component_scale,
                      out=np.zeros_like(component_scale),where=component_scale>0)
    return {'first':a.tolist(),'second':b.tolist(),'difference':delta.tolist(),
            'max_difference_percent_of_largest_component':100*float(np.max(abs(delta)))/scale,
            'component_max_absolute_difference':component_delta.tolist(),
            'component_max_difference_percent':percent.tolist()}


def compare(first,second,*,study):
    paths=[Path(first),Path(second)]
    models=[json.loads((p/'mesh.json').read_text()) for p in paths]
    data=[json.loads((p/'local_sections.json').read_text()) for p in paths]
    for p,d in zip(paths,data):
        if d['solver_run']!=json.loads((p/'solver_result.json').read_text()):
            raise ValueError('Local sections do not belong to the current run')
    for field in ('input','assembly','formulation','symmetry_y','contact_pairs','elastic_hole_geometry'):
        # Pair identities and zero-clearance definitions, not mesh face IDs.
        if models[0].get(field)!=models[1].get(field):
            raise ValueError('Different physical inputs/contact: '+field)
    if data[0]['sampling']!=data[1]['sampling']:raise ValueError('Different physical sampling locations')
    runs=[d['solver_run'] for d in data]
    if any(not all(r.get(k) for k in ('completed','numerically_equilibrated','force_recovery_checked')) for r in runs):
        raise ValueError('Incomplete or rejected run')
    if runs[0]['contact_method']!=runs[1]['contact_method']:raise ValueError('Different contact methods')
    if study=='mesh':
        if runs[0].get('normal_penalty_N_per_mm3')!=runs[1].get('normal_penalty_N_per_mm3'):
            raise ValueError('A mesh study must preserve contact stiffness')
    elif study=='penalty':
        if models[0]!=models[1]:raise ValueError('A penalty study must use the identical mesh')
    else:raise ValueError('Choose mesh or penalty study')
    plate={}
    for field in ('membrane_N_per_mm','moment_Nmm_per_mm'):
        plate[field]=difference([v[field] for v in data[0]['plate']['adaptive']],
                                [v[field] for v in data[1]['plate']['adaptive']])
    # Track a physical location as well as a change in the envelope. Peaks
    # moving between stations can otherwise look like a converged envelope.
    stations=data[0]['sampling']['plate_points_mm']
    for field,report in plate.items():
        a=np.asarray(report['first']);b=np.asarray(report['second'])
        report['component_stations']={}
        for label,(i,j) in {'xx':(0,0),'xy':(0,1),'yy':(1,1)}.items():
            old=a[:,i,j];new=b[:,i,j]
            location=int(np.argmax(abs(new-old)))
            report['component_stations'][label]={
                'largest_change_xy_mm':stations[location], 'first_at_location':float(old[location]),
                'second_at_location':float(new[location]),
                'first_peak_xy_mm':stations[int(np.argmax(abs(old)))],
                'second_peak_xy_mm':stations[int(np.argmax(abs(new)))]}
    principal=[]
    for item in data:
        pts=item['plate']['adaptive']
        if [[p['x_mm'],p['y_mm']] for p in pts]!=stations:
            raise ValueError('Plate result rows are not aligned with the sampling grid.')
        point=max(pts,key=lambda p:p['max_abs_principal_moment_Nmm_per_mm'])
        principal.append({k:point[k] for k in ('x_mm','y_mm','principal_moments_Nmm_per_mm',
                                                'max_abs_principal_moment_Nmm_per_mm')})
    rods={}
    for name in data[0]['rods']:
        rods[name]={field:difference([v[field] for v in data[0]['rods'][name]['24']],
                                    [v[field] for v in data[1]['rods'][name]['24']])
                    for field in ('force_N','moment_Nmm')}
    quadrature=[]
    for d in data:
        q={'plate_moment_16_vs_32':difference([v['moment_Nmm_per_mm'] for v in d['plate']['16']],
                                    [v['moment_Nmm_per_mm'] for v in d['plate']['32']]),
           'plate_moment_32_vs_adaptive':difference([v['moment_Nmm_per_mm'] for v in d['plate']['32']],
                                    [v['moment_Nmm_per_mm'] for v in d['plate']['adaptive']]),'rods':{}}
        for name in d['rods']:
            q['rods'][name]={field:difference([v[field] for v in d['rods'][name]['12']],
                                            [v[field] for v in d['rods'][name]['24']])
                            for field in ('force_N','moment_Nmm')}
        quadrature.append(q)
    return {'study':study,'qualified_for_design':False,'convergence_accepted':False,
            'note':'Observed numerical differences only. No acceptance tolerance or design qualification is inferred.',
            'runs':runs,'sampling':data[0]['sampling'],'plate':plate,'sampled_principal_moment_envelopes':principal,'rods':rods,
            'quadrature_comparisons':quadrature,
            'nodal_contact':[d['nodal_contact'] for d in data]}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--first',required=True);p.add_argument('--second',required=True)
    p.add_argument('--study',choices=['mesh','penalty'],required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=compare(a.first,a.second,study=a.study)
    a.output.write_text(json.dumps(r,indent=2))
    print(json.dumps({'study':a.study,'plate':{k:v['max_difference_percent_of_largest_component'] for k,v in r['plate'].items()},
                     'rods':{n:{k:v['max_difference_percent_of_largest_component'] for k,v in d.items()} for n,d in r['rods'].items()}},indent=2))
