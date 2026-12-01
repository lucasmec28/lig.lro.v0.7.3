"""Compare matching physical sections across refinements of the same fixture."""
import argparse
import json
from pathlib import Path

import numpy as np


def change(before, after):
    a, b = float(before), float(after)
    if not np.isfinite([a,b]).all():
        raise ValueError('Invalid section result')
    scale = max(abs(a), abs(b))
    return dict(first=a, second=b, absolute=abs(b-a), percent=100*abs(b-a)/scale if scale else 0.)


def compare(first, second, *, mode='global'):
    if (not first.get('fixture_sha256') or first['fixture_sha256'] != second['fixture_sha256']
            or first['model_sha256'] == second['model_sha256']
            or set(first['plate_cuts']) != set(second['plate_cuts'])):
        raise ValueError('Expected two refinements of the same fixture and physical cuts')
    a, b = first.get('local_mesh_control'), second.get('local_mesh_control')
    if mode == 'global':
        valid = (not a and not b and first['mesh_factor'] > second['mesh_factor']
                 and first['nodes'] < second['nodes'])
    elif mode == 'local':
        valid = (b and first['mesh_factor'] == second['mesh_factor'] and first['nodes'] < second['nodes']
                 and (not a and b['far_scale'] == 1 or a and a['target_mm'] > b['target_mm']
                      and {k:v for k,v in a.items() if k != 'target_mm'} ==
                          {k:v for k,v in b.items() if k != 'target_mm'}))
    elif mode == 'far':
        valid = (a and b and a['far_scale'] < b['far_scale'] and first['nodes'] > second['nodes']
                 and first['mesh_factor'] == second['mesh_factor']
                 and {k:v for k,v in a.items() if k != 'far_scale'} ==
                     {k:v for k,v in b.items() if k != 'far_scale'})
    else:
        raise ValueError('Unknown mesh comparison mode')
    if not valid:
        raise ValueError('Unexpected mesh change for '+mode+' study')
    tolerance = first['convergence_percent']
    if not 0 < tolerance < 100 or tolerance != second['convergence_percent']:
        raise ValueError('Inconsistent declared mesh tolerance')
    rows = []
    for name, a in first['plate_cuts'].items():
        b = second['plate_cuts'][name]
        if any(a[k] != b[k] for k in ('origin_mm', 'normal_axis','width_mm')):
            raise ValueError('Cut geometry changed')
        for comp in ('Mnn_Nmm_per_mm','Mnt_Nmm_per_mm'):
            for side in ('minus','plus'):
                delta = change(a['limits'][side][comp], b['limits'][side][comp])
                rows.append(dict(section=name,component=comp,side=side,**delta))
    return dict(mode=mode,mesh_factors=[first['mesh_factor'], second['mesh_factor']],
                tolerance_percent=tolerance, relative_denominator='max(abs(first),abs(second))',
                checked=len(rows), above_tolerance=[r for r in rows if r['percent'] > tolerance],
                largest_absolute_change=max(rows,key=lambda r:r['absolute']),
                maximum_relative_change=max(rows,key=lambda r:r['percent']),
                all_plate_strip_moments_within_tolerance=all(r['percent'] <= tolerance for r in rows),
                qualified_for_design=False)


def grout_contact(path):
    """Mean over the reported plate/grout contact area, excluding the lower nuts."""
    active = False
    result = None
    with Path(path).open() as lines:
        for line in lines:
            if 'statistics for slave set ' in line:
                fields = line.split()
                active = fields[4:9] == ['PLATE_BOTTOM,','master','set','GROUT_TOP','and'] and float(fields[-1]) == 1.
            elif active and 'area,  normal force (+ = tension) and shear force (size)' in line:
                values = next((s.split() for s in lines if s.strip()), [])
                if len(values) != 3 or result is not None:
                    raise ValueError('Missing or duplicate grout contact statistics')
                area, normal, shear = map(float,values)
                if not np.isfinite([area,normal,shear]).all() or area < 0 or (area == 0 and normal != 0):
                    raise ValueError('Invalid grout contact statistics')
                result = dict(area_mm2=area, normal_force_N=normal, shear_force_N=shear,
                              mean_compression_MPa=-normal/area if area else None)
                active = False
    if result is None:
        raise ValueError('No final plate/grout contact statistics')
    return result


def report(directories):
    from .section_study import study as plate_study
    from .anchor_equilibrium import study as anchor_study
    from .contact_actions import summarize
    cases = []
    for directory in directories:
        case = plate_study(directory)
        rod = anchor_study(directory)
        if rod['model_sha256'] != case['model_sha256'] or rod['output_sha256'] != case['output_sha256']:
            raise ValueError('Anchor and plate results do not belong to the same run')
        case['anchor_cuts'] = rod['anchors']
        contact = summarize(directory)
        case['contact_pairs'] = contact['pairs']
        case['grout_contact'] = grout_contact(Path(directory)/'base.dat')
        cases.append(case)
    if len(cases) < 2:
        raise ValueError('At least two completed refinements are required')
    return dict(qualified_for_design=False, cases=cases,
                comparisons=[compare(a,b) for a,b in zip(cases,cases[1:])])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directories', nargs='+', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.write_text(json.dumps(report(args.directories),separators=(',',':'),allow_nan=False)+'\n')
