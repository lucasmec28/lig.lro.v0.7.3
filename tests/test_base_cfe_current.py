"""Current-contact geometry and deck checks; no structural qualification."""
from dataclasses import replace
import math

import pytest

from test_base_local_geometry import local_case  # activates the source overlay
from tools.base_cfe.mesh import ContactAssembly,generate
from tools.base_cfe.current import fixture
from tools.base_cfe.deck import write
from tools.base_cfe.contact_patch import make_input


@pytest.mark.parametrize('path',['anchor_bearing','shear_lug'])
def test_current_assembly_requires_actual_nut_support_and_explicit_hardware(path):
    c,a=fixture('nmv',path)
    a.validate(c)
    for altered in (replace(a,lower_nut_diameter=a.plate_hole),
                    replace(a,lower_nut_height=c.grout_t+1),
                    replace(a,hardware_reference=''),replace(a,washer_welded=True),
                    replace(a,washer_friction=.1),replace(a,plate_hole=c.db)):
        with pytest.raises(ValueError):altered.validate(c)


def test_zero_clearance_card_preserves_physical_node_coordinates_and_material():
    plain,_=make_input('mortar',physical_gap=2.,friction_coefficient=0.)
    adjusted,_=make_input('mortar',physical_gap=2.,clearance_override=0.,friction_coefficient=0.)
    # Only contact initialization changes, not nodes/elements/materials/loads.
    assert adjusted.replace('*CLEARANCE,MASTER=MASTER,SLAVE=SLAVE,VALUE=0.0\n','')==plain
    assert '*FRICTION' not in adjusted and 'ADJUST=' not in adjusted


@pytest.mark.parametrize('path',['anchor_bearing','shear_lug'])
def test_real_mesh_keeps_contact_bodies_separate_and_shear_paths_exclusive(tmp_path,path):
    pytest.importorskip('gmsh')
    c,a=fixture('nmv',path)
    model=generate(c,a,tmp_path,symmetry_y=True,mesh_factor=3.)
    with pytest.raises(ValueError,match='mortar'):
        write(model,tmp_path)
    write(model,tmp_path,contact_method='penalty',normal_penalty=1e6)
    assert model['minimum_jacobian']>0
    assert not model['qualified_for_design']
    pairs=model['contact_pairs']
    assert len([p for p in pairs if p['initial_clearance']==0.])==(2 if path=='anchor_bearing' else 0)
    assert ('LUG' in model['sets'])==(path=='shear_lug')
    for pair in pairs:
        slave={n for f in model['faces'][pair['slave']] for n in f}
        master={n for f in model['faces'][pair['master']] for n in f}
        assert slave and master and not slave&master
    for i in (2,4):
        hole_nodes={n for f in model['faces'].get(f'PLATE_A{i}_HOLE',[]) for n in f}
        x,y=c.anchor_coordinates[i-1]
        for n in hole_nodes:
            px,py,pz=model['nodes'][n]
            assert math.hypot(px-x,py-y)==pytest.approx(11.,abs=1e-6)
    text=(tmp_path/'base.inp').read_text()
    assert '*FRICTION' not in text
    assert '*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR\n1000000.0' in text
    assert ('*CLEARANCE' in text)==(path=='anchor_bearing')
    # The two lower nuts are real elastic volumes in the half-model.
    assert all(model['sets'][f'A{i}_LOWER_NUT'] for i in (2,4))
    assert 'WASHER' not in ' '.join(n for n in model['sets'] if 'LOWER' in n)
