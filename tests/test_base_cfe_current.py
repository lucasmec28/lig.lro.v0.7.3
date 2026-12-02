"""Current-contact geometry and deck checks; no structural qualification."""
from dataclasses import replace
import math

import pytest

from test_base_local_geometry import local_case  # activates the source overlay
from tools.base_cfe.mesh import ContactAssembly,generate
from tools.base_cfe.current import fixture
from tools.base_cfe.deck import write
from tools.base_cfe.contact_patch import make_input
from lro.base_plate_details import fixed_base_washer_geometry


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
    before=c.to_dict()
    model=generate(c,a,tmp_path,symmetry_y=True,mesh_factor=3.)
    with pytest.raises(ValueError,match='mortar'):
        write(model,tmp_path)
    write(model,tmp_path,contact_method='penalty',normal_penalty=1e6)
    assert model['minimum_jacobian']>0
    assert not model['qualified_for_design']
    pairs=model['contact_pairs']
    assert all(p['initial_clearance'] is None for p in pairs)
    assert c.to_dict()==before
    assert model['input']==before and model['assembly']['plate_hole']==22.
    assert fixed_base_washer_geometry(c.base)['plate_hole']==22.
    assert model['preparation']['plate_net_plan_area']==pytest.approx(c.L*c.B-c.count*math.pi*22.**2/4)
    assert ('LUG' in model['sets'])==(path=='shear_lug')
    for pair in pairs:
        slave={n for f in model['faces'][pair['slave']] for n in f}
        master={n for f in model['faces'][pair['master']] for n in f}
        assert slave and master and not slave&master
    for i in (2,4):
        hole_nodes={n for f in model['faces'].get(f'PLATE_A{i}_HOLE',[]) for n in f}
        assert hole_nodes
        x,y=c.anchor_coordinates[i-1]
        for n in hole_nodes:
            px,py,pz=model['nodes'][n]
            expected=c.rod_pitch_diameter/2 if path=='anchor_bearing' else a.plate_hole/2
            assert math.hypot(px-x,py-y)==pytest.approx(expected,abs=1e-6)
        if path=='anchor_bearing':
            rod={tuple(model['nodes'][n]) for f in model['faces'][f'A{i}_PLATE_SHAFT'] for n in f}
            assert {tuple(model['nodes'][n]) for n in hole_nodes}==rod
    text=(tmp_path/'base.inp').read_text()
    write(model,tmp_path,contact_method='penalty',normal_penalty=1e6,max_load_increment=1.)
    one_step=(tmp_path/'base.inp').read_text()
    assert one_step.replace('1,1.,1e-6,1\n','.25,1.,1e-6,.25\n')==text
    with pytest.raises(ValueError,match='load increment'):
        write(model,tmp_path,contact_method='penalty',normal_penalty=1e6,max_load_increment=0.)
    assert '*FRICTION' not in text
    assert '*SURFACE BEHAVIOR,PRESSURE-OVERCLOSURE=LINEAR\n1000000.0' in text
    assert '*CLEARANCE' not in text
    assert model['elastic_hole_geometry']['analysis_diameter_mm']==(c.rod_pitch_diameter if path=='anchor_bearing' else 22.)
    # The two lower nuts are real elastic volumes in the half-model.
    assert all(model['sets'][f'A{i}_LOWER_NUT'] for i in (2,4))
    assert 'WASHER' not in ' '.join(n for n in model['sets'] if 'LOWER' in n)
    if path=='anchor_bearing':
        import json
        from tools.base_cfe.boundary_transfer import cylinder_faces
        manifest = json.loads(json.dumps(model))
        radii = cylinder_faces(manifest, "A4_NUT", "A4")
        outer = math.sqrt(a.nut_bearing_area / math.pi + (a.washer_hole / 2)**2)
        assert set(radii) == {c.rod_pitch_diameter / 2, outer}
        assert all(len(faces) for faces in radii.values())
        assert set(cylinder_faces(manifest, "A4_WASHER", "A4")) == {a.washer_hole / 2}
        legacy={**model,'contact_pairs':[dict(p) for p in pairs]}
        next(p for p in legacy['contact_pairs'] if p['slave'].endswith('_PLATE_SHAFT'))['initial_clearance']=0.
        with pytest.raises(ValueError,match='legado foi rejeitado'):
            write(legacy,tmp_path,contact_method='penalty',normal_penalty=1e6)
        assert (tmp_path/'base.inp').read_text()==one_step


def test_pair_reader_requires_all_finite_final_pairs_once(tmp_path):
    from tools.base_cfe.contact_actions import read_pairs
    import numpy as np
    def record(time,values):
        return (f' statistics for slave set PLATE_BOTTOM, master set GROUT_TOP and time {time}\n\n'
                ' total surface force (fx,fy,fz) and moment about the origin (mx,my,mz)\n\n'+values+'\n')
    pair=('PLATE_BOTTOM','GROUT_TOP')
    p=tmp_path/'model.dat'
    final=record('1.0000000E+00','1 2 3 -4 5 6')
    p.write_text(record('.25','0 0 0 0 0 0')+final)
    np.testing.assert_allclose(read_pairs(p,[pair])[pair],[1,2,3,-4,5,6])
    for malformed in (final+final,record('1','1 2 3 nan 5 6'),record('.75','1 2 3 4 5 6')):
        p.write_text(malformed)
        with pytest.raises(ValueError):
            read_pairs(p,[pair])


def test_global_solid_ribs_release_seats_and_preserve_real_hole(tmp_path):
    pytest.importorskip('gmsh')
    c,a=fixture('nmv','anchor_bearing')
    welded=replace(c,base=replace(c.base,rib_fillet_leg=6.))
    controls=dict(symmetry_y=True,mesh_factor=1.,joint_size=3.5,fillet_size=2.)
    with pytest.raises(ValueError,match='washer intersects'):
        generate(welded,a,tmp_path/'interference',**controls)
    clear=replace(welded,base=replace(welded.base,anchor_washer_side=35.))
    model=generate(clear,a,tmp_path/'clear',**controls)
    assert c.base.anchor_washer_side==40.
    assert model['solid_rib_fillets']['upper_washer_gap_mm']==pytest.approx(.25)
    assert model['assembly']['plate_hole']==22.
    seats=[p for p in model['contact_pairs'] if p['slave'].startswith(('NA','NM'))]
    assert len(model['contact_pairs'])==19
    assert {p['slave'] for p in seats}=={'NA1_PLATE','NA1_FLANGE1','NA2_PLATE','NA2_FLANGE2','NM2_PLATE','NM4_PLATE'}
    for pair in seats:
        slave,master=[model['faces'][pair[name]] for name in ('slave','master')]
        assert len(slave)==len(master)>0
        for left,right in zip(slave,master):
            assert left!=right
            assert [model['nodes'][n] for n in left]==[model['nodes'][n] for n in right]
    assert sum(n.startswith('W_') for n in model['sets'])==6
    write(model,tmp_path/'clear',contact_method='penalty',normal_penalty=1e6)


def test_explicit_project_uses_actual_layout_hardware_and_shear_path():
    from dataclasses import asdict
    from tools.base_cfe.current import read_project
    c,a=fixture('nmv','anchor_bearing')
    packet=dict(input=c.to_dict(),assembly=asdict(a))
    actual,hardware=read_project(packet)
    assert actual.anchor_coordinates==c.anchor_coordinates
    assert actual.base.N==c.base.N and hardware==a
    with pytest.raises(ValueError,match='shear path'):
        read_project(dict(packet,assembly=asdict(replace(a,shear_path='shear_lug'))))
    with pytest.raises(ValueError,match='incomplete'):
        read_project(dict(packet,assembly={k:v for k,v in asdict(a).items() if k!='lower_nut_height'}))
    with pytest.raises(ValueError):
        read_project(dict(packet,nodes={}))

def test_explicit_project_drawing_uses_the_same_dimensions_as_the_mesh():
    import json
    from pathlib import Path
    from lro.base_stiffeners import closest_washer_to_weld
    from lro.base_stiffeners_drawing import image_bytes
    from tools.base_cfe.current import read_project
    packet = Path(__file__).resolve().parents[1] / "examples/base_W_CJP_montagem_R07.json"
    c, _ = read_project(json.loads(packet.read_text()))
    assert closest_washer_to_weld(c)[0] == pytest.approx(7.75)
    svg = image_bytes(c, "svg").decode()
    assert all(label in svg for label in ("L = 200", "B = 140", "7,75 mm", "penetração total"))


def test_streamlit_export_supplies_drawn_external_geometry_and_actual_leg():
    from pathlib import Path
    from tools.base_cfe.current import from_app_export
    import json

    supplement = json.loads((Path(__file__).resolve().parents[1] / 'examples/base_W_complemento_MEF.json').read_text())
    sample, _ = fixture('nmv','anchor_bearing')
    base = replace(sample.base, a1=25.,a2=60.,anchor_washer_side=35.,rib_fillet_leg=5.)
    derived, mounting = from_app_export(base.to_dict(),supplement)
    assert (derived.L,derived.B) == (base.L,base.B)
    assert derived.anchor_coordinates == base.anchor_coordinates
    assert mounting.plate_hole == base.direct_shear.hole_diameter
    assert mounting.grout_length == base.L and mounting.grout_width == base.B
    assert derived.rib_fillet_leg == 5. and derived.N == base.N
    revised = replace(base,M=-base.M, rib_fillet_leg=6.)
    changed,_ = from_app_export(revised.to_dict(),supplement)
    assert changed.M == revised.M and changed.rib_fillet_leg == 6.
    with pytest.raises(ValueError,match='geometria'):
        from_app_export(base.to_dict(),dict(supplement,analysis=dict(supplement['analysis'],plate_length=999.)))
