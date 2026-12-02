"""Integrate tractions on finite cuts through straight-sided quadratic tetrahedra.

The slice is made in the analysis mesh, with its split component nodes. A plane
on a shared face takes the requested one-sided limit. Curved intersecting cells
are rejected rather than silently replacing their geometry by their chords.
"""
from itertools import combinations

import numpy as np

from .forces import EDGES, shape_grad

_NATURAL = np.vstack([np.zeros(3), np.eye(3)])
_GRADS = np.stack([shape_grad(p) for p in _NATURAL])
_TRI_RULE = np.array([[4, 1, 1], [1, 4, 1], [1, 1, 4]]) / 6


class UnsupportedSection(ValueError):
    """The geometric cut falls outside the integration method's physical domain."""


def _clip(vertices, axis, value, sign):
    """Clip a cyclic polygon to one coordinate half-space."""
    if not len(vertices):
        return vertices
    out = []
    old = vertices[-1]
    a = sign * (old[axis] - value)
    for new in vertices:
        b = sign * (new[axis] - value)
        if (a < 0) != (b < 0):
            out.append(old + a / (a - b) * (new - old))
        if b >= 0:
            out.append(new)
        old, a = new, b
    return np.asarray(out)


def _polygon(corners, axis, level, tolerance):
    distance = corners[:, axis] - level
    on = abs(distance) <= tolerance
    points = list(corners[on])
    for a, b in combinations(range(4), 2):
        if not (on[a] or on[b]) and distance[a] * distance[b] < 0:
            points.append(corners[a] + distance[a] / (distance[a] - distance[b]) *
                          (corners[b] - corners[a]))
    if len(points) < 3:
        return np.empty((0, 3))
    xy = np.delete(np.array(points), axis, axis=1)
    centered = xy - xy.mean(axis=0)
    return np.array(points)[np.argsort(np.arctan2(centered[:, 1], centered[:, 0]))]


class SectionField:
    def __init__(self, xyz, displacements, E, nu):
        self.xyz = np.asarray(xyz, float)
        u = np.asarray(displacements, float)
        if (self.xyz.ndim != 3 or self.xyz.shape[1:] != (10, 3) or self.xyz.shape != u.shape
                or not np.isfinite(self.xyz).all() or not np.isfinite(u).all()
                or not np.isfinite(E) or E <= 0 or not -1 < nu < .5):
            raise ValueError('Invalid C3D10 elastic field')
        corners = self.xyz[:, :4]
        ids = np.array(EDGES)
        mids = (corners[:, ids[:, 0]] + corners[:, ids[:, 1]]) / 2
        # The nodal bounding box alone can miss an excursion of a curved edge.
        controls = np.concatenate([corners, 2*self.xyz[:, 4:] - mids], axis=1)
        self.lo, self.hi = controls.min(axis=1), controls.max(axis=1)
        lengths = np.max(self.hi - self.lo, axis=1)
        self.tol = 1e-9 * np.maximum(lengths, 1.)
        jac = np.swapaxes(corners[:, 1:] - corners[:, :1], 1, 2)
        if np.any(np.linalg.det(jac) <= 0):
            raise ValueError('Nonpositive tetrahedron')
        self.straight = np.max(np.linalg.norm(self.xyz[:, 4:] - mids, axis=2), axis=1) <= self.tol
        self.inverse = np.linalg.inv(jac)
        du = np.einsum('eni,vnj,ejk->evik', u, _GRADS, self.inverse, optimize=True)
        mu = E / (2 * (1 + nu))
        lame = E * nu / ((1 + nu) * (1 - 2 * nu))
        self.stress = mu * (du + du.swapaxes(2, 3)) + lame * np.trace(
            du, axis1=2, axis2=3)[:, :, None, None] * np.eye(3)

    def full_cut(self, axis, level, origin):
        """Integrate an unbounded interior cut through many elements at once.

        The sorted vertex levels determine the cyclic order of the intersection
        polygon. A plane passing through any vertex uses the one-sided algorithm.
        """
        elements = np.flatnonzero((self.lo[:, axis] <= level + self.tol)
                                  & (self.hi[:, axis] >= level - self.tol))
        if not self.straight[elements].all():
            return self.cut(axis, level, origin)
        xyz = self.xyz[elements, :4]
        coordinate = xyz[:, :, axis]
        if np.any(np.abs(coordinate - level) <= self.tol[elements, None]):
            return self.cut(axis, level, origin)
        order = np.argsort(coordinate, axis=1)
        row = np.arange(len(elements))[:, None]
        xyz = xyz[row, order]
        traction = self.stress[elements, :, :, axis][row, order]
        count = (coordinate < level).sum(axis=1)
        area, force, moment = 0., np.zeros(3), np.zeros(3)
        # Edges of each polygon in perimeter order for sorted tetrahedron vertices.
        rings = {1: ((0,1),(0,2),(0,3)), 2: ((0,2),(0,3),(1,3),(1,2)),
                 3: ((0,3),(1,3),(2,3))}
        for number, edges in rings.items():
            selected = count == number
            if not selected.any():
                continue
            corners, stress = xyz[selected], traction[selected]
            start, end = np.array(edges).T
            delta = corners[:,end] - corners[:,start]
            ratio = ((level - corners[:,start,axis]) / delta[:,:,axis])[:,:,None]
            polygon = corners[:,start] + ratio * delta
            values = stress[:,start] + ratio * (stress[:,end] - stress[:,start])
            for i in range(1, len(edges)-1):
                positions = polygon[:,[0,i,i+1]] - origin
                loads = values[:,[0,i,i+1]]
                size = np.linalg.norm(np.cross(positions[:,1]-positions[:,0],
                                               positions[:,2]-positions[:,0]), axis=1) / 2
                load_sum = loads.sum(axis=1)
                area += size.sum()
                force += (size[:,None] * load_sum).sum(axis=0) / 3
                # Exact integral of two linear fields using triangle barycentrics:
                # mean(L_i L_j) is 1/6 on the diagonal and 1/12 off the diagonal.
                product = (np.cross(positions.sum(axis=1), load_sum)
                           + np.cross(positions, loads).sum(axis=1))
                moment += (size[:,None] * product).sum(axis=0) / 12
        return dict(area_mm2=float(area), force_N=force.tolist(), moment_Nmm=moment.tolist())

    def cut(self, axis, level, origin, *, bounds=(), side='minus', first_axis=None, z_geometry=False, mean_tensor=False, tensor_first_z=False):
        """Positive coordinate normal. bounds contains (axis, lower, upper)."""
        origin = np.asarray(origin, float)
        if (axis not in (0, 1, 2) or first_axis not in (None, 0, 1, 2) or side not in ('minus', 'plus') or origin.shape != (3,)
                or not np.isfinite(origin).all() or not np.isfinite(level)):
            raise ValueError('Invalid cut plane')
        if side == 'minus':
            use = (self.lo[:, axis] < level - self.tol) & (self.hi[:, axis] >= level - self.tol)
        else:
            use = (self.lo[:, axis] <= level + self.tol) & (self.hi[:, axis] > level + self.tol)
        axes = set()
        for d, low, high in bounds:
            if d not in (0, 1, 2) or d == axis or d in axes or not np.isfinite([low, high]).all() or high <= low:
                raise ValueError('Invalid cut window')
            axes.add(d)
            use &= (self.lo[:, d] < high) & (self.hi[:, d] > low)
        area, force, moment = 0., np.zeros(3), np.zeros(3)
        z_first = np.zeros(3)
        first = np.zeros(3)
        stress_integral = np.zeros((3,3)) if mean_tensor or tensor_first_z else None
        stress_z_integral = np.zeros((3,3)) if tensor_first_z else None
        z_area = z2_area = 0.0
        for i in np.flatnonzero(use):
            if not self.straight[i]:
                raise UnsupportedSection('Curved cell in the cut window; a curved section integration is required')
            corners = self.xyz[i, :4]
            polygon = _polygon(corners, axis, level, self.tol[i])
            for d, low, high in bounds:
                polygon = _clip(_clip(polygon, d, low, 1), d, high, -1)
            for j in range(1, len(polygon) - 1):
                triangle = polygon[[0, j, j + 1]]
                da = np.linalg.norm(np.cross(triangle[1] - triangle[0], triangle[2] - triangle[0])) / 2
                quadrature = _TRI_RULE @ triangle
                natural = (quadrature - corners[0]) @ self.inverse[i].T
                shapes = np.column_stack([1 - natural.sum(axis=1), natural])
                traction = shapes @ self.stress[i, :, :, axis]
                area += da
                if tensor_first_z:
                    weights = (quadrature[:, 2] - origin[2]) @ shapes / len(shapes)
                    stress_z_integral += da * np.einsum("v,vij->ij", weights, self.stress[i])
                if stress_integral is not None:
                    stress_integral += da * np.einsum("v,vij->ij", shapes.mean(axis=0), self.stress[i])
                if z_geometry:
                    z = quadrature[:, 2] - origin[2]
                    z_area += da * z.mean()
                    z2_area += da * (z*z).mean()
                force += da * traction.mean(axis=0)
                moment += da * np.cross(quadrature - origin, traction).mean(axis=0)
                z_first += da * ((quadrature[:, 2:3] - origin[2]) * traction).mean(axis=0)
                if first_axis is not None:
                    lever = quadrature[:,first_axis] - origin[first_axis]
                    first += da * (lever[:,None] * traction).mean(axis=0)
        result = dict(area_mm2=float(area), force_N=force.tolist(), moment_Nmm=moment.tolist(),
                      z_first_traction_Nmm=z_first.tolist())
        if tensor_first_z and area > 0:
            result["area_mean_z_tensor_MPa_mm"] = (stress_z_integral / area).tolist()
        if stress_integral is not None and area > 0:
            tensor = stress_integral / area
            deviator = tensor - np.eye(3)*np.trace(tensor)/3
            result["area_mean_tensor_MPa"] = tensor.tolist()
            result["mises_of_mean_tensor_MPa"] = float(np.sqrt(1.5*np.sum(deviator**2)))
        if z_geometry and area > 0:
            result['centroid_z_mm'] = float(origin[2] + z_area / area)
            result['centroidal_int_z2_mm4'] = float(z2_area - z_area*z_area/area)
        if first_axis is not None:
            result['first_traction_Nmm'] = first.tolist()
        return result
