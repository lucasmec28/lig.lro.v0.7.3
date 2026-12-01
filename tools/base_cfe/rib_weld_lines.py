"""Elastic line actions on the actual rib joints that can accommodate two fillets."""
import math
import sys
from pathlib import Path

import numpy as np


def fillet_group(segments, force, moment, origin, leg_mm=None):
    from lro.receiver_weld_group import elastic_weld_group_3d
    if leg_mm is not None and (not math.isfinite(leg_mm) or leg_mm<=0):
        raise ValueError('Invalid fillet leg')
    # With equal throats, uniform scaling cancels in the force per unit length.
    # A unit throat is only an integration weight if the leg is unspecified.
    leg = math.sqrt(2) if leg_mm is None else leg_mm
    lines = [dict(id=str(i+1),start_mm=a,end_mm=b,leg_mm=leg,fillet_count=1)
             for i,(a,b) in enumerate(segments)]
    r = elastic_weld_group_3d(lines,force,origin,moment)
    tip = r['critical_point']
    balance = r['equilibrium']
    if (max(abs(x) for x in balance['force_residual_N']) > 1e-5
            or max(abs(x) for x in balance['moment_origin_residual_Nmm']) > 1e-4):
        raise ValueError('Weld group failed equilibrium')
    return dict(peak_line_N_per_mm=math.sqrt(sum(x*x for x in tip['line_force_N_per_mm'])),
                peak_stress_MPa=r['max_stress_MPa'] if leg_mm is not None else None,
                critical_point_mm=tip['point_mm'],line=tip['segment'],centroid_mm=r['centroid_mm'],
                segments=[dict(id=s['id'],force_N=s['integrated_force_N'],
                          moment_about_origin_Nmm=s['integrated_moment_about_origin_Nmm'],
                          end_line_loads_N_per_mm=[pt['line_force_N_per_mm'] for pt in s['endpoint_stresses']])
                          for s in r['segments']],
                force_residual_N=balance['force_residual_N'],
                moment_residual_Nmm=balance['moment_origin_residual_Nmm'])


def detail_bounds(model, name, surface):
    c,local = model['input']['base']['connection'],model['input']['local']
    p = c['column']
    if name not in ('NA1','NA2','NM1','NM2','NM3','NM4') or surface not in ('plate','column'):
        raise ValueError('Unknown joint')
    web = name.startswith('NA')
    n = int(name[2:])
    sx = (-1 if n==1 else 1) if web else (-1 if n<=2 else 1)
    sy = 1 if n%2==0 else -1
    root = np.array([sx*p['d']/2 if web else sx*(p['d']-p['tf'])/2,
                     0. if web else sy*p['bf']/2,c['tp']])
    run = np.array([sx,0,0]) if web else np.array([0,sy,0])
    lateral = np.array([0,1,0]) if web else np.array([1,0,0])
    thick = c['stiffener_t'] if web else c['flange_stiffener_t']
    if surface=='plate':
        length=(local['plate_length']-p['d'])/2 if web else (local['plate_width']-p['bf'])/2
    else:
        run=np.array([0,0,1])
        length=c['stiffener_height'] if web else c['flange_stiffener_height']
    return root,run,lateral,length,thick


def line_demands(model, actions, details=None):
    """Optional detail per family and surface: leg_mm and centered effective_length_mm."""
    details = {} if details is None else details
    allowed = {'NA_plate','NA_column','NM_plate'}
    if set(details)-allowed:
        raise ValueError('Two fillets require a T joint. Unknown or coplanar details found.')
    result = {}
    origin = [0.,0.,model['input']['base']['connection']['tp']]
    for name, action in actions.items():
        result[name] = {}
        for surface in ('plate','column'):
            family = name[:2]+'_'+surface
            root,run,lateral,length,thick = detail_bounds(model,name,surface)
            centroid=root+run*length/2
            if family=='NM_column':
                # Coplanar extension. The receiving flange is narrower than the
                # rib in the fixture. The single fused section has full penetration.
                translated={}
                for method,w in action[surface].items():
                    f,m=np.asarray(w[:3]),np.asarray(w[3:])
                    translated[method]=dict(force_N=f.tolist(),moment_Nmm=(m-np.cross(centroid-origin,f)).tolist())
                result[name][surface]=dict(joint='coplanar', penetration='CJP',centroid_mm=centroid.tolist(),
                                          actions_about_joint=translated)
                continue
            d = details.get(family,{})
            if set(d)-{'leg_mm','effective_length_mm'}:
                raise ValueError('Unknown fillet detail fields')
            eff = d.get('effective_length_mm',length)
            if not math.isfinite(eff) or not 0<eff<=length:
                raise ValueError('Effective length outside the available joint')
            leg = d.get('leg_mm', model['input']['base']['connection'].get('rib_fillet_leg'))
            seg=[((centroid+side*thick/2*lateral-eff/2*run).tolist(),
                  (centroid+side*thick/2*lateral+eff/2*run).tolist()) for side in (-1,1)]
            methods={k:fillet_group(seg,w[:3],w[3:],origin,leg) for k,w in action[surface].items()}
            result[name][surface]=dict(joint='double_fillet',leg_mm=leg,available_mm=length,
                effective_length_mm=eff,length_basis='specified' if 'effective_length_mm' in d else 'full geometric length, diagnostic assumption',
                segments_mm=seg,methods=methods)
    return result


def load_packaged_weld_solver():
    # The program normally provides lro. The standalone diagnostic needs only
    # the packaged, pure-Python receiver weld solver, directly from its ZIP.
    root=Path(__file__).resolve().parents[2]
    if str(root/'codigo_lro.zip') not in sys.path:
        sys.path.append(str(root/'codigo_lro.zip'))
