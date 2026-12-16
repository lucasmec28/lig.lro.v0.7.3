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
def fim(i):return 74.-configs[i][2]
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
@lru_cache(None)
def patch(d,nar,alma=6.,k=2):
    # Topologia conforme na placa e no W, sem vínculo de nós pendentes.
    # Todos os lados externos das células triangulares auxiliares são bissectados.
    # Há três quadriláteros bilineares por triângulo. O arco é inscrito, sem degraus.
    bx=list(np.linspace(0,alma,k+1))+[10.]
    by=list(np.linspace(0,d,k+1))+([10.] if d<10 else [])
    pts=set()
    for x in bx:
        pts.update([(x,0.),(x,10.)])
    for y in by:
        pts.update([(0.,y),(10.,y)])
    arc=10*(1-np.stack([np.sin(np.linspace(0,np.pi/2,nar+1)),np.cos(np.linspace(0,np.pi/2,nar+1))],axis=1))
    pts.update(map(tuple,arc.round(8)))
    pts.update([(1.6,1.6),(5.,5.),(7.,7.),(7.2,3.),(3.,7.2)])
    pts=np.array(sorted(pts))
    tri=Delaunay(pts).simplices
    edges=set(tuple(sorted((a,b))) for t in tri for a,b in zip(t,np.roll(t,1)))
    aid=[np.argmin(np.linalg.norm(pts-p,axis=1)) for p in arc]
    if not all(tuple(sorted(pair)) in edges for pair in zip(aid,aid[1:])):
        # Triangular cada um dos dois domínios em separado para impor todas as cordas.
        # As cordas internas são fronteira do domínio convexo do vazio junto ao raio.
        fronteira=np.zeros(len(pts),bool);fronteira[aid]=True
        fora=np.linalg.norm(pts-10.,axis=1)<10.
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
        inside=np.max((10.-O)@np.array([np.sin(theta),np.cos(theta)]))>10.*np.cos(np.pi/4/nar)
        for j in range(3):
            Q=np.array([T[j],(T[j]+T[(j+1)%3])/2,O,(T[j]+T[j-1])/2])
            quads.append((Q,inside))
    return quads
def concordancias(point,c,leg,level,alma=6.):
    result=[]
    for sx in (-1,1):
        for sy in (-1,1):
            for Q,inside in patch(min(leg,10.),configs[level][3],alma,configs[level][4]):
                nodes=[point(sx*(3.8+a),sy*(120.-b)) for a,b in Q]
                if inside:result.append(len(c))
                c.append(nodes if sx*sy<0 else nodes[::-1])
    return result
