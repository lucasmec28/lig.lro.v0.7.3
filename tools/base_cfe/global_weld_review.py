"""Integrate plate-strip moments and mean traction on solid weld throats in a global run."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from .anchor_equilibrium import study as anchor_study
from .contact_actions import read_pairs
from .curved_plate_window import checked_window
from .forces import EDGES, POINTS, read_stresses
from .inspect_current import verified_run
from .plane_cuts import SectionField
from .results import frd_nodal
from .section_review import change
from .section_study import plate_window, plate_windows
from .strip_balance import read_patch


def throats(model, name):
    """Yield physical rectangular throats of the fused horizontal/vertical solid."""
    _, rib, suffix = name.split('_')
    c = model['input']['base']['connection']
    local = model['input']['local']
    p = c['column']
    side = {'P':1, 'M':-1}[suffix]
    vertical = np.array([0.,0.,1.])
    if rib.startswith('NA'):
        sign = {'NA1':-1,'NA2':1}[rib]
        axis = np.array([sign,0.,0.])
        center = np.array([sign*p['d']/2,0.,c['tp']])
        length = (local['plate_length']-p['d'])/2
        thick = c['stiffener_t']
    else:
        sx, sy = {'NM1':(-1,-1),'NM2':(-1,1),'NM3':(1,-1),'NM4':(1,1)}[rib]
        axis = np.array([0.,sy,0.])
        center = np.array([sx*(p['d']-p['tf'])/2,sy*p['bf']/2,c['tp']])
        length = (local['plate_width']-p['bf'])/2
        thick = c['flange_stiffener_t']
    outward = side*np.cross(vertical,axis)
    root = center + outward*thick/2
    yield 'placa',root,axis*length,outward,vertical
    if rib.startswith('NA'):
        yield 'mesa',root,vertical*c['stiffener_height'],outward,axis


def gauss_vertices(gauss, rotation):
    """Linear stress field of each affine C3D10, from the four solver integration points."""
    gauss = np.asarray(gauss)
    if gauss.ndim!=3 or gauss.shape[1:]!=(4,6) or not np.isfinite(gauss).all():
        raise ValueError('Four finite solver stress tensors per cell are required')
    barycentric = np.column_stack((1-POINTS.sum(axis=1),POINTS))
    vertices = np.einsum('ij,ejk->eik',np.linalg.inv(barycentric),gauss)
    tensor = vertices[:,:,np.array([[0,3,4],[3,1,5],[4,5,2]])]
    return rotation@tensor@rotation.T


def throat_cut(xyz, u, material, leg, root, span, outward, receiver_normal, *, gauss=None, unit_lengths=False):
    # Proper orthonormal basis. The clipping window restricts a joined corner
    # to the nominal throat of the particular weld being measured.
    n = (outward-receiver_normal)/np.sqrt(2)
    d = (outward+receiver_normal)/np.sqrt(2)
    rotation = np.array([np.cross(n,d), n, d])
    field = SectionField(xyz@rotation.T, u@rotation.T, *material)
    if gauss is not None:
        field.stress = gauss_vertices(gauss,rotation)
    start, end = rotation@root, rotation@(root+span)
    depth = leg/np.sqrt(2)
    bounds = [(0,min(start[0],end[0]),max(start[0],end[0])),(2,start[2],start[2]+depth)]
    expected = np.linalg.norm(span)*depth
    result = {}
    for side in ('minus','plus'):
        cut = field.cut(1,start[1],start,bounds=bounds,side=side)
        area = cut['area_mm2']
        if not np.isclose(area,expected,rtol=1e-7):
            raise ValueError(f'Incomplete weld throat: {area} / {expected}')
        force = rotation.T@cut['force_N']
        result[side] = dict(area_mm2=area,force_N=force.tolist(),mean_MPa=float(np.linalg.norm(force)/area))
        if unit_lengths:
            length = float(np.linalg.norm(span))
            edges = [*np.arange(0., length), length]
            along = np.sign(end[0]-start[0])
            pieces = []
            for lo, hi in zip(edges, edges[1:]):
                a, b = sorted((start[0] + along*lo, start[0] + along*hi))
                segment = field.cut(1, start[1], start, bounds=[(0,a,b), bounds[1]], side=side)
                if not np.isclose(segment["area_mm2"], (hi-lo)*depth, rtol=1e-7):
                    raise ValueError("Incomplete unit length of weld throat")
                vector = rotation.T @ segment["force_N"]
                pieces.append(dict(length_interval_mm=[float(lo),float(hi)], force_N=vector.tolist(),
                                   resultant_N_per_mm=float(np.linalg.norm(vector)/(hi-lo))))
            if not np.allclose(np.sum([v["force_N"] for v in pieces],axis=0),force,rtol=1e-7,atol=1e-5):
                raise ValueError("Unit lengths do not recover the whole weld force")
            result[side]["unit_lengths"] = pieces
    return result


def torsion_layers(field, edge, low, high, top, leg, reference):
    """Partition the original twisting moment, keeping its full-width midplane origin."""
    levels = sorted({0.,top/2,top-leg,top-leg/2,top-1.,top})
    if levels[0] < 0:
        raise ValueError('Layer study requires a plate thicker than the fillet leg')
    result = {}
    for side in ('minus','plus'):
        rows=[]
        for z0,z1 in zip(levels,levels[1:]):
            cut=field.cut(1,edge,reference['origin_mm'],bounds=[(0,low,high),(2,z0,z1)],side=side)
            if not np.isclose(cut['area_mm2'],(high-low)*(z1-z0),rtol=1e-7):
                raise ValueError('Incomplete plate layer')
            rows.append(dict(z_mm=[z0,z1],Mnt_Nmm_per_mm=cut['z_first_traction_Nmm'][0]/(high-low)))
        total=sum(row['Mnt_Nmm_per_mm'] for row in rows)
        if not np.isclose(total,reference['limits'][side]['Mnt_Nmm_per_mm'],atol=1e-7):
            raise ValueError('Layer integrals do not recover the complete twisting moment')
        result[side]=rows
    return result


def mesh_samples(model,nodes):
    """Median of the mean six vertex-edge lengths in fixed physical regions."""
    c=model['input']['base']['connection']
    samples={}
    for group,label in (('W_NA2_P','positive_central_fillet'),('PLATE','plate_near_central_roots'),
                        ('FLANGE2','upper_column'),('FOOTING','deep_footing')):
        conn=np.array([model['elements'][str(e)][:4] for e in model['sets'][group]])
        xyz=nodes[conn]
        x,y,z=xyz.mean(axis=1).T
        if group=='PLATE':
            xyz=xyz[(abs(x)>c['column']['d']/2)&(abs(y-c['stiffener_t']/2)<2)&(z>=c['tp']-3)]
        elif group=='FLANGE2':
            xyz=xyz[z>c['tp']+2.5*c['column']['d']]
        elif group=='FOOTING':
            xyz=xyz[z<-(c['grout_t']+(c['hef']+c['block_h'])/2)]
        if len(xyz)==0:
            raise ValueError('Empty mesh sampling region '+label)
        h=np.mean([np.linalg.norm(xyz[:,i]-xyz[:,j],axis=1) for i,j in EDGES],axis=0)
        samples[label]=dict(cells=len(h),median_mean_edge_mm=float(np.median(h)))
    return samples


def whole_rib_throats(directory, mesh_path, *, unit_lengths=False):
    """Measure the complete horizontal and vertical fillets on the uncut web rib."""
    record, xyz, displacement, groups, material, prescribed = read_patch(directory)
    model = json.loads(mesh_path.read_text())
    signature = hashlib.sha256(json.dumps(model, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if not record.get('complete_web_rib') or signature != record['parent_mesh']:
        raise ValueError('The submodel requires its original complete web-rib mesh')
    window = record['window']
    sign = 1 if window[3] > 0 else -1
    rib, weld = ('NA2', 'W_NA2_P') if sign > 0 else ('NA1', 'W_NA1_M')
    if any(np.intersect1d(np.unique(groups[g]), list(prescribed)).size for g in (rib, weld)):
        raise ValueError('A prescribed cut crosses the rib or its weld')
    conn = groups[weld]
    leg = model['solid_rib_fillets']['leg_mm']
    values = {weld + '/' + joint: throat_cut(xyz[conn], displacement[conn], material, leg, *geom, unit_lengths=unit_lengths)
              for joint, *geom in throats(model, weld)}
    return dict(throats=values, leg_mm=leg, geometry_sha256=signature, solution_frd_sha256=record['frd_sha256'],
                source_frd_sha256=record.get('boundary_source_frd') or record['parent_frd'],
                qualified_for_design=False)


def review(directory):
    run, model = verified_run(directory)
    u = frd_nodal(directory/'base.frd','DISP')
    result = integrate(model, run, u, directory)
    result['a4_plate_lower_face'] = anchor_study(directory)['anchors']['A4']['plate_lower_face']
    return result


def integrate(model, run, displacements, directory):
    controls = model['solid_rib_fillets']
    local = model['input']['local']
    c = model['input']['base']['connection']
    material = (local['steel_E'],local['steel_nu'])
    # The FE export numbers nodes consecutively from 1.
    nodes = np.zeros((len(model['nodes'])+1,3))
    u = np.zeros_like(nodes)
    for key, point in model['nodes'].items():
        nodes[int(key)] = point
        u[int(key)] = displacements[int(key)]
    def coordinates(name):
        conn = np.array([model['elements'][str(e)] for e in model['sets'][name]])
        return nodes[conn],u[conn]
    plate_xyz, plate_u = coordinates('PLATE')
    plate = SectionField(plate_xyz,plate_u,*material)
    windows = {key:plate_window(plate,axis,level,low,high,c['tp'])
               for key,axis,level,low,high in plate_windows(c,local)}
    leg = controls['leg_mm']
    edge = c['stiffener_t']/2
    layers = {}
    for key,axis,level,low,high in plate_windows(c,local):
        if axis==1 and level==edge:
            layers[key]=torsion_layers(plate,edge,low,high,c['tp'],leg,windows[key])
    offsets = {}
    for offset in (-2.,-1.,1.,2.,leg):
        for sign in (-1,1):
            low, high = sorted([sign*c['column']['d']/2,sign*local['plate_length']/2])
            offsets[f'{sign:+d}/{offset:+g}'] = checked_window(plate,plate_u,material,1,edge+offset,low,high,c['tp'])
    # Trace the flange-tip bending windows and the near-zero twisting window
    # at the positive flange, without moving any of the acceptance sections.
    neighbors = {}
    flange, flange_tip = c['column']['d']/2,c['column']['bf']/2
    for offset in (-2.,-1.,1.,2.):
        for sign in (-1,1):
            low,high=sorted((sign*(flange-c['column']['tf']),sign*flange))
            key=f'flange_tip/{sign:+d}/{offset:+g}'
            neighbors[key]=checked_window(plate,plate_u,material,1,flange_tip+offset,low,high,c['tp'])
        key=f'positive_flange/{offset:+g}'
        neighbors[key]=checked_window(plate,plate_u,material,0,flange+offset,flange_tip,
                                      local['plate_width']/2,c['tp'])
    stresses = read_stresses(directory/'base.dat')
    def gauss_for(name):
        return np.array([stresses[e] for e in model['sets'][name]])
    plate.stress = gauss_vertices(gauss_for('PLATE'),np.eye(3))
    gauss_edges = {key:plate_window(plate,axis,level,low,high,c['tp'])
                   for key,axis,level,low,high in plate_windows(c,local) if axis==1 and level==edge}
    welds, gauss_welds = {}, {}
    for name in sorted(model['sets']):
        if name.startswith('W_'):
            xyz, values = coordinates(name)
            for joint, *geometry in throats(model,name):
                welds[name+'/'+joint] = throat_cut(xyz,values,material,leg,*geometry)
                gauss_welds[name+'/'+joint] = throat_cut(xyz,values,material,leg,*geometry,gauss=gauss_for(name))
    contact = read_pairs(directory/'base.dat',[(p['slave'],p['master']) for p in model['contact_pairs']])
    diagnostics = json.loads((directory/'diagnostics.json').read_text())
    recovery = json.loads((directory/'interface_forces.json').read_text())
    fixture = [model[k] for k in ('input','assembly','symmetry_y','formulation','local_mesh_control','mesh_factor')]
    fixture.extend([leg,controls['root_growth'],run['executable_sha256'],run['normal_penalty_N_per_mm3'],
                    run['contact_method'],run['linear_solver'],run['kinematics']])
    return dict(qualified_for_design=False,fixture_sha256=hashlib.sha256(json.dumps(fixture,sort_keys=True).encode()).hexdigest(),
                input_sha256=run['input_sha256'],output_sha256=run['output_sha256'],model_sha256=run['model_sha256'],
                nodes=len(nodes)-1,elements=len(model['elements']),mesh_mm=controls['target_mm'],
                section_refinement=model.get('section_refinement'),
                upper_washer_gap_mm=controls['upper_washer_gap_mm'],minimum_jacobian=model['minimum_jacobian'],
                global_equilibrium_error=run['normalized_equilibrium_error'],convergence_percent=local['convergence_percent'],
                plate_cuts=windows,neighboring_cuts=offsets,flange_junction_neighbors=neighbors,
                throats=welds,torsion_layers=layers,
                half_model_contact_N_Nmm={s+'/'+m:v.tolist() for (s,m),v in contact.items()},
                support=diagnostics['support'], anchor_tip_actions=diagnostics['anchor_end_actions'],
                gauss_point_check=dict(throats=gauss_welds,plate_edges=gauss_edges),
                observed_mesh_sizes=mesh_samples(model,nodes), support_stress_recovery_error=recovery['normalized_difference'],
                solver_seconds=run['elapsed_seconds'])


def compare(a,b):
    first, second = a.get('section_refinement'), b.get('section_refinement')
    if second:
        # During targeted refinement the background weld field stays fixed.
        base_h = first['target_mm'] if first else a['mesh_mm']
        same_bands = not first or ({k:v for k,v in first.items() if k != 'target_mm'} ==
                                   {k:v for k,v in second.items() if k != 'target_mm'})
        finer = same_bands and a['mesh_mm'] == b['mesh_mm'] and 0 < second['target_mm'] < base_h
    else:
        finer = not first and a['mesh_mm'] > b['mesh_mm']
    if (not a.get('fixture_sha256') or not 0<a['convergence_percent']<100
            or a['fixture_sha256']!=b['fixture_sha256'] or a['model_sha256']==b['model_sha256']
            or not finer or a['nodes']>=b['nodes'] or a['convergence_percent']!=b['convergence_percent']):
        raise ValueError('Expected ordered refinements of the same global welded fixture')
    out = {}
    groups=['plate_cuts','neighboring_cuts','throats']
    if 'flange_junction_neighbors' in a or 'flange_junction_neighbors' in b:
        if not all('flange_junction_neighbors' in case for case in (a,b)):
            raise ValueError('Flange-tip window studies differ')
        groups.append('flange_junction_neighbors')
    for group in groups:
        if a[group].keys()!=b[group].keys():
            raise ValueError('Compared physical sections differ')
        rows = {}
        for key,left in a[group].items():
            right=b[group][key]
            if group=='throats':
                if any(not np.isclose(left[f]['area_mm2'],right[f]['area_mm2'],rtol=1e-7)
                       for f in ('minus','plus')):
                    raise ValueError('Compared throat areas differ')
                metrics=('mean_MPa',)
            else:
                if any(left[k]!=right[k] for k in ('origin_mm','normal_axis','width_mm')):
                    raise ValueError('Compared plate section geometry differs')
                left,right=left['limits'],right['limits']
                metrics=('Mnn_Nmm_per_mm','Mnt_Nmm_per_mm')
            for metric in metrics:
                rows[key+'/'+metric]={face:change(left[face][metric],right[face][metric]) for face in ('minus','plus')}
        out[group]=rows
    return out


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases',nargs='+',type=Path)
    parser.add_argument('--output',required=True,type=Path)
    parser.add_argument('--whole-rib-mesh',type=Path,help='Read complete web-rib submodels and use this parent mesh geometry')
    args=parser.parse_args()
    if args.whole_rib_mesh is None:
        cases=[review(path) for path in args.cases]
        result=dict(cases=cases,comparisons=[compare(a,b) for a,b in zip(cases,cases[1:])],qualified_for_design=False)
    else:
        result=dict(cases=[whole_rib_throats(path,args.whole_rib_mesh) for path in args.cases],qualified_for_design=False)
    args.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
