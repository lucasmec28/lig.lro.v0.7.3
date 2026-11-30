"""Preparation of the assembly specified by the user on 2026-11-30.

N, mm, MPa. This module records physical geometry separately from contact
idealizations. It neither solves the assembly nor qualifies its resistance.
Do not feed this specification to the historical friction/welded-washer model.
"""
import math

from .base_plate_details import grout_geometry


SHEAR_PATHS = ('anchor_bearing', 'shear_lug')


def prepare_contact(c, shear_path, *, lower_washer=False):
    """Prepare the confirmed assembly without filling missing hardware data.

    The user confirmed direct leveling-nut/plate and grout/plate contact,
    without a lower washer. This is the default assembly. An explicit
    ``lower_washer=None`` still means unknown, not absent, for other details.
    The path must be selected explicitly: legacy choices are not migrated
    silently. LocalBase retains the physical hole for drawings, net areas
    and collision checks. On 2026-11-30 the user explicitly authorized a
    fitted hole ONLY in the elastic anchor-bearing mesh, accepting its local
    stiffness effect. It fits the modeled pitch-diameter rod; the rod itself
    is not enlarged to its nominal diameter.
    """
    if shear_path not in SHEAR_PATHS:
        raise ValueError('Selecione contato haste–furo ou barra de cisalhamento.')
    if lower_washer is not None and type(lower_washer) is not bool:
        raise ValueError('Arruela inferior: informe sim, não ou pendente.')
    errors = c.validate()
    if errors:
        raise ValueError('; '.join(errors))
    grout = grout_geometry(c)
    if (c.block_xmin > -grout['bottom_L']/2 or
            c.block_xmax < grout['bottom_L']/2 or
            c.block_ymin > -grout['bottom_B']/2 or
            c.block_ymax < grout['bottom_B']/2):
        raise ValueError('O grout a 45° ultrapassa o bloco informado; não será recortado automaticamente.')

    hole = c.plate_hole
    analysis_hole = c.rod_pitch_diameter if shear_path == 'anchor_bearing' else hole
    pending = []
    if lower_washer is None:
        pending.append('Confirmar se existe arruela entre a porca de nivelamento e a placa.')
    pending.append('Informar dimensões e referência da porca de nivelamento para representar seu apoio.')
    if lower_washer is True:
        pending.append('Informar dimensões e referência da arruela inferior.')
    pending.extend([
        'Conferir a referência do furo físico para o diâmetro e detalhe selecionados.',
        'Concluir a validação do solver de contato e a convergência local antes de liberar o dimensionamento.',
    ])
    anchors = []
    for i, (x, y) in enumerate(c.anchor_coordinates, 1):
        anchors.append({
            'id': f'A{i}', 'x': x, 'y': y,
            'nominal_diameter': c.db,
            'pitch_diameter': c.rod_pitch_diameter,
            'physical_plate_hole': hole,
            'elastic_plate_hole': analysis_hole,
            'physical_radial_clearance': (hole-c.db)/2,
            # Diagnostic distance only, not a solver-specific contact offset.
            'pitch_surface_to_hole_distance': (hole-c.rod_pitch_diameter)/2,
            'analysis_initial_radial_clearance': 0. if shear_path == 'anchor_bearing' else None,
            'plate_shear_contact_enabled': shear_path == 'anchor_bearing',
        })
    return {
        'connection_type': 'base_fixed_contact_preparation', 'schema': 2,
        'input': c.to_dict(),
        'source': 'Definições do usuário, 30/11/2026; dimensões das entradas preservadas.',
        'shear_path': shear_path,
        'assembly': {
            'leveling_nut_present': True,
            'lower_washer_present': lower_washer,
            'washers_welded_to_plate': False,
            'grout_surrounds_rods': True,
            'rod_sleeve_in_grout': False,
        },
        'grout': {
            **grout, 'top_z': 0., 'bottom_z': -c.grout_t,
            'top_outline': _rectangle(c.L, c.B, 0.),
            'bottom_outline': _rectangle(grout['bottom_L'], grout['bottom_B'], -c.grout_t),
        },
        'anchors': anchors,
        'plate_net_plan_area': c.L*c.B-c.count*math.pi*hole**2/4,
        'elastic_plate_net_plan_area': c.L*c.B-c.count*math.pi*analysis_hole**2/4,
        'elastic_hole_geometry': {
            'physical_diameter_mm': hole,
            'analysis_diameter_mm': analysis_hole,
            'mode': 'fitted_to_modeled_rod' if shear_path == 'anchor_bearing' else 'physical_hole',
            'rod_diameter_mm': c.rod_pitch_diameter,
            'source': 'Usuário autorizou furo ajustado somente no modelo elástico, 30/11/2026.',
            'drawing_and_resistance_use_physical_hole': True,
            'local_stiffness_changed': shear_path == 'anchor_bearing',
        },
        'contact_requirements': {
            'plate_grout_normal': 'compression_and_opening',
            'plate_grout_initial_normal_gap': 0.,
            'plate_grout_friction_coefficient': 0.,
            # A separate contact patch, not an extra bearing area superposed
            # on the grout. Hardware dimensions remain required below.
            'plate_leveling_nut_normal': ('compression_and_opening'
                                         if lower_washer is False else None),
            'plate_leveling_nut_initial_normal_gap': (0.
                                                    if lower_washer is False else None),
            'grout_contact_excludes_lower_hardware_footprint': True,
            'anchor_hole': 'normal_contact_not_tie',
            'combine_anchor_and_lug_shear': False,
            'anchor_axial_action_retained': True,
            'perfect_anchor_plate_fixity_assumed': False,
            'grout_rod_bond_inferred_from_enclosure': False,
            'equal_anchor_shear_assumed': False,
        },
        'pending': pending,
        'solver_ready': False,
        'qualified_for_design': False,
    }


def _rectangle(length, width, z):
    return [[-length/2, -width/2, z], [length/2, -width/2, z],
            [length/2, width/2, z], [-length/2, width/2, z]]
