"""Independent free-body check of rod sections inside the upper washer bore.

The cut rod has normal +z. Isolate the upper rod, nut and entire free washer.
The only external load on this free body is at the washer–plate contact.
Recover that action from the washer element Gauss stresses and compare it at
the same origin with the integrated rod stress from the displacement field.
This is an equilibrium and discretization diagnostic, not a strength check.
"""
import argparse
import json
from pathlib import Path
import re

import numpy as np

from .forces import component_forces, read_stresses
from .inspect_current import verified_run
from .results import frd_nodal, resultant
from .rod_cut import RodCut


def section_residual(section, external):
    return {key: (np.asarray(section[key])-external[key]).tolist()
            for key in ('force_N','moment_Nmm')}


def washer_check(directory, sampling, *, orders=(12,24,48)):
    directory = Path(directory)
    run, model = verified_run(directory)
    assembly = model['assembly']
    if (not run.get('model_sha256') or model.get('formulation') != 'frictionless_leveling_nut_contact_v1'
            or assembly['washer_welded'] or assembly['washer_friction'] != 0):
        raise ValueError('The independent check requires the current unwelded frictionless washer assembly.')
    radius = model['input']['local']['rod_pitch_diameter']/2
    c = model['input']['base']['connection']
    if assembly['washer_hole'] <= 2*radius or c['anchor_washer_t'] <= 0:
        raise ValueError('A clear bore and positive washer thickness are required.')
    nodes = {int(k): np.asarray(xyz) for k,xyz in model['nodes'].items()}
    stresses = read_stresses(directory/'base.dat')
    displacements = frd_nodal(directory/'base.frd','DISP')
    local=model['input']['local']
    output = {'input_sha256':run['input_sha256'], 'model_sha256':run['model_sha256'],
              'output_sha256':run['output_sha256'],
              'mesh_factor':run['mesh_factor'], 'qualified_for_design':False, 'rods':{}}
    expected_rods = {name for name in model['sets'] if re.fullmatch(r'A\d+',name)}
    if set(sampling['rods']) != expected_rods:
        raise ValueError('Sampling must identify each modeled rod.')
    for name,spec in sampling['rods'].items():
        washer = name+'_WASHER'
        face = washer+'_BOTTOM'
        pairs = [(p['slave'], p['master']) for p in model['contact_pairs']
                 if any(surface.startswith((washer,name+'_NUT')) for surface in (p['slave'],p['master']))]
        if pairs != [(face,'PLATE_'+name+'_UPPER')]:
            raise ValueError('Free-body check requires one upper hardware contact.')
        face_nodes = {node for tri in model['faces'][face] for node in tri}
        xyz = np.array([nodes[n] for n in face_nodes])
        if model.get('symmetry_y') and np.min(xyz[:,1]) <= 0:
            raise ValueError('Upper hardware intersects the symmetry plane.')
        if not np.allclose(xyz[:,2],c['tp'],rtol=0,atol=1e-7):
            raise ValueError('Washer contact must lie on the plate top.')
        plate_centers=np.asarray(spec['centers_mm'],float)
        if (plate_centers.ndim!=2 or plate_centers.shape[0]==0 or plate_centers.shape[1]!=3
                or not np.isfinite(plate_centers).all() or not np.all((plate_centers[:,2]>0)&(plate_centers[:,2]<c['tp']))):
            raise ValueError('Expected physical shank cuts inside the plate thickness.')
        center_xy=plate_centers[0,:2]
        if not np.allclose(plate_centers[:,:2],center_xy,rtol=0,atol=1e-7):
            raise ValueError('Cuts must share the axis of the selected rod.')
        if not np.isclose(radius,spec['radius_mm']):
            raise ValueError('Sampling radius differs from the modeled shank.')
        rod_bottom = {node for tri in model['faces'][name+'_BOTTOM'] for node in tri}
        if max(np.linalg.norm(nodes[n][:2]-center_xy) for n in rod_bottom) > radius+1e-6:
            raise ValueError('Rod center inconsistent with the shaft mesh.')
        forces = component_forces(model,stresses,model['sets'][washer])
        cuts = []
        conn=[model['elements'][str(e)] for e in model['sets'][name]]
        xyz=np.array([[nodes[n] for n in row] for row in conn])
        u=np.array([[displacements[n] for n in row] for row in conn])
        centers=[[*center_xy.tolist(),c['tp']+frac*c['anchor_washer_t']] for frac in (.25,.75)]
        for center in centers+spec['centers_mm']:
            cut=RodCut(xyz,u,center,local['steel_E'],local['steel_nu'])
            free_body=center in centers
            contact=resultant(face_nodes,forces,nodes,origin=center) if free_body else None
            samples={}
            for order,phase in [*((o,.5) for o in orders),(orders[-1],.125)]:
                section=cut.integrate(radius,order,phase)
                if free_body:
                    section['minus_washer_action']=section_residual(section,contact)
                samples[f'{order}/{phase}']=section
            cuts.append({'center_mm':center,'inside_upper_washer_bore':free_body,
                         'washer_contact_about_cut':contact,'rod_quadrature':samples})
        output['rods'][name]=cuts
    return output


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--sampling',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    result=washer_check(args.directory,json.loads(args.sampling.read_text()))
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
