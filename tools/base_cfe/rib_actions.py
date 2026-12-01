"""Actions on each physical rib from its two actual joined surfaces."""
from itertools import combinations

import numpy as np

from .forces import EDGES, component_forces
from .plane_cuts import SectionField
from .weld_face import project

FACES = tuple(tuple(face)+tuple(4+next(i for i,p in enumerate(EDGES) if set(p)=={a,b})
              for a,b in zip(face, face[1:]+face[:1])) for face in combinations(range(4),3))
TRI = np.array([[4,1,1],[1,4,1],[1,1,4]])/6


def mirror(wrench):
    return np.asarray(wrench)*np.array([1.,-1.,1.,-1.,1.,-1.])


def face_sets(model, group, rib_conn):
    # Shared midside nodes identify a conforming mechanical interface. Contact
    # duplicates and the symmetry-plane faces have no matching recipient face.
    candidates = {}
    for i,row in enumerate(rib_conn):
        for order in FACES:
            ids = tuple(row[q] for q in order)
            key = tuple(sorted(ids))
            if key in candidates:
                candidates[key] = None
            else:
                candidates[key] = (i,order,ids)
    boundary = {k:v for k,v in candidates.items() if v is not None}
    corners = {v[2][j] for v in boundary.values() for j in range(3)}
    out = {'plate':[], 'column':[]}
    for other in ('PLATE', 'WEB', 'FLANGE1', 'FLANGE2'):
        for eid in model['sets'][other]:
            conn = model['elements'][str(eid)]
            if sum(n in corners for n in conn[:4]) < 3:
                continue
            for order in FACES:
                key = tuple(sorted(conn[q] for q in order))
                if key in boundary:
                    out['plate' if other=='PLATE' else 'column'].append(boundary.pop(key))
    if not all(out.values()):
        raise ValueError('Missing rib receiving faces for '+group)
    return out


def rib_actions(model, stresses, displacements):
    c, local = model['input']['base']['connection'], model['input']['local']
    origin = np.array([0.,0.,c['tp']])
    nodes = {int(i):np.array(p) for i,p in model['nodes'].items()}
    output = {}
    for name in model['sets']:
        if not name.startswith(('NA','NM')):
            continue
        conn = [model['elements'][str(e)] for e in model['sets'][name]]
        field = SectionField([[nodes[n] for n in row] for row in conn],
                             [[displacements[n] for n in row] for row in conn],local['steel_E'],local['steel_nu'])
        if not field.straight.all():
            raise ValueError('Rib face integration requires affine geometry')
        sets = face_sets(model,name,conn)
        faces = {k:[row[2] for row in rows] for k,rows in sets.items()}
        f = component_forces(model,stresses,model['sets'][name])
        ids = {n for rows in faces.values() for tri in rows for n in tri}
        projection = project(faces,nodes,{n:f[n] for n in ids},origin,symmetry_y=model['symmetry_y'])
        result = {}
        for surface, rows in sets.items():
            total = np.zeros(6)
            for i,order,ids6 in rows:
                corners = list(order[:3])
                xyz = field.xyz[i,corners]
                normal = np.cross(xyz[1]-xyz[0],xyz[2]-xyz[0])
                if np.dot(normal,xyz.mean(axis=0)-field.xyz[i,:4].mean(axis=0)) < 0:
                    normal *= -1
                force = (TRI @ (field.stress[i,corners] @ normal))/6
                total += np.r_[force.sum(axis=0),np.cross(TRI @ xyz-origin,force).sum(axis=0)]
            eq = np.r_[projection[surface]['force_N'],projection[surface]['moment_Nmm']]
            if model['symmetry_y'] and name.startswith('NA'):
                # Restore the complete central rib; symmetry reactions cancel.
                total += mirror(total)
                eq += mirror(eq)
            result[surface] = dict(direct=total.tolist(),equilibrated=eq.tolist())
        output[name] = result
        if model['symmetry_y'] and name.startswith('NM'):
            reflected = 'NM'+str(int(name[2:])-1)
            output[reflected] = {k:{method:mirror(v).tolist() for method,v in methods.items()}
                                 for k,methods in result.items()}
    for result in output.values():
        result['sum_about_plate_top'] = {method:(np.array(result['plate'][method])+
            result['column'][method]).tolist() for method in ('direct','equilibrated')}
    return output
