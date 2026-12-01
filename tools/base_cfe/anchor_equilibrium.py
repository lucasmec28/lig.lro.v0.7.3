"""Check exposed and buried shank resultants against complete contact wrenches.

The reference is the external action on the portion of a single anchor above
the selected cut. No fraction of a distributed contact pair is guessed.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from .contact_actions import read_pairs
from .inspect_current import verified_run
from .results import frd_nodal
from .rod_cut import RodCut, shape


def levels(name, t, washer_t, lower_h, grout_t):
    washer = (name+'_WASHER_BOTTOM', 'PLATE_'+name+'_UPPER', 1)
    shaft = (name+'_PLATE_SHAFT', 'PLATE_'+name+'_HOLE', 1)
    nut = ('PLATE_'+name+'_LOWER', name+'_LOWER_TOP', -1)
    bed = (name+'_LOWER_GROUT', 'GROUT_'+name+'_LOWER', 1)
    grout = (name+'_GROUT_SHAFT', 'GROUT_'+name+'_SHAFT', 1)
    if not 0 < lower_h < grout_t or min(t, washer_t) <= 0:
        raise ValueError('The study requires a shaft interval in the grout below the nut')
    return [('washer_bore', t+washer_t/2, 0, [washer]),
            ('plate_lower_face', 0., 1, [washer, shaft]),
            ('below_leveling_nut', -lower_h, -1, [washer, shaft, nut, bed]),
            ('top_of_concrete', -grout_t, 1, [washer, shaft, nut, bed, grout])]


def at_origin(wrench, xyz):
    wrench = np.asarray(wrench, float)
    return np.r_[wrench[:3], wrench[3:] - np.cross(xyz, wrench[:3])]


def study(directory, *, order=32):
    directory = Path(directory)
    run, model = verified_run(directory)
    assembly = model['assembly']
    if (not run.get('model_sha256') or model.get('formulation') != 'frictionless_leveling_nut_contact_v1'
            or assembly['shear_path'] != 'anchor_bearing' or assembly['washer_welded']
            or assembly['washer_friction'] != 0 or run['contact_method'] != 'penalty'):
        raise ValueError('Unsupported anchor assembly for the free-body cuts')
    pairs = read_pairs(directory/'base.dat', [(p['slave'], p['master']) for p in model['contact_pairs']])
    c, local = model['input']['base']['connection'], model['input']['local']
    nodes = {int(n): v for n,v in model['nodes'].items()}
    disp = frd_nodal(directory/'base.frd', 'DISP')
    output = {}
    for anchor in model['preparation']['anchors']:
        name = anchor['id']
        if name not in model['sets']:
            continue
        conn = [model['elements'][str(e)] for e in model['sets'][name]]
        xyz = np.array([[nodes[n] for n in row] for row in conn])
        u = np.array([[disp[n] for n in row] for row in conn])
        cuts = {}
        radius = anchor['pitch_diameter']/2
        for label, z, direction, terms in levels(name, c['tp'], c['anchor_washer_t'],
                                                 assembly['lower_nut_height'], c['grout_t']):
            # Approach each physical boundary from the specified side. The CF
            # comparison is at the interface limit and retains its actual axis.
            dz = 1e-4 * direction
            center = np.array([anchor['x'], anchor['y'], z+dz])
            field = RodCut(xyz, u, center, local['steel_E'], local['steel_nu'])
            ids, natural = field.locate(center[None,:])
            if ids[0] < 0:
                raise ValueError('Axis is outside the modeled shank')
            weights, _ = shape(natural)
            shift = weights[0] @ field.u[ids[0]]
            plane_origin = np.array([*center[:2], z])
            cf = sum((sign*pairs[slave, master] for slave, master, sign in terms), start=np.zeros(6))
            integrated = field.integrate(radius, order, .5)
            cuts[label] = dict(origin_mm=plane_origin.tolist(), stress_cut_offset_mm=dz,
                               applied_contacts=[list(t) for t in terms],
                               cf_about_nominal_axis=at_origin(cf, plane_origin).tolist(),
                               cf_about_displaced_axis=at_origin(cf, plane_origin+shift).tolist(),
                               axis_displacement_mm=shift.tolist(), integrated=integrated)
        output[name] = cuts
    return dict(mesh_factor=run['mesh_factor'], model_sha256=run['model_sha256'],
                output_sha256=run['output_sha256'], qualified_for_design=False, anchors=output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--order', type=int, default=32)
    args = parser.parse_args()
    args.output.write_text(json.dumps(study(args.directory, order=args.order),indent=2,allow_nan=False)+'\n')
