"""Reconstruct the equilibrated traction on the shared column/rib footprint.

For each loaded interface node, the traction field reproduces virtual work of
its assembled C3D10 internal force. A continuous quadratic interpolation is
used on the actual footprint; continuity at a common edge is a reconstruction
choice. Stresses from this projection are not weld throat resistances.
"""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from .forces import EDGES


def _rule():
    # Six-point symmetric, degree four. Weights sum to one (multiply by area).
    bary, weights = [], []
    for a, w in ((.445948490915965, .223381589678011), (.091576213509771, .109951743655322)):
        for j in range(3):
            row = [a]*3
            row[j] = 1-2*a
            bary.append(row)
            weights.append(w)
    l = np.asarray(bary)
    shape = np.column_stack((l*(2*l-1), 4*l[:,0]*l[:,1], 4*l[:,1]*l[:,2], 4*l[:,2]*l[:,0]))
    return shape, np.array(weights)


def lower_faces(model, nodes, groups, t):
    result = {}
    for group in groups:
        faces = []
        for eid in model['sets'][group]:
            conn = model['elements'][str(eid)]
            corners = [i for i in range(4) if abs(nodes[conn[i]][2]-t) < 1e-7]
            if len(corners) != 3:
                continue
            mids = []
            for a, b in zip(corners, corners[1:]+corners[:1]):
                k = next(i for i,edge in enumerate(EDGES) if set(edge) == {a,b})
                mids.append(conn[4+k])
            faces.append([conn[i] for i in corners] + mids)
        if not faces:
            raise ValueError('Empty welded footprint: '+group)
        result[group] = faces
    return result


def project(faces, nodes, plus_force, origin, *, symmetry_y):
    shape, weights = _rule()
    origin = np.asarray(origin)
    ids = sorted({n for tris in faces.values() for tri in tris for n in tri})
    if set(ids) != set(plus_force):
        raise ValueError('Weld nodal action and footprint are not on identical nodes')
    index = {node:i for i,node in enumerate(ids)}
    xyz = np.array([nodes[n] for n in ids])
    tractions = np.zeros_like(xyz,dtype=float)
    rhs = np.array([plus_force[n] for n in ids])
    grouped, rows, cols, values = {}, [], [], []
    for name, triangles in faces.items():
        indices = np.array([[index[n] for n in tri] for tri in triangles])
        coords = xyz[indices]
        mids = (coords[:,[0,1,2]]+coords[:,[1,2,0]])/2
        if not np.allclose(mids, coords[:,3:], atol=1e-8, rtol=0):
            raise ValueError('The projection requires affine surface triangles')
        areas = np.linalg.norm(np.cross(coords[:,1]-coords[:,0],coords[:,2]-coords[:,0]),axis=1)/2
        if np.any(areas <= 0):
            raise ValueError('Degenerate weld face')
        grouped[name] = indices, areas
        rows.extend(np.repeat(indices,6,axis=1).ravel())
        cols.extend(np.tile(indices,(1,6)).ravel())
        values.extend((areas[:,None,None] * ((shape.T*weights)@shape)).ravel())
    mass = coo_matrix((values,(rows,cols)),shape=(len(ids),len(ids))).tocsc()
    for d in range(3):
        free = np.ones(len(ids),dtype=bool)
        if symmetry_y and d == 1:
            # Nominal shear t_y vanishes on the mirror plane. Its constrained
            # nodal RHS also contains reaction from the vertical symmetry face.
            free = abs(xyz[:,1]) > 1e-7
        tractions[free,d] = spsolve(mass[free,:][:,free],rhs[free,d])
        if not np.allclose((mass@tractions[:,d])[free],rhs[free,d],rtol=1e-9,atol=1e-7):
            raise ValueError('Surface projection failed virtual work')
    result = {}
    for name,(indices,areas) in grouped.items():
        qxyz = shape @ xyz[indices]
        df = (shape @ tractions[indices]) * (areas[:,None]*weights)[...,None]
        resultant = df.sum(axis=(0,1))
        center = ((areas[:,None]*weights)[...,None]*qxyz).sum(axis=(0,1))/areas.sum()
        result[name] = dict(area_mm2=float(areas.sum()), centroid_mm=center.tolist(),
                            force_N=resultant.tolist(),
                            moment_Nmm=np.cross(qxyz-origin,df).sum(axis=(0,1)).tolist(),
                            moment_about_centroid_Nmm=np.cross(qxyz-center,df).sum(axis=(0,1)).tolist())
    return result
