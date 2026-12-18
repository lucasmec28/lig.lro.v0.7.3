"""Parâmetros de pesquisa. mm. A concordância é nominal e poligonal."""
from functools import lru_cache
import numpy as np
from scipy.spatial import Delaunay
# nome, passo local, recuo da ponta, número de cordas, subdivisão do filete, modos incompatíveis
configs={
  17:('R',.1875,0.,6,6,True),
  18:('RJ',.1875,5.,6,6,True),
  16:('QJ',.375,5.,6,4,True),
  15:('Q',.375,0.,6,4,True),
  14:('P',.375,0.,6,2,True),
  7:('G',1.50,0.,6,2,True),
  8:('H',.75,0.,6,2,True),
  9:('I',.375,0.,6,2,True),
  10:('J',.75,5.,6,2,True),
  11:('K',.75,10.,6,2,True),
  12:('L',.75,0.,6,2,False),
  13:('M',.75,0.,10,2,True),
}
def label(i):return configs[i][0]
def grade(i,d,seg,mirror,alma=6.):
    _,h,rec,nar,k,_=configs[i];p=74-rec
    # Em 6 e 8 mm há um intervalo adicional até completar o raio de 10 mm.
    xs=mirror([0]+seg(3.8,3.8+alma,2*k)+[8.8+alma/2,13.8,14.8]+seg(14.8,60,8)+
              [p-3,p-1.5,p-h,p,74.,74+h,81.,95.]+seg(95,145,4)+[157.,170.])
    ext=d;d=min(10.,d)
    ys=mirror(seg(0,102,7)+[106.,109.,110.]+(seg(110,120-d,2) if d<10 else [])+
              seg(120-d,120,2*k)+[120+.75,126.5,133-.75]+seg(133,133+ext,2*k)+
              [139+ext,160]+seg(160,210,4)+[222,235])
    if i in [14,15,16]:ys=mirror(list(ys[ys>=0])+[107.5,108.25,108.625])
    if i in [17,18]:ys=mirror(list(ys[ys>=0])+[107.5,108.25,108.625,108.8125])
    return xs,ys
def grade_perfil(g, i, leg, alma, pad, seg, mirror, *, estender_alma=False):
    """Mantém a densidade junto às pontas e as divisões nas faces dos filetes."""
    _,h,rec,_,k,_=configs[i]
    p=round(g.xf-rec,8)
    trans=p-min(14.,(p-g.xi)*.7)
    if trans>=p-3 or trans<=g.xi:
        raise ValueError("A mesa não permite a discretização da extremidade do cordão.")
    px,py=g.ax-pad,g.ay-pad
    d=perna_grade(leg,g.s)
    # Em cada transição, os dois lados da malha têm as mesmas subdivisões.
    xs=([0.]+seg(g.xw,g.xw+alma,2*k)+[g.xw+(alma+g.s)/2,g.xw+g.s]
        +([g.xw+g.s+.5] if alma==g.s else [])
        +seg(g.xi,trans,8)+[p-3.,p-1.5,p-h,p,g.xf,g.xf+h,(g.xf+px)/2]
        +seg(px,g.ax+pad,4)+[(g.ax+pad+g.B/2)/2,g.B/2])
    delta=min(.75,g.tf/4)
    ys=(seg(0.,g.ya-7.,7)+[g.ya-3.,g.ya,g.ya+1.]
        +([g.ya+.5] if estender_alma else [])
        +(seg(g.ya+1.,g.yi-d,2) if d<g.s else [])
        +seg(g.yi-d,g.yi,2*k)+[g.yi+delta,g.ye-g.tf/2,g.ye-delta]
        +seg(g.ye,g.ye+leg,2*k)+[(g.ye+leg+py)/2]
        +seg(py,g.ay+pad,4)+[(g.ay+pad+g.L/2)/2,g.L/2])
    return mirror(np.round(xs,8)),mirror(np.round(ys,8))


def perna_grade(leg,s):
    # Para uma folga residual muito pequena, acomodar a diferença só depois do arco.
    return s if leg>=s-.25 else leg


def ajustar_pernas(xy,g,leg,alma):
    """Mapeia as faces expostas sem deslocar a raiz ou a concordância.

    O prolongamento ocorre no trecho reto da parede. A primeira fileira
    após cada pé permanece ortogonal para os cortes de metal-base.
    """
    x,y=np.abs(xy).T
    if leg!=perna_grade(leg,g.s):
        d=leg-g.s
        if alma>g.s:
            # Neste ramo, a mesa pode apenas encurtar a perna da grade.
            lim=g.ya
            pontos=[lim,lim+.5,lim+1.,g.yi]
        elif d<=5.:
            # Inclui as transições de 11 e 12 mm da campanha original.
            lim=g.ya-7.
            pontos=[lim,g.ya,g.ya+1.,g.yi]
        else:
            lim=0.
            pontos=[0.,g.ya,g.ya+1.,g.yi]
        mask=(x>=g.xi)&(y>lim)&(y<g.yi)
        delta=np.interp(y[mask],pontos,[0.,d,d,0.])
        xy[mask,1]=np.sign(xy[mask,1])*(y[mask]-delta)
    if alma>g.s:
        d=alma-g.s
        mask=(y<=g.ya)&(x>g.xw)&(x<g.xf)
        pontos=[g.xw,g.xw+g.s,g.xw+g.s+.5,g.xf]
        delta=np.interp(x[mask],pontos,[0.,d,d,0.])
        xy[mask,0]=np.sign(xy[mask,0])*(x[mask]+delta)


def _lado(perna,k,s,r):
    # A face interna inclui a tangência real. A externa conforma-se ao filete.
    ext=list(np.linspace(0.,perna,k+1))+([s] if perna<s else [])
    interno=ext.copy()
    if r<s:
        j=min(range(1,len(ext)-1),key=lambda n:abs(r-ext[n]))
        interno[j]=r
    return ext,interno


def tangencias(xy,g,leg,alma,k):
    """Ajusta as fileiras retas no prolongamento dos dois lados internos do arco."""
    if not 0<g.r<g.s:
        return
    x,y=np.abs(xy).T
    for i,perna,origem,sinal,faixa in (
            (0,alma,g.xw,1,y>=g.yi),(1,perna_grade(leg,g.s),g.yi,-1,x<=g.xw)):
        ext,interno=_lado(perna,k,g.s,g.r)
        def bissetar(l):
            return sorted(l+[(a+b)/2 for a,b in zip(l,l[1:])])
        v=xy[:,i]
        dist=(abs(v)-origem)*sinal
        for a,b in zip(bissetar(ext),bissetar(interno)):
            mask=faixa & (abs(dist-a)<1.e-7)
            v[mask]=np.sign(v[mask])*round(origem+sinal*b,8)


@lru_cache(128)
def patch(d,nar,alma=6.,k=2,s=10.,r=10.):
    # Topologia conforme na placa e no W, sem vínculo de nós pendentes.
    # Todos os lados externos das células triangulares auxiliares são bissectados.
    # Há três quadriláteros bilineares por triângulo. O arco é inscrito, sem degraus.
    bx,bi=_lado(alma,k,s,r)
    by,bj=_lado(d,k,s,r)
    pts=set()
    for x,a in zip(bx,bi):
        pts.update([(a,0.),(x,s)])
    for y,a in zip(by,bj):
        pts.update([(0.,a),(s,y)])
    arc=r*(1-np.stack([np.sin(np.linspace(0,np.pi/2,nar+1)),np.cos(np.linspace(0,np.pi/2,nar+1))],axis=1))
    pts.update(map(tuple,arc.round(8)))
    pts.update([(r*.16,r*.16),(s*.5,s*.5),(s*.7,s*.7),(s/10*7.2,s*.3),(s*.3,s/10*7.2)])
    pts=np.array(sorted(pts))
    tri=Delaunay(pts).simplices
    edges=set(tuple(sorted((a,b))) for t in tri for a,b in zip(t,np.roll(t,1)))
    aid=[np.argmin(np.linalg.norm(pts-p,axis=1)) for p in arc]
    if not all(tuple(sorted(pair)) in edges for pair in zip(aid,aid[1:])):
        # Triangular cada um dos dois domínios em separado para impor todas as cordas.
        # As cordas internas são fronteira do domínio convexo do vazio junto ao raio.
        fronteira=np.zeros(len(pts),bool);fronteira[aid]=True
        fora=(np.linalg.norm(pts-r,axis=1)<r) | (pts>r).any(axis=1)
        ext=np.where(fora|fronteira)[0];inn=np.where(~fora|fronteira)[0]
        a=inn[Delaunay(pts[inn]).simplices]
        b=ext[Delaunay(pts[ext]).simplices]
        tri=np.vstack((a[~np.all(fronteira[a],axis=1)],b))
        edges=[tuple(sorted((i,j))) for t in tri for i,j in zip(t,np.roll(t,1))]
        assert all(edges.count(tuple(sorted(pair)))==2 for pair in zip(aid,aid[1:]))
    quads=[]
    for T in pts[tri]:
        O=T.mean(0)
        # Usar o contorno poligonal, inclusive nos triângulos rasos junto ao arco.
        theta=(np.arange(nar)+0.5)*(np.pi/2/nar)
        inside=np.all(O<r) and np.max((r-O)@np.array([np.sin(theta),np.cos(theta)]))>r*np.cos(np.pi/4/nar)
        for j in range(3):
            Q=np.array([T[j],(T[j]+T[(j+1)%3])/2,O,(T[j]+T[j-1])/2])
            quads.append((Q,inside))
    return quads
def concordancias(point,c,leg,level,alma=6.,g=None):
    if g is None:
        from geometria import geometria
        g=geometria()
    if g.r==0.:return []
    result=[]
    for sx in (-1,1):
        for sy in (-1,1):
            for Q,inside in patch(perna_grade(leg,g.s),configs[level][3],alma,configs[level][4],g.s,g.r):
                nodes=[point(sx*(g.xw+a),sy*(g.yi-b)) for a,b in Q]
                if inside:result.append(len(c))
                c.append(nodes if sx*sy<0 else nodes[::-1])
    return result
