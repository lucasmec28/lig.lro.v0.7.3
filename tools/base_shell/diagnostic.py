"""Run an explicitly synthetic shell/component base diagnostic.

Uses the compact geometry from tools.base_cfe.smoke. The NM case explicitly
has V=0. The NMV case uses the explicitly selected contact model. No project
inputs are changed; stiffness and rod-end idealizations are recorded in full.
"""
import argparse
from dataclasses import replace
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import tempfile
import time
import zipfile
import numpy as np


def fixture(case):
    from lro.base_plate import BasePlate
    from lro.base_local_geometry import LocalBase
    from lro.models import Profile
    from tools.base_cfe.mesh import Assembly
    p=Profile('Synthetic compact I','Soldado',1.,d=80.,bf=60.,tw=10.,tf=10.,clear=60.,area=1800.)
    b=BasePlate(p,project='Synthetic shell diagnostic only',tp=25.,db=19.05,
                grout_t=10.,hef=80.,block_h=120.,block_xmin=-100.,block_xmax=100.,
                block_ymin=-90.,block_ymax=90.,anchor_washer_side=40.,anchor_washer_t=8.,
                stiffener_detail='none',N=-40000.,V=0.,M=0.)
    if case in ('stiffened_nm','stiffened_nmv'):
        b=replace(b,stiffener_detail='both',stiffener_t=12.5,stiffener_height=40.,stiffener_flat=20.,
                  flange_stiffener_t=12.5,flange_stiffener_height=40.,flange_stiffener_flat=20.,
                  N=40000.,M=3000000.)
        if case=='stiffened_nmv':b=replace(b,V=2000.)
    c=LocalBase(b,180.,140.,'external',2,65.,60.,2,160.,130.,17.,
                200000.,.3,27000.,.2,33000.,.2,40.,5.)
    return c,Assembly(33.,20.55,300.,12.,True,0.,180.,140.)


def evaluate(system,groups,meta,initial_full=None):
    if meta['shear_model']=='ideal_sticking':
        result=system.solve_sticking(groups['PLATE']['nodes'],meta['plate_mid_z_mm'])
    elif meta['shear_model']=='coulomb_penalty':
        from .friction import solve_coulomb
        result=solve_coulomb(system,groups['PLATE']['nodes'],meta['plate_mid_z_mm'],
                             mu=meta['friction_coefficient'],tangent_ratio=meta['tangent_penalty_ratio'],
                             increments=meta['load_increments'],initial_full=initial_full)
    else:result=system.solve()
    f=-np.array(result['spring_force_on_shell'])
    springs=system.Bfull.T@(-f)
    gauge=system.support_actions
    origin=(0,0,0)
    applied=system.resultant(system.Ffull,origin)
    reaction=system.resultant(springs,origin)
    drilling=system.resultant(system.drill_actions,origin)
    support=system.resultant(gauge+system.tangent_actions,origin)
    result.update({'input':meta,'applied_resultant':applied.tolist(),
                   'spring_resultant':reaction.tolist(),'gauge_reaction':support.tolist(),
                   'artificial_drilling_resultant':drilling.tolist(),
                   'balance_including_drilling':(applied+reaction+drilling+support).tolist(),
                   'physical_balance_residual':(applied+reaction+support).tolist(),
                   'anchors':{},'bed':{},'component_resultants':{}})
    scale=np.r_[np.full(3,max(1.,np.linalg.norm(applied[:3]))),
                 np.full(3,max(1.,np.linalg.norm(applied[3:]),np.linalg.norm(applied[:3])*100))]
    residual=np.max(np.abs(applied+reaction+drilling+support)/scale)
    result['relative_balance_including_drilling']=float(residual)
    result['numerical_equilibrium_checked']=bool(residual<1e-7)
    if not result['numerical_equilibrium_checked']:raise RuntimeError('Shell global equilibrium failed')
    areas=0.;compression=0.
    for i,s in enumerate(system.springs):
        if s.name.startswith('A'):
            result['anchors'][s.name]={'force_on_shell_N':-float(f[i]),
                                     'extension_mm':float(result['spring_displacement'][i])}
            first=meta.get('foundation',{}).get('first_node',len(system.nodes))
            result['anchors'][s.name]['top_average_uz_mm']=float(sum(w*system.U[d] for d,w in s.weights.items() if d//6<first))
            result['anchors'][s.name]['bottom_average_uz_mm']=float(-sum(w*system.U[d] for d,w in s.weights.items() if d//6>=first))
        elif f[i]<0:
            compression-=f[i];areas+=s.area
    result['bed']={'compression_N':compression,'active_lumped_area_mm2':areas}
    bed_gaps=[result['spring_displacement'][i] for i,s in enumerate(system.springs) if s.name.startswith('BED')]
    result['bed']['relative_displacement_range_mm']=[min(bed_gaps),max(bed_gaps)]
    if meta['shear_model'] in ('ideal_sticking','coulomb_penalty'):
        steel_side=system.tangent_actions.copy()
        if 'foundation' in meta:steel_side[6*meta['foundation']['first_node']:]=0.
        result['bed']['tangential_reaction_on_steel']=system.resultant(steel_side,origin).tolist()
        coefficient=meta.get('friction_coefficient',.45)
        result['bed']['mu_for_diagnostic']=coefficient
        result['bed']['V_over_mu_C_diagnostic']=abs(meta['reference_actions']['V_N'])/(coefficient*compression)
        result['bed']['friction_ratio_is_design_approval']=False
    top=max(p[2] for p in system.nodes)
    uz=[system.displacements[n,2] for n,p in enumerate(system.nodes) if abs(p[2]-top)<1e-7]
    result['top_Uz_mm']=[float(min(uz)),float(max(uz))]
    actions=system.component_actions()
    for name,fv in actions.items():
        result['component_resultants'][name]=system.resultant(fv,origin).tolist()
    return result,actions


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--case',choices=('tension','stiffened_nm','stiffened_nmv'),required=True)
    ap.add_argument('--mesh-size',type=float,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--bed-multiplier',type=float,default=1.,help='Explicit diagnostic sensitivity, not a project factor')
    ap.add_argument('--anchor-sense',choices=('both','tension'),default='both')
    ap.add_argument('--foundation',choices=('winkler','coupled'),default='winkler')
    ap.add_argument('--foundation-size',type=float,default=20.)
    ap.add_argument('--penalty-factor',type=float,default=1000.)
    ap.add_argument('--contact-model',choices=('ideal_sticking','coulomb_penalty'),default='ideal_sticking')
    ap.add_argument('--friction-coefficient',type=float,default=.45,help='Synthetic fixture coefficient, matching its solid reference')
    ap.add_argument('--tangent-ratio',type=float,default=1.,help='Numerical tangential/normal penalty ratio')
    ap.add_argument('--load-increments',type=int,default=4)
    ap.add_argument('--step-time-limit',type=float,default=120.,help='Diagnostic wall-time budget per numerical solve, seconds')
    ap.add_argument('--reuse-linear',action='store_true',help='Reuse LU as a checked GMRES preconditioner')
    ap.add_argument('--initial-run',type=Path,help='Completed matching shell/support run used only as a displacement guess')
    args=ap.parse_args()
    if args.initial_run is not None and args.initial_run.resolve()==args.output_dir.resolve():
        raise ValueError('Initial-run source and output directory must differ; source files were preserved')
    out=args.output_dir;out.mkdir(parents=True,exist_ok=True)
    for name in ('result.json','model.json','fields.npz','plate_gauss.json','rib_actions.json','progress.json'):(out/name).unlink(missing_ok=True)
    root=Path(__file__).resolve().parents[2];started=time.perf_counter()
    with tempfile.TemporaryDirectory(prefix='lro_shell_') as tmp:
        for name in ('codigo_lro.zip','dg39_candidate.zip'):
            with zipfile.ZipFile(root/name) as z:z.extractall(tmp)
        sys.path.insert(0,tmp)
        import lro
        lro.__path__.insert(0,str(root/'base_plate_overlay/lro'))
        from .geometry import create_base,published_concrete_stiffness
        c,a=fixture(args.case)
        # Explicit diagnostic hypothesis: fixed Aeff = gross full plate area.
        # It is not asserted to be the actual compressed area under moment.
        k=published_concrete_stiffness(c.concrete_E,c.concrete_nu,c.block_h,c.B,c.L*c.B)
        length=c.washer_top_z+a.nut_height/2-c.anchor_bottom_z
        system,groups,meta=create_base(c,a,size=args.mesh_size,bed_k=k*args.bed_multiplier,
                                      anchor_length=length,anchor_sense=args.anchor_sense,
                                      shear_model=args.contact_model if args.case=='stiffened_nmv' or args.foundation=='coupled' and args.case!='tension' else 'none')
        if args.foundation=='coupled':
            from .foundation import add_foundation
            meta['foundation']=add_foundation(system,c,a,groups,mesh_size=args.foundation_size,penalty_factor=args.penalty_factor)
            meta['bed_stiffness_N_mm3']=None
            meta['limitations']=[v for v in meta['limitations'] if not v.startswith(('Equivalent concrete','Axial anchor'))]
            meta['limitations'].append('Axial rods follow deforming embedment; rod bending and shear omitted')
            meta['limitations'].append('Hex8 support has no shank bores; the solid comparison contains those voids')
        meta.update({'case':args.case,'fixture':c.to_dict(),'assembly':a.__dict__,
                     'friction_coefficient':args.friction_coefficient,'tangent_penalty_ratio':args.tangent_ratio,
                     'load_increments':args.load_increments,
                     'foundation_reference':'Hassan 2022 Eq 3.5 / IDEA concrete block' if args.foundation=='winkler' else 'DG1 elastic continuum, coupled to shells',
                     'Aeff_assumed_for_diagnostic_mm2':c.L*c.B if args.foundation=='winkler' else None,
                     'Aeff_is_actual_compressed_area':False,'bed_multiplier':args.bed_multiplier,
                     'versions':{p:importlib.metadata.version(p) for p in ('PyniteFEA','numpy','scipy','gmsh')}})
        print(json.dumps({'stage':'mesh','nodes':len(system.nodes),'elements':len(system.elements)}),flush=True)
        if not np.isfinite(args.step_time_limit) or args.step_time_limit<=0:raise ValueError('Positive diagnostic time limit required')
        system.solve_time_limit=args.step_time_limit
        meta['step_time_limit_seconds']=args.step_time_limit
        system.reuse_linear=args.reuse_linear
        meta['reuse_linear_factorization']=args.reuse_linear
        initial_full=None
        if args.initial_run is not None:
            if meta['shear_model']!='coulomb_penalty' or args.foundation!='coupled':
                raise ValueError('Initial-run transfer requires coupled Coulomb contact')
            from .initial_field import transfer_initial_field
            initial_full,meta['initial_field']=transfer_initial_field(args.initial_run,system,meta)
        system.trace=lambda state:(out/'progress.json').write_text(json.dumps(state))
        model={'nodes':[p.tolist() for p in system.nodes],'elements':system.elements,'groups':groups,
               'constraints':system.constraints,'fixed':sorted(system.fixed),'input':meta}
        (out/'model.json').write_text(json.dumps(model,separators=(',',':')))
        try:
            result,actions=evaluate(system,groups,meta,initial_full=initial_full)
            from .recovery import gauss_fields,rib_boundaries
            from lro.base_stiffeners import ribs
            (out/'plate_gauss.json').write_text(json.dumps(gauss_fields(system,{'PLATE'}),separators=(',',':')))
            (out/'rib_actions.json').write_text(json.dumps(rib_boundaries(system,groups,ribs(c),c.tp),indent=2))
            result['wall_seconds']=time.perf_counter()-started
            result['model_sha256']=hashlib.sha256((out/'model.json').read_bytes()).hexdigest()
            np.savez_compressed(out/'fields.npz',displacements=system.displacements,
                                **{name:v.reshape(-1,6) for name,v in actions.items()})
            result['fields_sha256']=hashlib.sha256((out/'fields.npz').read_bytes()).hexdigest()
        except Exception as e:
            result={'completed':False,'qualified_for_design':False,'error':str(e),'input':meta,
                    'wall_seconds':time.perf_counter()-started,
                    'contact_history':getattr(system,'contact_history',[])}
            (out/'result.json').write_text(json.dumps(result,indent=2))
            raise
        (out/'result.json').write_text(json.dumps(result,indent=2))
        print(json.dumps({k:result[k] for k in ('completed','nodes','elements','independent_dofs',
                'total_seconds','wall_seconds','anchors','bed','top_Uz_mm','physical_balance_residual',
                'drilling_energy_fraction','qualified_for_design')},indent=2),flush=True)


if __name__=='__main__':main()
