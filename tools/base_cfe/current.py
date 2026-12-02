"""Development analysis of an explicit project assembly or a named synthetic case."""
from contextlib import contextmanager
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



def from_app_export(project, supplement):
    """Use the external rows, physical plate, column, actions and weld leg drawn by the app."""
    from lro.base_plate import BasePlate
    from lro.base_plate_details import fixed_base_washer_geometry

    if (
        not isinstance(supplement, dict)
        or set(supplement) != {"schema", "analysis", "hardware"}
        or type(supplement["schema"]) is not int
        or supplement["schema"] != 1
    ):
        raise ValueError("Formato do complemento numérico da montagem não reconhecido.")
    analysis, hardware = supplement["analysis"], supplement["hardware"]
    analysis_keys = {
        "rod_pitch_diameter",
        "steel_E",
        "steel_nu",
        "concrete_E",
        "concrete_nu",
        "grout_E",
        "grout_nu",
        "mesh_size",
        "convergence_percent",
    }
    hardware_keys = {
        "washer_hole",
        "nut_bearing_area",
        "nut_height",
        "lower_nut_diameter",
        "lower_nut_height",
        "hardware_reference",
    }
    if (
        not isinstance(analysis, dict)
        or set(analysis) != analysis_keys
        or not isinstance(hardware, dict)
        or set(hardware) != hardware_keys
    ):
        raise ValueError(
            "Informe as propriedades locais e a montagem. A geometria da placa e os esforços vêm do projeto."
        )
    base = BasePlate.from_dict(project)
    if base.model_type != 1 or base.base_fixity != "fixed":
        raise ValueError(
            "A exportação deve ser de uma base W engastada com as linhas externas do aplicativo."
        )
    if base.direct_anchor_shear:
        path = "anchor_bearing"
    elif base.shear_path == "plate":
        path = "shear_lug"
    else:
        raise ValueError(
            "O modelo de contato requer haste–furo ou barra de cisalhamento."
        )
    washer = fixed_base_washer_geometry(base)
    base = replace(
        base, anchor_washer_side=washer["side"], anchor_washer_t=washer["thickness"]
    )
    local = dict(
        analysis,
        plate_length=base.L,
        plate_width=base.B,
        anchor_layout="external",
        external_per_row=base.count // 2,
        external_offset=base.a,
        external_pitch=base.a2,
        internal_rows=0,
        internal_pitch=0.0,
        internal_gauge=0.0,
    )
    assembly = dict(
        hardware,
        plate_hole=washer["plate_hole"],
        washer_welded=False,
        washer_friction=0.0,
        grout_length=base.L,
        grout_width=base.B,
        shear_path=path,
    )
    return read_project(
        dict(
            input=dict(
                connection_type="base_fixed_local_cfe",
                schema=1,
                base=base.to_dict(),
                local=local,
            ),
            assembly=assembly,
        )
    )


@contextmanager
def packaged_project():
    root=Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory(prefix='lro_current_') as temp:
        for archive in ('codigo_lro.zip','dg39_candidate.zip'):
            with zipfile.ZipFile(root/archive) as z:z.extractall(temp)
        sys.path.insert(0,temp)
        import lro
        lro.__path__.insert(0,str(root/'base_plate_overlay/lro'))
        try:
            yield
        finally:
            lro.__path__.remove(str(root/'base_plate_overlay/lro'))
            sys.path.remove(temp)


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
    p.add_argument('--app-assembly',type=Path,help='Supplement for the ordinary external-row project exported by Streamlit')
    p.add_argument('--washer-side',type=float,help='Upper square washer side for the synthetic case, mm')
    p.add_argument('--component-results', action='store_true', help='Generate a result file for the ordinary Streamlit project after solving')
    p.add_argument('--executable')
    p.add_argument('--linear-solver', choices=['SPOOLES','PARDISO','ITERATIVE CHOLESKY','ITERATIVE SCALING'], default='SPOOLES')
    p.add_argument('--max-load-increment', type=float, default=.25)
    p.add_argument('--library-dir')
    p.add_argument('--timeout',type=int,default=300)
    args=p.parse_args()
    if args.component_results and not (args.project and args.executable):
        p.error("--component-results requires --project and --executable")
    with packaged_project():
        if args.project:
            if any(value is not None for value in (args.shear_path, args.solid_fillet_leg, args.washer_side)):
                p.error('Keep project shear path, fillet leg and washer side in the input file')
            project=json.loads(args.project.read_text())
            c,a=(from_app_export(project,json.loads(args.app_assembly.read_text())) if args.app_assembly else read_project(project))
            if c.stiffener_detail in ('web','flange','both') and (not c.rib_fillet_leg or not args.fillet_size):
                p.error('A ribbed project needs the project weld leg and a numerical --fillet-size')
        else:
            if args.app_assembly:
                p.error('--app-assembly requires --project exported by the app')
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
        write(model,args.output_dir,linear_solver=args.linear_solver,contact_method=args.contact_method,normal_penalty=args.normal_penalty,max_load_increment=args.max_load_increment)
        print(json.dumps({'stage':'mesh','nodes':len(model['nodes']),
                          'elements':len(model['elements']),'contacts':len(model['contact_pairs']),
                          'minimum_jacobian':model['minimum_jacobian']}),flush=True)
        if args.executable:
            del model
            print(json.dumps(solve(args.output_dir / "mesh.json",args.output_dir,args.executable,library_dir=args.library_dir,linear_solver=args.linear_solver,max_load_increment=args.max_load_increment,
                                   timeout=args.timeout,contact_method=args.contact_method,normal_penalty=args.normal_penalty),indent=2))
            if args.component_results:
                from .app_result import write_report
                write_report(args.output_dir, project, json.loads(args.app_assembly.read_text()) if args.app_assembly else None, args.output_dir / "resultado_app.json")



if __name__=='__main__':main()
