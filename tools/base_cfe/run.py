"""Run the development CFE deck, recording actual completion and provenance.

No cached or partial solver output is accepted as a completed calculation.
No structural approval is inferred from successful numerical execution.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import time

from .deck import write
from .results import base_summary
from .forces import check_interfaces


def confirms_pardiso(log):
    return re.search(r"Factoring the system of equations using the (?:un)?symmetric pardiso solver", log, re.I) is not None


def model_digest(model):
    # In-memory meshes can use integer node IDs; manifests store them as JSON keys.
    canonical=json.loads(json.dumps(model))
    return sha256(json.dumps(canonical,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def solve(model,directory,executable,*,library_dir=None,timeout=600,linear_solver='SPOOLES',contact_method='mortar',normal_penalty=None,max_load_increment=.25):
    mesh_path = Path(model).resolve() if isinstance(model,(str,Path)) else None
    if mesh_path is not None:
        model = json.loads(mesh_path.read_text())
    connection=model.get('input',{}).get('base',{}).get('connection',{})
    if all(k in connection and connection[k]==0. for k in ('N','M','V')):
        raise ValueError('N/M/V nulos: não há caso de carregamento para analisar; nenhum resultado de dimensionamento será gerado.')
    directory=Path(directory).resolve()
    directory.mkdir(parents=True,exist_ok=True)
    executable=Path(executable).resolve()
    if not executable.is_file():raise FileNotFoundError('Executável CalculiX não encontrado.')
    env=os.environ.copy();env['OMP_NUM_THREADS']='2';env['CCX_NPROC_RESULTS']='2'
    if library_dir:
        env['LD_LIBRARY_PATH']=str(Path(library_dir).resolve())+(':'+env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
    version=subprocess.run([str(executable),'-v'],env=env,capture_output=True,text=True,timeout=10)
    if version.returncode not in (0,201) or not re.search(r'\bVersion\s+2\.24\b',version.stdout):
        raise ValueError('Este adaptador foi preparado para CalculiX 2.24.')
    balance=write(model,directory,linear_solver=linear_solver,contact_method=contact_method,normal_penalty=normal_penalty,max_load_increment=max_load_increment)
    for pattern in ('base.dat','base.frd','base.sta','base.cvg','base*.nam','solver_result.json','diagnostics.json','interface_forces.json','local_sections.json'):
        for path in directory.glob(pattern):path.unlink()
    provenance={'solver':'CalculiX 2.24','executable_sha256':sha256(executable.read_bytes()).hexdigest(),
                'input_sha256':sha256((directory/'base.inp').read_bytes()).hexdigest(),
                'model_sha256':model_digest(model),
                'load_equilibrium':balance,'qualified_for_design':False,
                'completed':False,'linear_solver':linear_solver,'contact_method':contact_method,
                'normal_penalty_N_per_mm3':normal_penalty,
                'full_step_clearance':contact_method=='penalty' and model.get('formulation')=='frictionless_leveling_nut_contact_v1' and
                    any(p['initial_clearance'] is not None for p in model['contact_pairs']),
                'kinematics':'small_displacement_with_unilateral_contact',
                'mesh_factor':model.get('mesh_factor',1.),'maximum_load_increment':max_load_increment,
                'coarse_diagnostic_mesh':model.get('coarse_diagnostic_mesh',False),
                'numerically_equilibrated':False,'force_recovery_checked':False}
    (directory/'solver_result.json').write_text(json.dumps(provenance,indent=2))
    if mesh_path is not None:
        # Drop the mesh while the native contact solver is using its peak memory.
        del model
    started=time.monotonic()
    with (directory/'solver.log').open('w') as log:
        try:
            result=subprocess.run([str(executable),'-i','base'],cwd=directory,env=env,
                                  stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
        except subprocess.TimeoutExpired:
            provenance['elapsed_seconds']=time.monotonic()-started
            provenance['failure']='Limite de tempo; nenhum resultado qualificado.'
            (directory/'solver_result.json').write_text(json.dumps(provenance,indent=2))
            raise RuntimeError(provenance['failure'])
    provenance['elapsed_seconds']=time.monotonic()-started
    log=(directory/'solver.log').read_text(errors='replace')
    missing_ties=list(directory.glob('base*WarnNodeMissMasterIntersect.nam'))
    sta=(directory/'base.sta').read_text() if (directory/'base.sta').exists() else ''
    rows=[line.split() for line in sta.splitlines() if re.match(r'^\s*\d+\s+\d+\s+',line)]
    # STA columns: step, increment, attempt, iterations, total time, step time, dt.
    reached=bool(rows and len(rows[-1])>=7 and abs(float(rows[-1][4])-1.)<1e-8)
    outputs=all((directory/('base.'+ext)).is_file() and (directory/('base.'+ext)).stat().st_size>100 for ext in ('dat','frd'))
    if linear_solver == 'PARDISO':
        provenance['pardiso_factorization_confirmed'] = confirms_pardiso(log)
    if result.returncode or '*ERROR' in log or missing_ties or not reached or not outputs or not provenance.get('pardiso_factorization_confirmed', True):
        provenance['failure']='Solução incompleta, erro, vínculo não conectado ou saída ausente; consulte solver.log.'
        provenance['returncode']=result.returncode
        (directory/'solver_result.json').write_text(json.dumps(provenance,indent=2))
        raise RuntimeError(provenance['failure'])
    provenance['completed']=True
    provenance['output_sha256']={ext:sha256((directory/('base.'+ext)).read_bytes()).hexdigest() for ext in ('dat','frd','sta')}
    try:
        if mesh_path is not None:
            model=json.loads(mesh_path.read_text())
            if model_digest(model) != provenance['model_sha256']:
                raise ValueError('Malha alterada durante a execução do solver.')
        diagnostics=base_summary(directory,model)
        (directory/'diagnostics.json').write_text(json.dumps(diagnostics,indent=2))
        provenance['numerically_equilibrated']=diagnostics['numerically_equilibrated']
        provenance['normalized_equilibrium_error']=diagnostics['normalized_equilibrium_error']
        recovery=check_interfaces(directory,model,diagnostics)
        (directory/'interface_forces.json').write_text(json.dumps(recovery,indent=2))
        provenance['force_recovery_checked']=recovery['force_recovery_checked']
    except (ValueError,KeyError,OSError) as exc:
        provenance['diagnostics_failure']=str(exc)
    if not provenance['numerically_equilibrated'] or not provenance['force_recovery_checked']:
        provenance['failure']='Solver concluído, mas equilíbrio ou recuperação de resultados não conferidos.'
        (directory/'solver_result.json').write_text(json.dumps(provenance,indent=2))
        raise RuntimeError(provenance['failure'])
    (directory/'solver_result.json').write_text(json.dumps(provenance,indent=2))
    return provenance


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mesh-json',required=True)
    parser.add_argument('--executable',required=True)
    parser.add_argument('--library-dir')
    parser.add_argument('--output-dir',required=True)
    parser.add_argument('--timeout',type=int,default=600)
    parser.add_argument('--linear-solver',choices=['SPOOLES','PARDISO','ITERATIVE CHOLESKY','ITERATIVE SCALING'],default='SPOOLES')
    parser.add_argument('--max-load-increment',type=float,default=.25)
    parser.add_argument('--contact-method',choices=['mortar','penalty'],default='mortar')
    parser.add_argument('--normal-penalty',type=float)
    args=parser.parse_args()
    result=solve(Path(args.mesh_json),args.output_dir,args.executable,
                 library_dir=args.library_dir,timeout=args.timeout,linear_solver=args.linear_solver,
                 contact_method=args.contact_method,normal_penalty=args.normal_penalty,max_load_increment=args.max_load_increment)
    print(json.dumps(result,indent=2))
