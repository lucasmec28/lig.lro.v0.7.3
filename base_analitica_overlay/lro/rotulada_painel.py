"""Painel local Tipo 2. Membrana Q4 e placa de Mindlin com corte MITC4.

Unidades N, mm, MPa. A análise é linear, sem interação de contato ou
plastificação. O modelo complementar não redefine as resistências da NBR.
"""
from functools import lru_cache
from math import ceil, cos, pi

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu


E, NU = 200000., .30
D = E / (1-NU**2) * np.array([[1., NU, 0.], [NU, 1., 0.], [0., 0., (1-NU)/2]])
GS = 5 / 6 * E / (2*(1+NU))
CASES = ('quatro hastes', 'linha dianteira', 'linha oposta')
GAUSS = (-1/3**.5, 1/3**.5)
LIMIT = .10


def _mesh(L, B, d, bf, tw, tf, a, s, df, n):
    """Half domain y >= 0. Structured sectors join each hole to its washer."""
    lo, hi, h = a-s/2, a+s/2, d/2-tf
    if min(lo-tw/2, h-hi, B/2-hi, L-d, s-df/cos(pi/(4*n))) <= 1.e-6:
        raise ValueError('Fora da malha de duas arruelas por semiplaca.')
    def axis(stops):
        pts = [0.]
        for p in sorted(set(stops)):
            # The central square has n elements per side.
            count = n if p == hi else max(1, ceil((p-pts[-1])*n/s))
            pts.extend(np.linspace(pts[-1], p, count+1)[1:])
        return np.array(pts)
    pos = axis([lo, hi, h, d/2, L/2])
    xs = np.r_[-pos[:0:-1], pos]
    ys = axis([tw/2, lo, hi, B/2])
    # Keep the actual flange footprint without creating a vanishing cell.
    # An edge too close to the square is approximated on the inside.
    edge = bf/2
    k = np.argmin(abs(ys-edge))
    if ys[k] not in (lo,hi,tw/2,B/2) and edge < B/2:
        ys[k] = edge
    if len(xs)*len(ys) > 6500:
        raise ValueError('Malha além do limite de memória.')
    ids, elements, ring, welds = {}, [], [], []

    def node(x, y):
        return ids.setdefault((round(float(x),8), round(float(y),8)), len(ids))

    for x, xx in zip(xs, xs[1:]):
        for y, yy in zip(ys, ys[1:]):
            if lo < abs(x+xx)/2 < hi and lo < (y+yy)/2 < hi:
                continue
            elements.append([node(x,y), node(xx,y), node(xx,yy), node(x,yy)])
    exterior = len(elements)
    for cx in (-a,a):
        # CCW square and circumscribed polygon, both starting at bottom left.
        xp = xs[np.abs(xs-cx) <= s/2+1.e-8]
        yp = ys[(ys >= lo) & (ys <= hi)]
        square = np.array([(x,lo) for x in xp[:-1]] + [(xp[-1],y) for y in yp[:-1]]
                          + [(x,hi) for x in xp[:0:-1]] + [(xp[0],y) for y in yp[:0:-1]])
        if len(square) != 4*n:
            raise ValueError('Contorno incompatível com a malha.')
        ang = np.arange(4*n)*pi/(2*n) - 3*pi/4
        hole = [cx,a] + df/(2*cos(pi/(4*n)))*np.column_stack([np.cos(ang), np.sin(ang)])
        steps = max(2,ceil(n*(s-df)/(2*s)))
        for j in range(steps+1):
            points = [node(*p) for p in (hole+(square-hole)*j/steps)]
            if j:
                for i in range(4*n):
                    elements.append([ring[i-1],points[i-1],points[i],ring[i]])
            ring = points
        welds.append((cx,np.array(ring)))
    xy = np.array(list(ids))
    x, y = np.abs(xy.T)
    support = ((x <= d/2+1.e-7) & ((y <= tw/2+1.e-7) |
               ((x >= h-1.e-7) & (y <= bf/2+1.e-7))))
    return xy, np.array(elements), support, welds, exterior


def _shape(x, y):
    return (np.array([(1-x)*(1-y), (1+x)*(1-y), (1+x)*(1+y), (1-x)*(1+y)])/4,
            np.array([[y-1,1-y,1+y,-1-y],[x-1,-1-x,1+x,1-x]])/4)


def _edge(xy, x, y, direction):
    """Covariant transverse shear on the natural edge midpoint."""
    N, grad = _shape(x,y)
    tangent = grad[direction] @ xy
    b = np.zeros((len(xy),12))
    b[:,0::3] = grad[direction]
    b[:,1::3] = tangent[:,0,None]*N
    b[:,2::3] = tangent[:,1,None]*N
    return b


def _operators(xy):
    """u + z bx, v + z by, w. Tied shear strains before mapping to x,y."""
    gx0, gx1 = [_edge(xy,0,k,0) for k in (-1,1)]
    gy0, gy1 = [_edge(xy,k,0,1) for k in (-1,1)]
    for x in GAUSS:
        for y in GAUSS:
            N, grad = _shape(x,y)
            jac = grad @ xy
            det = np.linalg.det(jac)
            if np.min(det) < 1.e-8:
                raise ValueError('Elemento de placa degenerado.')
            inv = np.linalg.inv(jac)
            dxy = inv @ grad
            m = np.zeros((len(xy),3,8))
            m[:,0,::2] = m[:,2,1::2] = dxy[:,0]
            m[:,1,1::2] = m[:,2,::2] = dxy[:,1]
            b = np.zeros((len(xy),3,12))
            b[:,:,1::3], b[:,:,2::3] = m[:,:,::2], m[:,:,1::2]
            shear = inv @ (np.stack([(1-y)*gx0+(1+y)*gx1, (1-x)*gy0+(1+x)*gy1],1)/2)
            yield N, det, m, b, shear


def _solve(elements, ke, fixed, rhs):
    """Solve all load cases together. Return local displacements and reactions."""
    dim = rhs.shape[1]
    dofs = (elements[:,:,None]*dim+np.arange(dim)).reshape(len(elements),4*dim)
    K = coo_matrix((ke.ravel(), (np.repeat(dofs,4*dim,axis=1).ravel(),
                                 np.tile(dofs,(1,4*dim)).ravel())),
                   shape=(fixed.size,fixed.size)).tocsc()
    free = ~fixed.ravel()
    F = rhs.reshape(fixed.size,-1)
    u = np.zeros_like(F)
    u[free] = splu(K[free][:,free],permc_spec='MMD_AT_PLUS_A').solve(F[free])
    residual = K @ u - F
    if np.max(abs(residual[free])) > 1.e-7*max(1., np.max(abs(F))):
        raise ValueError('Resíduo local excessivo.')
    residual[free] = 0.
    return u[dofs], residual.reshape(rhs.shape)


def _level(geometry, tp, ta, axial, shear, n):
    xy, el, fixed, welds, first = _mesh(*geometry,n)
    L, B, d, bf, tw, tf, a, s, df = geometry
    cell = xy[el]
    km = np.zeros((len(el),8,8))
    kb = np.zeros((len(el),12,12))
    area = np.zeros_like(el,dtype=float)
    for N, det, m, b, q in _operators(cell):
        area += det[:,None]*N
        km += (m.transpose(0,2,1) @ D @ m)*(det*tp)[:,None,None]
        kb += ((b.transpose(0,2,1) @ D @ b)*(tp**3/12)
               + (q.transpose(0,2,1) @ q)*(GS*tp))*det[:,None,None]

    # Equivalent consistent nodal loads. In uplift each washer transfers Ti
    # over its annulus. In compression, the two holes do not bear on grout.
    fm = np.zeros((len(xy),2,3))
    fb = np.zeros((len(xy),3,3))
    if axial < 0:
        area[:first] = 0.
    pressure = axial/(2*area.sum())
    np.add.at(fb[:,0], el, area[:,:,None]*pressure)
    offset = (tp+ta/2)/2 + ta/2
    for cx, nodes in welds:
        # Perimeter weld carries -V and a linear transverse load with
        # integral moment V*(er+ta/2). Shifting V to midsurface adds V*tp/2.
        force = shear*np.array([.25,.5,0.] if shear*cx>0 else [.25,0.,.5])
        j = np.roll(nodes,-1)
        length = np.linalg.norm(xy[j]-xy[nodes],axis=1)[:,None]
        for A, C in ((nodes,j),(j,nodes)):
            fx = -length*force/(8*s)
            fm[A,0] += fx
            fb[A,1] += fx*(tp/2)
            arm = (2*xy[A,0]+xy[C,0]-3*cx)[:,None]
            fb[A,0] += length*arm*force*offset/(6*(2*s**3/3))

    mf = np.repeat(fixed[:,None],2,axis=1)
    bf = np.repeat(fixed[:,None],3,axis=1)
    mf[xy[:,1]==0,1] = bf[xy[:,1]==0,2] = True
    u, rm = _solve(el,km,mf,fm)
    w, rb = _solve(el,kb,bf,fb)
    # Reflected half cancels Vy, Mx and Mz. Check the other resultants
    # against the specified loads, not merely the assembled nodal rhs.
    moment = shear*(offset+tp/2)
    error = max(np.max(abs(2*rm[:,0].sum(0)-shear))/max(1.,abs(shear)),
                np.max(abs(2*rb[:,0].sum(0)+axial))/max(1.,abs(axial)),
                np.max(abs(2*(rb[:,1]-xy[:,0,None]*rb[:,0]).sum(0)-moment))
                /max(1.,abs(moment),abs(axial)*L))
    peaks = np.zeros(3)
    worst = dict(vm=-1.)
    for N, _, m, b, q in _operators(cell):
        membrane = D @ (m @ u)
        flexion = (tp/2)*D @ (b @ w)
        trans2 = ((1.5*GS*(q @ w))**2).sum(1)
        for face in (-1,1):
            sx, sy, tau = (membrane+face*flexion).transpose(1,0,2)
            vm = np.sqrt(sx**2-sx*sy+sy**2+3*(tau**2+trans2))
            peaks = np.maximum(peaks,vm.max(0))
            i,j = np.unravel_index(vm.argmax(),vm.shape)
            if vm[i,j] > worst['vm']:
                x,y = N @ cell[i]
                worst = dict(vm=float(vm[i,j]),case=CASES[j],x=float(x),y=float(y),face=face,
                             sx=float(sx[i,j]),sy=float(sy[i,j]),tau=float(tau[i,j]),
                             transverse=float(trans2[i,j]**.5))
    if not np.isfinite(peaks).all() or not np.isfinite(error) or error>1.e-7:
        raise ValueError('Equilíbrio do painel não demonstrado.')
    return dict(worst,n=n,nel=len(el),error=float(error),pressure=float(pressure),
                peaks=tuple(map(float,peaks)))


@lru_cache(maxsize=16)
def panel(geometry, tp, ta, axial, shear):
    """Cache only small scalar summaries. Test the peak in *each* load case."""
    levels = [_level(geometry,tp,ta,axial,shear,n) for n in (8,12)]
    delta = max(abs(a-b)/max(b,1.e-9) for a,b in zip(levels[0]['peaks'],levels[1]['peaks']))
    return dict(levels=levels,delta=delta,stable=delta<=LIMIT,worst=max(levels,key=lambda x:x['vm']))
