"""Finite physical section and free-body checks for the compact stiffened NMV fixture."""
import argparse
import json
from hashlib import sha256
from pathlib import Path

import numpy as np

from .forces import component_forces, read_stresses
from .inspect_current import verified_run
from .plane_cuts import SectionField
from .results import frd_nodal, resultant
from .weld_face import lower_faces, project


def _vector(section):
    return np.r_[section['force_N'], section['moment_Nmm']]


def band_comparison(field, boundary_xyz, boundary_f, center, half_span, thickness, width):
    """Compare the mean across a band, about one fixed origin, by two routes.

    External nodal forces are weighted by a ramp. Virtual work gives the
    section resultant averaged over the same ramp. Nodal interpolation across
    an element straddling a ramp end introduces a discretization difference.
    Three Gauss points per interval exactly integrate the continuum cut
    polynomial for affine cells. Breakpoints are the mesh vertices.
    """
    low, high = center - half_span, center + half_span
    origin = np.array([center, 0., thickness / 2])
    weight = np.clip((boundary_xyz[:, 0] - low) / (high - low), 0., 1.)
    weighted = boundary_f * weight[:, None]
    external = np.r_[weighted.sum(axis=0), np.cross(boundary_xyz - origin, weighted).sum(axis=0)]
    active = (field.lo[:, 0] < high) & (field.hi[:, 0] > low)
    x = field.xyz[active, :4, 0].ravel()
    levels = np.unique(np.round(np.r_[low, x[(x > low) & (x < high)], high], 10))
    gauss, weights = np.polynomial.legendre.leggauss(3)
    average = np.zeros(6)
    for a, b in zip(levels, levels[1:]):
        for q, w in zip(gauss, weights):
            section = field.full_cut(0, (a + b + q * (b - a)) / 2, origin)
            if not np.isclose(section['area_mm2'], thickness * width, rtol=1e-7):
                raise ValueError('The reference band must cross the full unperforated half plate')
            average += _vector(section) * w * (b - a) / (2 * (high - low))
    return dict(x_mm=[low, high], origin_mm=origin.tolist(), integrated_section=average.tolist(),
                external_nodal_work=external.tolist(), difference=(average - external).tolist())


def plate_window(field, axis, level, low, high, thickness):
    transverse = 1 - axis
    origin = [0., 0., thickness/2]
    origin[axis], origin[transverse] = level, (high + low)/2
    width = high - low
    limits = {}
    for side in ('minus', 'plus'):
        section = field.cut(axis, level, origin, bounds=[(transverse, low, high)], side=side)
        if not np.isclose(section['area_mm2'], width*thickness, rtol=1e-7):
            raise ValueError(f'Incomplete plate window at axis {axis}, level {level}')
        z_first = np.asarray(section['z_first_traction_Nmm'])
        limits[side] = dict(**section, Mnn_Nmm_per_mm=z_first[axis]/width,
                            Mnt_Nmm_per_mm=z_first[transverse]/width)
    return dict(origin_mm=origin, normal_axis=axis, width_mm=width, limits=limits)


def plate_windows(c, local):
    p = c['column']
    flange, inside = p['d']/2, p['d']/2-p['tf']
    rib_edge, flange_tip = c['stiffener_t']/2, p['bf']/2
    half_width, half_length = local['plate_width']/2, local['plate_length']/2
    segments = (0., rib_edge, flange_tip, half_width)
    for x in (-flange, flange):
        for low, high in zip(segments, segments[1:]):
            yield f'x={x:g}, y=[{low:g},{high:g}]', 0, x, low, high
    for low, high in ((-flange,-inside), (-inside,inside), (inside,flange)):
        yield f'y={flange_tip:g}, x=[{low:g},{high:g}]', 1, flange_tip, low, high
    for low, high in ((-half_length,-flange),(flange,half_length)):
        yield f'y={rib_edge:g}, x=[{low:g},{high:g}]', 1, rib_edge, low, high


def study(directory, *, rib_offsets=()):
    directory = Path(directory)
    run, model = verified_run(directory)
    c = model['input']['base']['connection']
    local = model['input']['local']
    p = c['column']
    if not (model['symmetry_y'] and model.get('formulation') == 'frictionless_leveling_nut_contact_v1'
            and c['stiffener_detail'] == 'both' and run.get('model_sha256')):
        raise ValueError('This study requires the symmetric stiffened fixture with traceable model output')
    nodes = {int(k): xyz for k, xyz in model['nodes'].items()}
    disp = frd_nodal(directory/'base.frd', 'DISP')
    stresses = read_stresses(directory/'base.dat')

    def make_field(name):
        conn = [model['elements'][str(e)] for e in model['sets'][name]]
        return SectionField([[nodes[n] for n in row] for row in conn],
                            [[disp[n] for n in row] for row in conn], local['steel_E'], local['steel_nu'])

    thickness = c['tp']
    half_width = local['plate_width'] / 2
    plate = make_field('PLATE')
    equiv = component_forces(model, stresses, model['sets']['PLATE'])
    ids = list(equiv)
    xyz = np.array([nodes[i] for i in ids])
    forces = np.array([equiv[i] for i in ids])
    result = dict(qualified_for_design=False, mesh_factor=run['mesh_factor'],
                  nodes=len(nodes), elements=len(model['elements']), input_sha256=run['input_sha256'],
                  output_sha256=run['output_sha256'], model_sha256=run['model_sha256'],
                  global_equilibrium_error=run['normalized_equilibrium_error'],
                  plate_cuts={}, band_equilibrium={}, welded_assembly={})
    physical_inputs = dict(model_input=model['input'], assembly=model['assembly'],
                           symmetry_y=model['symmetry_y'], formulation=model['formulation'],
                           solver=run['executable_sha256'], contact=run['contact_method'],
                           penalty=run['normal_penalty_N_per_mm3'])
    result['fixture_sha256'] = sha256(json.dumps(physical_inputs,sort_keys=True,
        separators=(',',':'),allow_nan=False).encode()).hexdigest()
    result['convergence_percent'] = local['convergence_percent']
    if 'local_mesh_control' in model:
        result['local_mesh_control'] = model['local_mesh_control']
    for key, axis, level, low, high in plate_windows(c, local):
        result['plate_cuts'][key] = plate_window(plate, axis, level, low, high, thickness)
    x_flange = p['d']/2
    for x in (-x_flange, x_flange):
        result['band_equilibrium'][f'x={x:g}'] = band_comparison(
            plate, xyz, forces, x, p['tf']/4, thickness, half_width)

    if rib_offsets:
        # Trace the physical variation across the two web-rib edges. These
        # neighboring cuts supplement the original 22 convergence quantities.
        edge = c['stiffener_t'] / 2
        result['rib_edge_offsets'] = {}
        for offset in rib_offsets:
            level = edge + offset
            if not 0 < level < half_width:
                raise ValueError('Offset outside the half plate')
            wings = {}
            for name, low, high in (('negative_x', -local['plate_length']/2, -x_flange),
                                    ('positive_x', x_flange, local['plate_length']/2)):
                wings[name] = plate_window(plate, 1, level, low, high, thickness)
            result['rib_edge_offsets'][f'{offset:g}'] = wings

    # Cut the whole steel assembly just above the plate and again farther up.
    # Reassemble the geometry by component without double-counting their volumes.
    groups = [name for name in model['sets']
              if name in ('WEB', 'FLANGE1', 'FLANGE2') or name.startswith(('NA','NM'))]
    above = {group: make_field(group) for group in groups}
    upper_ids = [eid for name in groups for eid in model['sets'][name]]
    upper_forces = component_forces(model, stresses, upper_ids)
    interface = [i for i in upper_forces if abs(nodes[i][2]-thickness) < 1e-7]
    plate_nodes = {node for eid in model['sets']['PLATE'] for node in model['elements'][str(eid)]}
    if not interface or not set(interface) <= plate_nodes:
        raise ValueError('The column and stiffener group must share its entire root with the plate')
    # Negative bottom-face action on the upper body; normal is +z.
    root_action = -_vector(resultant(interface, upper_forces, nodes, origin=(0, 0, thickness)))
    applied = np.array([c['V'], -c['N'], c['M']])/2
    result['root_equilibrium'] = dict(
        origin_mm=[0, 0, thickness], nodes=len(interface), applied_Fx_Fz_My=applied.tolist(),
        assembled_Fx_Fz_My=root_action[[0,2,4]].tolist(),
        difference=(root_action[[0,2,4]]-applied).tolist())
    result['root_equilibrium']['by_component'] = project(
        lower_faces(model, nodes, groups, thickness), nodes,
        {i: -upper_forces[i] for i in interface}, [0, 0, thickness], symmetry_y=True)
    for dz in (0., 2., 10., 45.):
        z = thickness + dz
        origin = [0., 0., z]
        pieces = {name: field.cut(2, z, origin, side='plus') for name, field in above.items()}
        total = sum((_vector(s) for s in pieces.values()), start=np.zeros(6))
        reference = np.array([c['V'], -c['N'], c['M'] - dz*c['V']]) / 2
        selected = total[[0, 2, 4]]
        result['welded_assembly'][f'z={z:g}'] = dict(
            origin_mm=origin, components=pieces, resultant=total.tolist(),
            applied_Fx_Fz_My=reference.tolist(), error_Fx_Fz_My=(selected-reference).tolist())
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.write_text(json.dumps(study(args.directory), indent=2, allow_nan=False)+'\n')
