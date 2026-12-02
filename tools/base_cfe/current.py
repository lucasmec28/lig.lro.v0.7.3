"""Development analysis of an explicit project assembly or a named synthetic case."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
import zipfile

from .mesh import ContactAssembly, generate
from .run import solve


def fixture(case, path):
    from tools.base_shell.diagnostic import fixture as previous_fixture
    c,_=previous_fixture('stiffened_nmv')
    actions={'unloaded':(0.,0.,0.), 'compression':(40000.,0.,0.), 'tension':(-40000.,0.,0.),
             'nmv':(40000.,3000000.,2000.), 'reversed':(40000.,-3000000.,-2000.)}
    n,m,v=actions[case]
    b=replace(c.base,project='Synthetic current contact diagnostic; not a design example',
              N=n,M=m,V=v,grout_t=30.,block_xmin=-130.,block_xmax=130.,
              block_ymin=-110.,block_ymax=110.,shear_path='anchors',
              anchor_shear_model='direct_plate_bearing',
              direct_shear=replace(c.base.direct_shear,hole_diameter=22.),
              lug_bv=60.,lug_bh=40.,lug_t=12.)
    c=replace(c,base=b)
    a=ContactAssembly(22.,20.55,300.,12.,False,0.,c.L,c.B,30.,12.,
                      'Explicit synthetic elastic collars, Dlower=30 mm, Hlower=12 mm; '
                      'not standard hex nuts and not dimensions supplied for a project.',path)
    return c,a


def read_project(data):
    from lro.base_local_geometry import LocalBase
    if not isinstance(data,dict) or set(data) != {'input','assembly'}:
        raise ValueError('Expected local input and assembly; a mesh or a result is not a project.')
    c = LocalBase.from_dict(data['input'])
    if not isinstance(data['assembly'],dict):
        raise ValueError('Missing assembly geometry')
    try:
        assembly = ContactAssembly(**data['assembly'])
    except TypeError as error:
        raise ValueError('Invalid or incomplete assembly geometry') from error
    assembly.validate(c)
    if ((assembly.shear_path == 'anchor_bearing' and not c.base.direct_anchor_shear)
            or (assembly.shear_path == 'shear_lug' and c.base.shear_path != 'plate')):
        raise ValueError('The physical shear path must match the base project.')
    return c, assembly


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir',type=Path,required=True)
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument('--case',choices=['unloaded','compression','tension','nmv','reversed'])
    source.add_argument('--project',type=Path,help='Explicit local input and hardware assembly JSON')
    p.add_argument('--shear-path',choices=['anchor_bearing','shear_lug'],help='Synthetic case only')
    p.add_argument('--mesh-factor',type=float,required=True)
    p.add_argument('--contact-method',choices=['mortar','penalty'],required=True)
    p.add_argument('--normal-penalty',type=float,help='Numerical normal stiffness, N/mm³; requires a sensitivity study.')
    p.add_argument('--joint-size',type=float,help='Local root region target, mm.')
    p.add_argument('--far-scale',type=float,default=1.,help='Upper column and deep footing coarsening.')
    p.add_argument('--solid-fillet-leg',type=float,help='Explicit equal-leg fillets for the synthetic welded case, mm')
    p.add_argument('--fillet-size',type=float,help='Mesh target in and around explicit fillets, mm')
    p.add_argument('--vertical-fillet-tip-size',type=float,help='Local size at the terminal millimetre of both web-rib vertical fillets, mm')
    p.add_argument('--root-size',type=float,help='Size across plate roots and lower shank sections, mm')
    p.add_argument('--align-plate-sections',action='store_true',help='Imprint the eleven physical sections into one continuous plate')
    p.add_argument('--section-window',type=int,choices=range(11),help='Plate window for full-thickness local sizing')
    p.add_argument('--section-size',type=float,help='Element size at the selected plate window, mm')
    p.add_argument('--section-top-size',type=float,help='Smaller target on the upper edge of the selected plate window, mm')
    p.add_argument('--section-margin',type=float,action='append',
                   help='Imprint a fixed box at this margin in mm. Repeat to compare nested cuts on one mesh.')
    p.add_argument('--washer-side',type=float,help='Upper square washer side for the synthetic case, mm')
    p.add_argument('--executable')
    p.add_argument('--library-dir')
    p.add_argument('--timeout',type=int,default=300)
    args=p.parse_args()
    root=Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory(prefix='lro_current_') as temp:
        for archive in ('codigo_lro.zip','dg39_candidate.zip'):
            with zipfile.ZipFile(root/archive) as z:z.extractall(temp)
        sys.path.insert(0,temp)
        import lro
        lro.__path__.insert(0,str(root/'base_plate_overlay/lro'))
        if args.project:
            if any(value is not None for value in (args.shear_path, args.solid_fillet_leg, args.washer_side)):
                p.error('Keep project shear path, fillet leg and washer side in the input file')
            c,a=read_project(json.loads(args.project.read_text()))
            if c.stiffener_detail in ('web','flange','both') and (not c.rib_fillet_leg or not args.fillet_size):
                p.error('A ribbed project needs the project weld leg and a numerical --fillet-size')
        else:
            if not args.shear_path:
                p.error('Select --shear-path for the synthetic case')
            c,a=fixture(args.case,args.shear_path)
            if (args.solid_fillet_leg is None) != (args.fillet_size is None):
                p.error('Specify both --solid-fillet-leg and --fillet-size')
            if args.solid_fillet_leg is not None:
                c=replace(c,base=replace(c.base,rib_fillet_leg=args.solid_fillet_leg))
            if args.washer_side is not None:
                c=replace(c,base=replace(c.base,anchor_washer_side=args.washer_side))
        model=generate(c,a,args.output_dir,symmetry_y=args.project is None,mesh_factor=args.mesh_factor,
                       joint_size=args.joint_size,far_scale=args.far_scale,fillet_size=args.fillet_size,
                       root_size=args.root_size,align_plate_sections=args.align_plate_sections,
                       section_window=args.section_window,section_size=args.section_size,section_margin=args.section_margin,vertical_tip_size=args.vertical_fillet_tip_size,
                       section_top_size=args.section_top_size)
        from .deck import write
        write(model,args.output_dir,contact_method=args.contact_method,normal_penalty=args.normal_penalty)
        print(json.dumps({'stage':'mesh','nodes':len(model['nodes']),
                          'elements':len(model['elements']),'contacts':len(model['contact_pairs']),
                          'minimum_jacobian':model['minimum_jacobian']}),flush=True)
        if args.executable:
            print(json.dumps(solve(model,args.output_dir,args.executable,library_dir=args.library_dir,
                                   timeout=args.timeout,contact_method=args.contact_method,normal_penalty=args.normal_penalty),indent=2))


if __name__=='__main__':main()
