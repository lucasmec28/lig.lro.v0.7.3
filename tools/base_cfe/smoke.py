"""Reproduce the small, explicitly synthetic development case.

This is an integration exercise, not a design example or default project.
The unusual compact geometry intentionally makes solver diagnosis inexpensive.
"""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
import zipfile


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',required=True,type=Path)
    parser.add_argument('--executable')
    parser.add_argument('--library-dir')
    parser.add_argument('--contact-method',choices=['mortar','penalty'],default='mortar')
    parser.add_argument('--timeout',type=int,default=600)
    parser.add_argument('--mesh-factor',type=float,default=1.,
                        help='>1: malha grosseira somente para diagnóstico; <1: refinamento')
    parser.add_argument('--case',choices=['tension','stiffened_nmv'],default='tension')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[2]
    with tempfile.TemporaryDirectory(prefix='lro_cfe_smoke_') as temp:
        for name in ('codigo_lro.zip','dg39_candidate.zip'):
            with zipfile.ZipFile(root/name) as z:z.extractall(temp)
        sys.path.insert(0,temp)
        import lro
        lro.__path__.insert(0,str(root/'base_plate_overlay/lro'))
        from lro.base_plate import BasePlate
        from lro.base_local_geometry import LocalBase
        from lro.models import Profile
        from .mesh import Assembly,generate
        from .run import solve
        p=Profile('Synthetic compact I','Soldado',1.,d=80.,bf=60.,tw=10.,tf=10.,clear=60.,area=1800.)
        b=BasePlate(p,project='Synthetic solver integration only',tp=25.,db=19.05,
                    grout_t=10.,hef=80.,block_h=120.,block_xmin=-100.,block_xmax=100.,
                    block_ymin=-90.,block_ymax=90.,anchor_washer_side=40.,anchor_washer_t=8.,
                    stiffener_detail='none',N=-40000.,V=0.,M=0.)
        if args.case=='stiffened_nmv':
            b=replace(b,stiffener_detail='both',stiffener_t=12.5,
                      stiffener_height=40.,stiffener_flat=20.,
                      flange_stiffener_t=12.5,flange_stiffener_height=40.,
                      flange_stiffener_flat=20.,N=40000.,V=2000.,M=3000000.)
        c=LocalBase(b,180.,140.,'external',2,65.,60.,2,160.,130.,17.,
                    200000.,.3,27000.,.2,33000.,.2,40.,5.)
        a=Assembly(33.,20.55,300.,12.,True,0.,180.,140.)
        model=generate(c,a,args.output_dir,symmetry_y=True,mesh_factor=args.mesh_factor)
        print(json.dumps({'nodes':len(model['nodes']),'elements':len(model['elements']),
                          'minimum_jacobian':model['minimum_jacobian'],
                          'qualified_for_design':False}),flush=True)
        if args.executable:
            result=solve(model,args.output_dir,args.executable,library_dir=args.library_dir,
                         contact_method=args.contact_method,timeout=args.timeout)
            print(json.dumps(result,indent=2))


if __name__=='__main__':main()
