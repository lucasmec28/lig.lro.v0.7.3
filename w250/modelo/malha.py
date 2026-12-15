"""Parâmetros de pesquisa. mm. A concordância é nominal e poligonal."""
from functools import lru_cache
import numpy as np
from scipy.spatial import Delaunay
# nome, passo local, recuo da ponta, número de cordas, subdivisão do filete, modos incompatíveis
configs={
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
def grade(i,d,seg,mirror):
    _,h,rec,nar,k,_=configs[i];p=74-rec
    # Em 6 e 8 mm há um intervalo adicional até completar o raio de 10 mm.
    xs=mirror([0]+seg(3.8,9.8,2*k)+[11.8,13.8,14.8]+seg(14.8,60,8)+
              [p-3,p-1.5,p-h,p,74.,74+h,81.,95.]+seg(95,145,4)+[157.,170.])
    ys=mirror(seg(0,102,7)+[106.,109.,110.]+(seg(110,120-d,2) if d<10 else [])+
              seg(120-d,120,2*k)+[120+.75,126.5,133-.75]+seg(133,133+d,2*k)+
              [139+d,160]+seg(160,210,4)+[222,235])
    return xs,ys
@lru_cache(None)
def patch(d,nar):
    # Topologia conforme na placa e no W, sem vínculo de nós pendentes.
    # Todos os lados externos das células triangulares auxiliares são bissectados.
    # Há três quadriláteros bilineares por triângulo. O arco é inscrito, sem degraus.
    bx=[0.,3.,6.,10.]
    by=[0.,d/2,d]+([10.] if d<10 else [])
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
    assert all(tuple(sorted(pair)) in edges for pair in zip(aid,aid[1:]))
    quads=[]
    for T in pts[tri]:
        O=T.mean(0)
        inside=np.linalg.norm([10,10]-O)>10.
        for j in range(3):
            Q=np.array([T[j],(T[j]+T[(j+1)%3])/2,O,(T[j]+T[j-1])/2])
            quads.append((Q,inside))
    return quads
def concordancias(point,c,leg,level):
    result=[]
    for sx in (-1,1):
        for sy in (-1,1):
            for Q,inside in patch(leg,configs[level][3]):
                nodes=[point(sx*(3.8+a),sy*(120.-b)) for a,b in Q]
                if inside:result.append(len(c))
                c.append(nodes if sx*sy<0 else nodes[::-1])
    return result
