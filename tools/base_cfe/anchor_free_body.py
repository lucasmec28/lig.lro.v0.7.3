"""Opposite free bodies at the lower plate face of the R06 anchor-bearing fixture."""
import argparse
import json
from pathlib import Path

import numpy as np

from .anchor_equilibrium import at_origin
from .contact_actions import read_pairs
from .forces import component_forces, read_stresses
from .inspect_current import verified_run
from .results import frd_nodal, resultant
from .rod_cut import RodCut, shape


def review(directory, anchor_id='A4'):
    directory = Path(directory)
    run, model = verified_run(directory)
    if (model['assembly']['shear_path'] != 'anchor_bearing' or run['contact_method'] != 'penalty'
            or model['assembly']['washer_welded'] or model['assembly']['washer_friction'] != 0):
        raise ValueError('Expected an unwelded upper washer and frictionless shank bearing')
    a = next(a for a in model['preparation']['anchors'] if a['id'] == anchor_id)
    if model['symmetry_y'] and a['y'] <= a['pitch_diameter']/2:
        raise ValueError('Expected a complete anchor away from the symmetry plane')
    nodes = {int(k):np.asarray(v) for k,v in model['nodes'].items()}
    disp = frd_nodal(directory/'base.frd','DISP')
    rod = model['sets'][anchor_id]
    conn = np.array([model['elements'][str(e)] for e in rod])
    xyz = np.array([[nodes[n] for n in row] for row in conn])
    u = np.array([[disp[n] for n in row] for row in conn])
    center = np.array([a['x'],a['y'],1e-4])
    local = model['input']['local']
    field = RodCut(xyz, u, center, local['steel_E'], local['steel_nu'])
    ids, pts = field.locate(center[None,:])
    if ids[0] < 0:
        raise ValueError('Missing rod axis at the lower plate face')
    shift = shape(pts)[0][0] @ field.u[ids[0]]
    origin = np.array([a['x'],a['y'],0.]) + shift
    end_nodes = {n for face in model['faces'][anchor_id+'_BOTTOM'] for n in face}
    current = {n:nodes[n]+disp[n] for n in end_nodes}
    # Recover the bottom tie action from the rod Gauss stresses, independently
    # of the contact-force totals above the physical cut.
    stresses = read_stresses(directory/'base.dat')
    tip_forces = component_forces(model, stresses, rod)
    tip = resultant(end_nodes, tip_forces, current, origin=origin)
    lower = np.r_[tip['force_N'], tip['moment_Nmm']]
    upper = np.zeros(6)
    prefix = anchor_id+'_'
    pairs = read_pairs(directory/'base.dat', [(p['slave'],p['master']) for p in model['contact_pairs']])
    expected_upper = {prefix+'WASHER_BOTTOM',prefix+'PLATE_SHAFT'}
    expected_lower = {prefix+'LOWER_TOP',prefix+'LOWER_GROUT',prefix+'GROUT_SHAFT',prefix+'EMBEDDED_SHAFT'}
    seen = set()
    for (slave, master), wrench in pairs.items():
        if slave.startswith(prefix):
            surface, sign = slave, 1
        elif master.startswith(prefix):
            surface, sign = master, -1
        else:
            continue
        if surface in seen or surface not in expected_upper|expected_lower:
            raise ValueError('Unexpected anchor contact surface '+surface)
        seen.add(surface)
        target = upper if surface in expected_upper else lower
        target += sign*at_origin(wrench, origin)
    if seen != expected_upper|expected_lower:
        raise ValueError('Incomplete anchor free bodies')
    cuts = [field.integrate(a['pitch_diameter']/2, order, phase)
            for order, phase in ((24,.5),(48,.5),(48,0.))]
    return dict(input_sha256=run['input_sha256'], model_sha256=run['model_sha256'],
                solver_outputs=run['output_sha256'], anchor=anchor_id, origin_mm=origin.tolist(),
                upper_N_Nmm=upper.tolist(), opposite_lower_N_Nmm=(-lower).tolist(),
                free_body_residual_N_Nmm=(upper+lower).tolist(), stress_sections=cuts,
                qualified_for_design=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--anchor',default='A4')
    parser.add_argument('--output',required=True,type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(review(args.directory,args.anchor),indent=2,allow_nan=False)+'\n')
