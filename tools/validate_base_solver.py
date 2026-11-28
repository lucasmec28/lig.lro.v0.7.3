"""Compare CalculiX 2.24 with its own reference cases, not a column-base test.

Sources: https://www.dhondt.de/ (2.24 test suite, beam10p and testmortar).
Neither a matching solver regression nor this script qualifies the proposed
base connection, its contact conditions, its mesh or any resistance check.
The upstream input/reference files and solver are not distributed here.
"""
import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess


def check(executable,reference_dir,output_dir,library_dir=None):
    executable=Path(executable).resolve()
    reference_dir=Path(reference_dir).resolve()
    output_dir=Path(output_dir).resolve()
    if reference_dir==output_dir:raise ValueError('Use a separate output directory.')
    output_dir.mkdir(parents=True,exist_ok=True)
    env=os.environ.copy()
    env['OMP_NUM_THREADS']='2'
    if library_dir:
        env['LD_LIBRARY_PATH']=str(Path(library_dir).resolve())+(
            ':'+env['LD_LIBRARY_PATH'] if env.get('LD_LIBRARY_PATH') else '')
    version=subprocess.run([str(executable),'-v'],env=env,capture_output=True,text=True,timeout=10)
    # The official Linux 2.24 binary exits with 201 for its -v informational call.
    if version.returncode not in (0,201) or not re.search(r'\bVersion\s+2\.24\b',version.stdout):
        raise ValueError('This regression was prepared for CalculiX 2.24.')
    records=[]
    for name,ext in [('beam10p','dat'),('testmortar','frd')]:
        inp=reference_dir/(name+'.inp')
        reference=reference_dir/(name+'.'+ext+'.ref')
        shutil.copyfile(inp,output_dir/inp.name)
        output=output_dir/(name+'.'+ext)
        if output.exists():output.unlink()  # No stale results after a solver error.
        run=subprocess.run([str(executable),'-i',name],cwd=output_dir,env=env,
                           capture_output=True,text=True,timeout=40)
        log=run.stdout+run.stderr
        (output_dir/(name+'.log')).write_text(log)
        if run.returncode or '*ERROR' in log or not output.is_file():
            raise RuntimeError(name+': solver failed; inspect its log.')
        a=output.read_text();b=reference.read_text()
        if ext=='frd':
            # Ignore run date/time metadata, retain geometry and result records.
            a='\n'.join(x for x in a.splitlines() if x.startswith((' -1',' -2',' -4',' -5')))
            b='\n'.join(x for x in b.splitlines() if x.startswith((' -1',' -2',' -4',' -5')))
        pattern=r'[-+]?(?:\d*\.\d+|\d+)(?:[EeDd][-+]?\d+)?'
        av=[float(x.replace('D','E')) for x in re.findall(pattern,a)]
        bv=[float(x.replace('D','E')) for x in re.findall(pattern,b)]
        if not av or len(av)!=len(bv):
            raise ValueError(name+': output format or result quantity changed.')
        # A software regression tolerance, not project mesh convergence or a
        # structural acceptance criterion. Reference files have finite precision.
        matched=all(math.isfinite(x) and math.isclose(x,y,rel_tol=2e-5,abs_tol=2e-6)
                    for x,y in zip(av,bv))
        records.append({'case':name,'numeric_values':len(av),
                        'matches_reference':matched,
                        'max_absolute_difference':max(abs(x-y) for x,y in zip(av,bv)),
                        'reference_file':reference.name})
    report={'solver':'CalculiX 2.24','scope':'Upstream solver regression only',
            'qualifies_base_connection':False,'cases':records}
    (output_dir/'results.json').write_text(json.dumps(report,indent=2))
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executable',required=True)
    parser.add_argument('--reference-dir',required=True)
    parser.add_argument('--output-dir',required=True)
    parser.add_argument('--library-dir')
    args=parser.parse_args()
    report=check(args.executable,args.reference_dir,args.output_dir,args.library_dir)
    print(json.dumps(report,indent=2))
    raise SystemExit(0 if all(c['matches_reference'] for c in report['cases']) else 1)
