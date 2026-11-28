"""Unaveraged shell resultants and component weld-boundary actions.

No local peak is promoted to a resistance check. Moments use Pynite's LOCAL
convention and retain the local basis. A shared weld corner remains separate.
"""
import math
import numpy as np
from Pynite import FEModel3D


def gauss_fields(system,selected_groups=None):
    model=FEModel3D()
    model.add_material('steel',system.E,system.E/(2*(1+system.nu)),system.nu,0.)
    for i,p in enumerate(system.nodes):
        name=model.add_node(str(i),*p);node=model.nodes[name]
        for attr,value in zip(('DX','DY','DZ','RX','RY','RZ'),system.displacements[i]):
            getattr(node,attr)['RESULT']=float(value)
    points=[];gp=1/math.sqrt(3)
    from .kernel import shape
    for e,(ids,t,group) in enumerate(system.elements):
        if selected_groups is not None and group not in selected_groups:continue
        name=model.add_quad(str(e),*[str(i) for i in ids],t,'steel')
        q=model.quads[name];q._local_coords()
        xyz=np.array([system.nodes[i] for i in ids])
        for r,s in ((-gp,-gp),(gp,-gp),(gp,gp),(-gp,gp)):
            points.append({'element':e,'group':group,'xyz':(shape(r,s)@xyz).tolist(),
                'basis_rows_global_to_local':q.T()[:3,:3].tolist(),
                'moment_local_Nmm_per_mm':q.moment(r,s,combo_name='RESULT').ravel().tolist(),
                'membrane_local_N_per_mm':(t*q.membrane(r,s,combo_name='RESULT')).ravel().tolist(),
                'shear_local_N_per_mm':q.shear(r,s,combo_name='RESULT').ravel().tolist()})
    return points


def rib_boundaries(system,groups,ribs,plate_top):
    actions=system.component_actions();result={}
    for rib in ribs:
        nodal=actions[rib.id].reshape(-1,6)
        categories={k:np.zeros_like(system.U).reshape(-1,6) for k in ('foot','root','shared_corner','other')}
        for n in groups[rib.id]['nodes']:
            x,y,z=system.nodes[n]
            foot=abs(z-plate_top)<1e-7;root=math.hypot(x-rib.x,y-rib.y)<1e-7
            name='shared_corner' if foot and root else 'foot' if foot else 'root' if root else 'other'
            categories[name][n]=nodal[n]
        origin=(rib.x,rib.y,plate_top)
        result[rib.id]={'origin_mm':origin,'component_nodal_actions':{
            k:system.resultant(v,origin).tolist() for k,v in categories.items()},
            'shared_corner_assigned_to_weld':False,'qualified_for_design':False}
    return result
