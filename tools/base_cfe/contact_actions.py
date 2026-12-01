"""Integrated face-to-face penalty contact actions from completed CalculiX runs."""
import argparse
import json
from pathlib import Path
import re

import numpy as np

from .inspect_current import verified_run
from .deck import restored, section_loads
from .results import frd_nodal, resultant


def read_pairs(path, expected):
    expected=set(expected)
    records={}
    pattern=re.compile(r'statistics for slave set (\S+), master set (\S+) and time\s+(\S+)')
    with Path(path).open() as lines:
        for line in lines:
            match=pattern.fullmatch(line.strip())
            if not match or abs(float(match[3])-1)>1e-8:
                continue
            key=(match[1],match[2])
            label=next((s.strip() for s in lines if s.strip()),'')
            if not label.startswith('total surface force (fx,fy,fz) and moment about the origin'):
                continue
            row=next((s for s in lines if s.strip()),'')
            values=np.array([float(x) for x in row.split()])
            if values.shape!=(6,) or not np.isfinite(values).all() or key in records:
                raise ValueError('Invalid or duplicate total contact action: '+str(key))
            records[key]=values
    if set(records)!=expected:
        raise ValueError('Final contact pairs differ from the model. Check the CF output requests.')
    return records


def summarize(directory):
    directory=Path(directory)
    run,model=verified_run(directory)
    if run['contact_method']!='penalty' or model.get('formulation')!='frictionless_leveling_nut_contact_v1':
        raise ValueError('Requires the current face-to-face penalty contact assembly.')
    pairs=read_pairs(directory/'base.dat',[(p['slave'],p['master']) for p in model['contact_pairs']])
    origin=np.array([0.,0.,model['input']['base']['connection']['tp']])
    load=run['load_equilibrium']
    nodes,_=restored(model)
    disp=frd_nodal(directory/'base.frd','DISP')
    rf=frd_nodal(directory/'base.frd','FORC')
    current={n:x+disp[n] for n,x in nodes.items()}
    applied,_=section_loads(model)
    column=resultant(applied,applied,current,origin=origin)
    residual=np.r_[column['force_N'],column['moment_Nmm']]
    anchors={}
    for name in model['sets']:
        if re.fullmatch(r'A\d+',name):
            ids={n for face in model['faces'][name+'_BOTTOM'] for n in face}
            tip=resultant(ids,rf,current,origin=origin)
            if model['symmetry_y'] and min(nodes[n][1] for n in ids)<=1e-7:
                raise ValueError('Anchor intersects symmetry plane; its cut reaction must be included.')
            anchors[name]={'tip':tip,'residual':np.r_[tip['force_N'],tip['moment_Nmm']]}
    rows=[]
    for (slave,master),cf in pairs.items():
        # Translate CalculiX moments from the global origin to the plate top.
        moved=np.r_[cf[:3],cf[3:]-np.cross(origin,cf[:3])]
        plate_sign=int(slave.startswith(('PLATE_','LUG_')))-int(master.startswith(('PLATE_','LUG_')))
        if model.get('solid_rib_fillets') and (slave.startswith(('NA','NM')) and master.startswith(('PLATE_','FLANGE'))):
            plate_sign=0  # Internal rib seat in the same welded assembly.
        residual+=plate_sign*moved
        for name,balance in anchors.items():
            sign=int(slave.startswith(name+'_'))-int(master.startswith(name+'_'))
            balance['residual']+=sign*moved
        rows.append({'slave':slave,'master':master,'force_on_slave_N':cf[:3].tolist(),
                     'moment_on_slave_about_origin_Nmm':cf[3:].tolist(),
                     'on_welded_plate_assembly_about_plate_top':(plate_sign*moved).tolist() if plate_sign else None})
    components=[0,2,4] if model['symmetry_y'] else list(range(6))
    nominal_residual=residual+np.r_[load['force'],load['moment_at_plate_top']]-np.r_[column['force_N'],column['moment_Nmm']]
    for balance in anchors.values():
        balance['applied_plus_contact_residual']=balance.pop('residual').tolist()
    return {'qualified_for_design':False,'input_sha256':run['input_sha256'],'output_sha256':run['output_sha256'],
            'mesh_factor':run['mesh_factor'],'contact_stiffness_N_per_mm3':run['normal_penalty_N_per_mm3'],
            'plate_origin_mm':origin.tolist(),'half_model':model['symmetry_y'],'pairs':rows,
            'nominal_input_load':load,'column_about_plate_top_in_deformed_geometry':column,
            'individual_anchor_balances':anchors,
            'note':'Forces on slave faces. All balance moments use deformed nodal positions and the same fixed origin; rod-tip forces are tie reactions, not local shank section forces.',
            'balance_components':[['Fx_N','Fy_N','Fz_N','Mx_Nmm','My_Nmm','Mz_Nmm'][i] for i in components],
            'applied_plus_contact_residual':residual[components].tolist(),
            'nominal_load_plus_reported_contact_residual':nominal_residual[components].tolist()}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    args.output.write_text(json.dumps(summarize(args.directory),indent=2,allow_nan=False)+'\n')
