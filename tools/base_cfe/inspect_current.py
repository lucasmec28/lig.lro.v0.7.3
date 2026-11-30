"""Read only completed, equilibrated runs; sample explicit physical sections."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

from .plate import PlateField,ElasticSteelField,thickness_resultants,adaptive_thickness_resultants
from .sections import circular_section


def verified_run(directory):
    directory=Path(directory)
    run=json.loads((directory/'solver_result.json').read_text())
    if not all(run.get(k) for k in ('completed','numerically_equilibrated','force_recovery_checked')):
        raise ValueError('Incomplete or rejected numerical run')
    for ext,digest in run['output_sha256'].items():
        if sha256((directory/('base.'+ext)).read_bytes()).hexdigest()!=digest:
            raise ValueError('Changed solver output: '+ext)
    if sha256((directory/'base.inp').read_bytes()).hexdigest()!=run['input_sha256']:
        raise ValueError('Changed solver input')
    model=json.loads((directory/'mesh.json').read_text())
    if run.get('model_sha256') and sha256(json.dumps(model,sort_keys=True,separators=(',',':')).encode()).hexdigest()!=run['model_sha256']:
        raise ValueError('Changed model manifest')
    return run, model


def inspect(directory,sampling,*,output=None):
    directory=Path(directory)
    run, model=verified_run(directory)
    result={'qualified_for_design':False,'sampling':sampling,'solver_run':run,
            'model_hash_verified':bool(run.get('model_sha256')),
            'plate':{},'rods':{},'field_reconstruction':{}}
    with PlateField(model,directory/'base.frd',directory/'model.msh') as field:
        result['field_reconstruction']['PLATE']=field.check_gauss(directory/'base.dat')
        for order in (16,32):
            result['plate'][str(order)]=[thickness_resultants(field,x,y,
                model['input']['base']['connection']['tp'],order=order) for x,y in sampling['plate_points_mm']]
        result['plate']['adaptive']=[adaptive_thickness_resultants(field,x,y,
            model['input']['base']['connection']['tp']) for x,y in sampling['plate_points_mm']]
    for name,spec in sampling['rods'].items():
        if not re.fullmatch(r'A\d+',name):raise ValueError('Invalid rod component')
        with ElasticSteelField(model,directory/'base.frd',directory/'model.msh',[name]) as field:
            result['field_reconstruction'][name]=field.check_gauss(directory/'base.dat')
            result['rods'][name]={str(order):[circular_section(field,center,spec['radius_mm'],
                radial_order=order,angular_order=4*order) for center in spec['centers_mm']] for order in (12,24)}
    # Nodal contact output is averaged by CCX. It is useful for diagnostics,
    # but does not replace integration-point traction or establish a bound.
    rows=[];active=False
    for line in (directory/'base.frd').open():
        if line.startswith(' -4'):
            active=line.split()[1]=='CONTACT'
            if active:rows=[]
        elif active and line.startswith(' -1'):
            rows.append([float(line[j:j+12]) for j in range(13,85,12)])
        elif line.startswith(' -3'):active=False
    if not rows:raise ValueError('Missing contact field')
    result['nodal_contact']={'minimum_COPEN_mm':min(r[0] for r in rows),
                            'maximum_CPRESS_MPa':max(r[3] for r in rows),
                            'note':'Averaged nodal output; neither a pointwise bound nor a resistance check.'}
    result['note']='Compare identical physical points and cuts; a sampled maximum is not a global maximum. Rod tip reactions are not local rod section forces.'
    target=Path(output) if output is not None else directory/'local_sections.json'
    target.write_text(json.dumps(result,indent=2,allow_nan=False))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--sampling',type=Path,required=True)
    p.add_argument('--output',type=Path,help='Use a separate file for an additional physical sampling grid.')
    args=p.parse_args()
    result=inspect(args.directory,json.loads(args.sampling.read_text()),output=args.output)
    print(json.dumps({'field_reconstruction':result['field_reconstruction'],
                      'nodal_contact':result['nodal_contact']},indent=2))
