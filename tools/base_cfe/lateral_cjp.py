"""Section actions of the full-penetration butt between each lateral rib and flange."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from .inspect_current import verified_run
from .plane_cuts import SectionField
from .results import frd_nodal


def upper_end(rib_field, flange_field, x, y, ztop, thickness, outward, band=1.0):
    """Two direct traces and a free-body check of the complete unloaded rib tip.

    All wrenches use the +y normal and the same reference point. The horizontal
    cut carries traction on the lower face of the cap, whose outward normal is -z.
    The joint face, as seen by the isolated rib, has outward normal -outward*y.
    """
    if outward not in (-1, 1) or min(band, thickness) <= 0:
        raise ValueError("Invalid CJP cap orientation or size")
    origin = [x, y, ztop-band/2]
    bounds = [(0, x-thickness/2, x+thickness/2), (2, ztop-band, ztop)]
    traces = {}
    for name, field, side in (("rib", rib_field, outward), ("flange", flange_field, -outward)):
        a = field.cut(1, y, origin, bounds=bounds, side="plus" if side > 0 else "minus")
        if not math.isclose(a["area_mm2"], thickness*band, rel_tol=1e-7):
            raise ValueError("Incomplete effective CJP tip")
        traces[name] = {k: a[k] for k in ("force_N", "moment_Nmm", "area_mm2")}
    cap = {}
    for side in ("plus", "minus"):
        a = rib_field.cut(2, ztop-band, origin, side=side)
        if a["area_mm2"] <= 0 or (side == "minus" and not math.isclose(
                a["area_mm2"], cap["plus"]["area_mm2"], rel_tol=1e-7)):
            raise ValueError("Incomplete horizontal tip cut")
        cap[side] = {k: (-outward*np.array(a[k])).tolist() for k in ("force_N", "moment_Nmm")}
        cap[side]["area_mm2"] = a["area_mm2"]
    return dict(origin_mm=origin, length_mm=band, traces=traces, horizontal_cut=cap)


def section(field, side, x, y, bottom, height, thickness):
    """Integrate both the full interface and fixed 1 mm lengths in the +y convention."""
    origin = np.array([x, y, bottom+height/2])
    def cut(z0,z1):
        bounds = [(0,x-thickness/2,x+thickness/2),(2,z0,z1)]
        val = field.cut(1,y,origin,bounds=bounds,side=side)
        if not math.isclose(val['area_mm2'],thickness*(z1-z0),rel_tol=1e-7):
            raise ValueError('Incomplete lateral CJP cross-section')
        return val
    total = cut(bottom,bottom+height)
    edges = [*np.arange(0.,height),height]
    rows, forces, moments = [], [], []
    for lo, hi in zip(edges,edges[1:]):
        val = cut(bottom+lo,bottom+hi)
        forces.append(val['force_N'])
        moments.append(val['moment_Nmm'])
        fx,fy,fz = np.array(val['force_N'])/(hi-lo)
        rows.append(dict(height_mm=[float(lo),float(hi)],normal_N_per_mm=fy,
                         shear_N_per_mm=math.hypot(fx,fz)))
    for parts,whole in ((forces,total['force_N']),(moments,total['moment_Nmm'])):
        if not np.allclose(np.sum(parts,axis=0),whole,rtol=1e-7,atol=1e-5):
            raise ValueError('CJP length strips do not recover the section wrench')
    return dict(area_mm2=total['area_mm2'],force_N=total['force_N'],moment_Nmm=total['moment_Nmm'],
                origin_mm=origin.tolist(),unit_lengths=rows)


def review(directory):
    run,m=verified_run(directory)
    if not m.get('solid_rib_fillets'):
        raise ValueError('Expected the global solid-weld assembly')
    c,local=m['input']['base']['connection'],m['input']['local']
    p=c['column']
    t=min(p['tf'],c['flange_stiffener_t'])
    u=frd_nodal(directory/'base.frd','DISP')
    result={}
    for idx in range(1,5):
        rib='NM'+str(idx)
        if rib not in m['sets']:
            continue
        sx,sy=(-1 if idx<3 else 1),(-1 if idx%2 else 1)
        x,y=sx*(p['d']-p['tf'])/2,sy*p['bf']/2
        flange='FLANGE1' if sx==-1 else 'FLANGE2'
        readings={}
        for group,side in ((rib,'plus' if sy>0 else 'minus'),(flange,'minus' if sy>0 else 'plus')):
            conn=[m['elements'][str(e)] for e in m['sets'][group]]
            xyz=np.array([[m['nodes'][str(n)] for n in row] for row in conn])
            disp=np.array([[u[n] for n in row] for row in conn])
            field=SectionField(xyz,disp,local['steel_E'],local['steel_nu'])
            readings[group]=section(field,side,x,y,c['tp'],c['flange_stiffener_height'],t)
        result[rib]=readings
    if not result:
        raise ValueError('No coplanar rib/flange joints in the mesh')
    return dict(model_sha256=run['model_sha256'],outputs=run['output_sha256'],joints=result,
                common_normal='+y',symmetry_y=m['symmetry_y'],qualified_for_design=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    args.output.write_text(json.dumps(review(args.directory),allow_nan=False,separators=(',',':'))+'\n')
