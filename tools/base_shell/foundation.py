"""Small elastic Hex8 footing coupled to shell contact and anchor embedment.

Uses supplied block/grout geometry and elastic constants, with DG1 Appendix D
exterior footing restraints. This is a mechanical support, not an RC design.
No fitted Winkler coefficient or fixed anchor-embedment assumption is used.
"""
from functools import lru_cache
import math
import numpy as np

SIGNS=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],
                [-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])


def shape8(q):return np.prod(1+SIGNS*np.array(q),axis=1)/8


@lru_cache(maxsize=4096)
def hex_matrix(dx,dy,dz,E,nu):
    """Fully integrated trilinear hexahedron, small-strain isotropic elasticity."""
    if min(dx,dy,dz,E)<=0 or not -1<nu<.5:raise ValueError('Invalid Hex8')
    lam=E*nu/((1+nu)*(1-2*nu));mu=E/(2*(1+nu))
    C=np.zeros((6,6));C[:3,:3]=lam
    for i in range(3):C[i,i]+=2*mu
    C[3:,3:]=mu*np.eye(3)
    k=np.zeros((24,24));g=1/math.sqrt(3)
    for r in (-g,g):
        for s in (-g,g):
            for t in (-g,g):
                a,b,c=SIGNS.T
                grad=np.array([a*(1+b*s)*(1+c*t)/(4*dx),
                               b*(1+a*r)*(1+c*t)/(4*dy),
                               c*(1+a*r)*(1+b*s)/(4*dz)])
                B=np.zeros((6,24))
                for n,(x,y,z) in enumerate(grad.T):
                    B[:,3*n:3*n+3]=[[x,0,0],[0,y,0],[0,0,z],[y,x,0],[0,z,y],[z,0,x]]
                k+=B.T@C@B*(dx*dy*dz/8)
    return k


def subdivide(breaks,size):
    points=[]
    for a,b in zip(sorted(set(breaks)),sorted(set(breaks))[1:]):
        points.extend(np.linspace(a,b,max(1,math.ceil((b-a)/size))+1)[:-1])
    return np.r_[points,max(breaks)]


def add_foundation(system,c,assembly,groups,*,mesh_size,penalty_factor=1000.):
    if mesh_size<=0 or penalty_factor<=0:raise ValueError('Invalid foundation mesh/penalty')
    x=subdivide([c.block_xmin,-assembly.grout_length/2,assembly.grout_length/2,c.block_xmax],mesh_size)
    y=subdivide([c.block_ymin,-assembly.grout_width/2,assembly.grout_width/2,c.block_ymax],mesh_size)
    z=subdivide([c.footing_bottom_z,c.anchor_bottom_z,-c.grout_t,0.],mesh_size)
    nodes={};cells={};first=len(system.nodes)
    def node(i,j,k):
        key=(i,j,k)
        if key not in nodes:
            n=system.node((x[i],y[j],z[k]));nodes[key]=n
            system.fixed.update(6*n+d for d in (3,4,5))
            if z[k]<=-c.grout_t+1e-8 and (i in (0,len(x)-1) or j in (0,len(y)-1) or k==0):
                system.fixed.update(6*n+d for d in (0,1,2))
        return nodes[key]
    for i in range(len(x)-1):
        for j in range(len(y)-1):
            for k in range(len(z)-1):
                grout=z[k]>=-c.grout_t-1e-8
                if grout and (abs((x[i]+x[i+1])/2)>assembly.grout_length/2 or
                              abs((y[j]+y[j+1])/2)>assembly.grout_width/2):continue
                ijk=[(i,j,k),(i+1,j,k),(i+1,j+1,k),(i,j+1,k),
                     (i,j,k+1),(i+1,j,k+1),(i+1,j+1,k+1),(i,j+1,k+1)]
                ids=[node(*v) for v in ijk];cells[i,j,k]=ids
                E,nu=(c.grout_E,c.grout_nu) if grout else (c.concrete_E,c.concrete_nu)
                ke=hex_matrix(float(x[i+1]-x[i]),float(y[j+1]-y[j]),float(z[k+1]-z[k]),E,nu)
                dofs=np.array([6*n+d for n in ids for d in range(3)])
                system.matrix_terms.append((dofs,ke))
    def weights(p):
        from itertools import product
        ijk=[min(len(grid)-2,max(0,np.searchsorted(grid,v,side='right')-1)) for grid,v in zip((x,y,z),p)]
        for cell in product(*[(i,i-1) for i in ijk]):
            if cell not in cells:continue
            rs=[2*(v-grid[i])/(grid[i+1]-grid[i])-1 for grid,v,i in zip((x,y,z),p,cell)]
            if max(abs(np.array(rs)))<=1+1e-7:
                return {n:float(w) for n,w in zip(cells[cell],shape8(rs)) if abs(w)>1e-14}
        raise ValueError('Point outside foundation/grout')
    # Replace fixed-end axial anchor connectors by connectors to the deforming
    # embedment. Average over the actual circular rod-end area (quadrature).
    radius=c.rod_pitch_diameter/2
    rg,wg=np.polynomial.legendre.leggauss(3)
    for spring in system.springs:
        if spring.name.startswith('A'):
            center=c.anchor_coordinates[int(spring.name[1:])-1];average={}
            for q,w in zip((rg+1)/2,wg/2):
                r=radius*math.sqrt(q)
                for angle in np.arange(16)*2*math.pi/16:
                    p=(center[0]+r*math.cos(angle),center[1]+r*math.sin(angle),c.anchor_bottom_z)
                    for n,v in weights(p).items():average[n]=average.get(n,0.)+w*v/16
            for n,w in average.items():spring.weights[6*n+2]=-float(w)
        elif spring.name.startswith('BED'):
            n=int(spring.name[3:]);px,py,_=system.nodes[n]
            target=weights((px,py,0.));system.contact_supports[n]=target
            for m,w in target.items():spring.weights[6*m+2]=-w
            spring.stiffness=penalty_factor*c.grout_E/c.grout_t*spring.area
    return {'model':'coupled_elastic_hex8','nodes':len(system.nodes)-first,'first_node':first,'elements':len(cells),
            'mesh_size_mm':mesh_size,'contact_penalty_factor':penalty_factor,
            'contact_penalty_N_mm3':penalty_factor*c.grout_E/c.grout_t,
            'reference':'DG1 Appendix D supplied elastic block geometry/restraints',
            'anchor_bottom':'vertical displacement averaged over pitch-diameter circular end',
            'rod_shear_and_bending_included':False,'qualified_for_design':False}
