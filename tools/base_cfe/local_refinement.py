"""Compare physical cuts, isolated ribs, weld-line demands and actual element sizes."""
import argparse
import json
from itertools import combinations
from pathlib import Path

import numpy as np

from .anchor_equilibrium import study as anchor_study
from .contact_actions import summarize as contact_summary
from .forces import read_stresses
from .inspect_current import verified_run
from .results import frd_nodal
from .rib_actions import rib_actions
from .rib_weld_lines import line_demands,load_packaged_weld_solver
from .section_review import grout_contact
from .section_study import study as section_study


def observed_sizes(model):
    """Median of the average six corner-edge lengths per selected tetrahedron."""
    c=model['input']['base']['connection']
    p=c['column']
    nodes=model['nodes']
    output={}
    for name in ('PLATE','FLANGE2','FOOTING','A2'):
        xyz=np.array([[nodes[str(i)] for i in model['elements'][str(e)][:4]] for e in model['sets'][name]])
        x,y,z=xyz.mean(axis=1).T
        regions={'PLATE':abs(abs(x)-p['d']/2)<=p['tf']/2,
                 'FLANGE2':z>c['tp']+2.5*p['d'],
                 'FOOTING':z < -c['grout_t']-c['hef']-(c['block_h']-c['hef'])/2,
                 'A2':np.ones(len(x),bool)}
        xyz=xyz[regions[name]]
        if not len(xyz):
            raise ValueError('The fixture has no elements in sampling region '+name)
        h=np.mean([np.linalg.norm(xyz[:,i]-xyz[:,j],axis=1) for i,j in combinations(range(4),2)],axis=0)
        output[name]=dict(elements=len(xyz),median_edge_mm=float(np.median(h)))
    return output


def analyze(directory,details):
    directory=Path(directory)
    result=section_study(directory, rib_offsets=(-2., -1., 1., 2.))
    run,model=verified_run(directory)
    if not model.get('local_mesh_control'):
        raise ValueError('Expected targeted refinement controls')
    contact=contact_summary(directory)
    result['grout_contact']=grout_contact(directory/'base.dat')
    result['contact_pairs']=contact['pairs']
    result['anchor_cuts']=anchor_study(directory)['anchors']
    result['observed_sizes']=observed_sizes(model)
    result['minimum_jacobian']=model['minimum_jacobian']
    result['solver_seconds']=run['elapsed_seconds']
    result['rib_actions_about_plate_top']=rib_actions(model,read_stresses(directory/'base.dat'),
                                             frd_nodal(directory/'base.frd','DISP'))
    load_packaged_weld_solver()
    result['rib_weld_lines']=line_demands(model,result['rib_actions_about_plate_top'],details)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--fillet-details',type=Path)
    args=parser.parse_args()
    details=json.loads(args.fillet_details.read_text()) if args.fillet_details else {}
    args.output.write_text(json.dumps(analyze(args.directory,details),separators=(',',':'),allow_nan=False)+'\n')
