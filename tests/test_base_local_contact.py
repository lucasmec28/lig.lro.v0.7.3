"""Current assembly preparation; these tests do not qualify an FE solution."""
from dataclasses import replace
import json
import math

import pytest

from test_base_local_geometry import local_case
from tools.base_cfe.deck import write


def test_fitted_elastic_hole_does_not_change_physical_holes_or_net_areas():
    c = local_case()
    before = c.to_dict()
    spec = c.prepare_contact('anchor_bearing')
    assert c.to_dict() == before
    assert spec['input'] == before
    for anchor in spec['anchors']:
        assert anchor['physical_plate_hole'] == 33.
        assert anchor['elastic_plate_hole'] == 17.
        assert anchor['physical_radial_clearance'] == pytest.approx(6.975)
        assert anchor['pitch_surface_to_hole_distance'] == pytest.approx(8.)
        assert anchor['analysis_initial_radial_clearance'] == 0.
        assert anchor['nominal_diameter'] == 19.05
        assert anchor['pitch_diameter'] == 17.
    # Physical hole area remains removed even with zero *contact* clearance.
    assert spec['plate_net_plan_area'] == pytest.approx(600*450-8*math.pi*33**2/4)
    assert spec['elastic_plate_net_plan_area'] == pytest.approx(600*450-8*math.pi*17**2/4)
    assert spec['elastic_hole_geometry']['mode']=='fitted_to_modeled_rod'


def test_grout_slope_is_geometry_not_an_enlarged_plate_bearing_area():
    g = local_case().prepare_contact('anchor_bearing')['grout']
    assert g['top_outline'] == [[-300., -225., 0.], [300., -225., 0.],
                                [300., 225., 0.], [-300., 225., 0.]]
    assert g['bottom_outline'] == [[-340., -265., -40.], [340., -265., -40.],
                                   [340., 265., -40.], [-340., 265., -40.]]
    assert g['plate_area'] == 270000.
    assert g['footprint'] == 360400.


@pytest.mark.parametrize('limits', [
    {'block_xmin': -320.}, {'block_xmax': 320.},
    {'block_ymin': -240.}, {'block_ymax': 240.},
])
def test_grout_must_fit_all_four_block_edges_without_silent_clipping(limits):
    c = local_case()
    c = replace(c, base=replace(c.base, **limits))
    assert not c.validate()  # The plate fits, but its 45-degree skirt does not.
    with pytest.raises(ValueError, match='grout a 45° ultrapassa'):
        c.prepare_contact('anchor_bearing')


@pytest.mark.parametrize('path', ['anchor_bearing', 'shear_lug'])
def test_only_selected_shear_route_is_enabled_and_axial_loads_survive(path):
    c = local_case()
    spec = c.prepare_contact(path)
    assert len(spec['anchors']) == c.count
    assert all(a['plate_shear_contact_enabled'] == (path == 'anchor_bearing')
               for a in spec['anchors'])
    req = spec['contact_requirements']
    assert req['plate_grout_friction_coefficient'] == 0.
    assert req['anchor_axial_action_retained']
    assert not req['combine_anchor_and_lug_shear']
    assert not req['equal_anchor_shear_assumed']
    assert not req['perfect_anchor_plate_fixity_assumed']
    assert not req['grout_rod_bond_inferred_from_enclosure']
    # Confirmed default: both contacts initially seated, no hidden washer.
    assert spec['assembly']['lower_washer_present'] is False
    assert req['plate_grout_initial_normal_gap'] == 0.
    assert req['plate_leveling_nut_normal'] == 'compression_and_opening'
    assert req['plate_leveling_nut_initial_normal_gap'] == 0.
    assert req['grout_contact_excludes_lower_hardware_footprint']
    assert not any('arruela' in p.lower() for p in spec['pending'])
    assert spec['input']['base']['connection']['N'] == c.N
    assert spec['input']['base']['connection']['M'] == c.M
    assert spec['input']['base']['connection']['V'] == c.V


@pytest.mark.parametrize('path', ['friction', 'welded_washer', 'combined', None])
def test_legacy_or_unspecified_shear_routes_are_not_automatically_migrated(path):
    with pytest.raises(ValueError, match='Selecione contato'):
        local_case().prepare_contact(path)


@pytest.mark.parametrize('washer', [None, False, True])
def test_leveling_nut_does_not_silently_introduce_or_remove_a_lower_washer(washer):
    spec = local_case().prepare_contact('anchor_bearing', lower_washer=washer)
    assert spec['assembly']['leveling_nut_present']
    assert spec['assembly']['lower_washer_present'] is washer
    assert not spec['assembly']['washers_welded_to_plate']
    assert spec['assembly']['grout_surrounds_rods']
    assert not spec['assembly']['rod_sleeve_in_grout']
    assert any('Confirmar se existe' in p for p in spec['pending']) == (washer is None)
    assert (spec['contact_requirements']['plate_leveling_nut_normal'] is not None) == (washer is False)
    assert json.loads(json.dumps(spec)) == spec
    assert not spec['solver_ready'] and not spec['qualified_for_design']


def test_preparation_cannot_be_run_with_historical_friction_solver(tmp_path):
    spec = local_case().prepare_contact('anchor_bearing')
    with pytest.raises(ValueError, match='solver histórico'):
        write(spec, tmp_path)
    assert not (tmp_path/'base.inp').exists()


def test_invalid_lower_washer_answer_is_not_treated_as_true():
    with pytest.raises(ValueError, match='Arruela inferior'):
        local_case().prepare_contact('anchor_bearing', lower_washer='não')
