"""Seção I/H. Modelo sólido 3D independente em N, mm e MPa."""
from malha import *
from geometria import geometria
from soldas import MESAS, ALMAS, validar_espaco
import os, json,time,math
import numpy as np
import scipy.sparse as sp
from pathlib import Path
from itertools import product
from types import SimpleNamespace as Obj
from cvxopt import cholmod,spmatrix,matrix
E=200000.;nu=.30; G=E/2/(1+nu)
D=np.diag([2*G]*3+[G]*3)
D[:3,:3]+=E*nu/((1+nu)*(1-2*nu))
# Ordem de tensões xx, yy, zz, xy, xz, yz. Entrada em deformações de engenharia.
sgn=np.array([[-1,-1,-1],[1,-1,-1],[1,1,-1],[-1,1,-1],[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]])
gp=sgn/np.sqrt(3)
def dn(p):return np.stack([sgn[:,i]*(1+p[(i+1)%3]*sgn[:,(i+1)%3])*(1+p[(i+2)%3]*sgn[:,(i+2)%3])/8 for i in range(3)],axis=1)
DNS=np.array([dn(p) for p in gp])
NS=np.prod((1+gp[:,None,:]*sgn[None,:,:])/2,axis=2)
def element(cor,enh=True,full=False):
    J=DNS.transpose(0,2,1)@cor[:,None]
    det=np.linalg.det(J);assert det.min()>1.e-7
    # Os termos adicionais têm média integral nula e são condensados dentro do elemento.
    grad=np.swapaxes(np.linalg.solve(J,np.broadcast_to(DNS.transpose(0,2,1),(*J.shape[:-1],8))),-2,-1)
    if enh:
        J0=dn([0.,0.,0.]).T@cor
        g0=(np.linalg.inv(J0).transpose(0,2,1)[:,None]*gp[None,:,:,None])*(np.linalg.det(J0)[:,None]/det)[:,:,None,None]
        grad=np.concatenate([grad,g0],axis=2)
    B=np.zeros((len(cor),8,6,grad.shape[2]*3))
    for i in range(3):B[:,:,i,i::3]=grad[:,:,:,i]
    for j,(a,b) in enumerate([(0,1),(0,2),(1,2)]):
        B[:,:,3+j,a::3]=grad[:,:,:,b]; B[:,:,3+j,b::3]=grad[:,:,:,a]
    n=B.shape[-1]
    def gram(b):return b.reshape(len(cor),48,n).transpose(0,2,1)@((D@b)*det[:,:,None,None]).reshape(len(cor),48,n)
    k=gram(B)
    if not enh:return k,B,det,None
    r=-np.linalg.solve(k[:,24:,24:],k[:,24:,:24])
    kk=k[:,:24,:24]+k[:,:24,24:]@r
    b=B[:,:,:,:24]+B[:,:,:,24:]@r[:,None]
    return kk,b,det,(B,k,r) if full else None
def mirror(pos):
    a=np.array(sorted(set(pos)))
    return np.r_[-a[a>0][::-1],a]
def planta(level,leg=6.,pad=25.,rad=11.,alma=6.,geo=None,tipo=None):
    g=geo or geometria(None,"D44" if pad==50 else "D38")
    # Respeita mesas, alma, projeção de filetes, limites exatos das arruelas e 4 furos.
    w=4;nrad=2
    def seg(a,b,m):return list(np.linspace(a,b,int(m)+1).round(8))
    a=min(g.s,alma)
    if g.referencia and tipo in (None,'D32','D38','D44') and leg in MESAS and alma in ALMAS:
        # Malha reproduzida pela campanha inicial.
        xs,ys=grade(level,leg,seg,mirror,alma)
        if pad==50.:
            xs=mirror(np.r_[xs[(xs>=0)&(xs<90)],np.linspace(90.,190.,5),197.5,205.])
            ys=mirror(np.r_[ys[(ys>=0)&(ys<160)],np.linspace(160.,260.,5),267.5,275.])
        elif pad!=25.:
            xs=mirror(np.r_[xs[(xs>=0)&((xs<120.-pad)|(xs>120.+pad))],np.linspace(120.-pad,120.+pad,5)])
            ys=mirror(np.r_[ys[(ys>=0)&((ys<185.-pad)|(ys>185.+pad))],np.linspace(185.-pad,185.+pad,5)])
    else:
        xs,ys=grade_perfil(g,level,leg,a,pad,seg,mirror,estender_alma=alma>g.s)
    ax,ay=g.ax,g.ay
    points={};c=[];rings=[];pads=[]
    def point(x,y):
        p=(round(x,8),round(y,8))
        if p not in points:points[p]=len(points)
        return points[p]
    for x,u in zip(xs,xs[1:]):
        for y,v in zip(ys,ys[1:]):
            if ax-pad<abs((x+u)/2)<ax+pad and ay-pad<abs((y+v)/2)<ay+pad:continue
            if g.r and g.xw<abs((x+u)/2)<g.xw+g.s and g.yi-g.s<abs((y+v)/2)<g.yi:continue
            c.append([point(x,y),point(u,y),point(u,v),point(x,v)])
    if 0<g.r<g.s:
        # Ajustar só a grade regular. O patch já contém as tangências reais.
        grade_xy=np.asarray(list(points))
        tangencias(grade_xy,g,leg,a,configs[level][4])
        points={tuple(a):j for j,a in enumerate(grade_xy)}
        assert len(points)==len(grade_xy)
    fillets=concordancias(point,c,leg,level,a,g)
    for a in np.asarray(g.hastes):
        ids=[];sets=[]
        for j in range(nrad+1):
            row=[]
            for i in range(4*w):
                f=i/w
                p=np.array([1.,-1+2*(f%1)])
                for _ in range(i//w):p=np.array([-p[1],p[0]])
                r=(f-.5)*np.pi/2
                xy=a+rad*np.array([np.cos(r),np.sin(r)])*(1-j/nrad)+pad*p*j/nrad
                row.append(point(*xy))
            if not j:rings.append(row)
            if j:
                for i in range(len(row)):
                    sets.append(len(c));c.append([ids[i-1],row[i-1],row[i],ids[i]])
            ids=row
        pads.append(sets)
    xy=np.array(list(points));c=np.array(c,dtype=int)
    ajustar_pernas(xy,g,leg,alma)
    # Partição de áreas nas faces pela quadratura do próprio quadrilátero
    P=xy[c];dn2=DNS[:4,:4,:2]*2/(1+1/np.sqrt(3))
    j=np.linalg.det(dn2.transpose(0,2,1)@P[:,None])
    assert j.min()>1e-7
    area=j@(NS[:4,:4]*2/(1+1/np.sqrt(3)))
    assert np.isclose(area.sum(),g.B*g.L-4*.5*(4*w)*rad**2*np.sin(2*np.pi/(4*w)))
    return xy,c,np.array(rings),np.array(pads),area,fillets
def mesh(caso,level,tfix,leg=6.,H=None,pad=25.,rad=11.,alma=6.,solda='filetes',perfil=None,tipo=None):
    geo=g=geometria(perfil,tipo or ('D44' if pad==50 else 'D38'))
    if H is None:H=g.H
    if perfil is not None:perfil=g.perfil
    ponta=round(g.xf-configs[level][2],8)
    t,N,M,vx,vy={'C1':(19,600,0,0,0),'T1':(19,-160,0,0,0),'B':(25,-100,15,12,-16)}[caso]
    if solda not in ('filetes','mista','total'):
        raise ValueError("Detalhe de solda desconhecido.")
    if solda!='filetes' and configs[level][2]!=0:
        raise ValueError("O recuo nas pontas das mesas é exclusivo da variante com filetes.")
    if solda!='filetes':
        esp=max(g.tf,g.tw) if solda=='total' else g.tf
        if tfix<esp:
            raise ValueError(f"Neste modelo a penetração total exige chapa de base de pelo menos {esp:g} mm para a espessura fundida.")
    # As dimensões inativas são irrelevantes à solução. Patamares geométricos
    # de 10 e 6 mm só definem a grade, sem criar nenhum filete fictício.
    t=tfix;weld='tri' if solda!='total' else 'pt'
    if solda!='filetes':leg=10.
    if solda=='total':alma=6.
    if min(leg,alma)<.1 or not all(math.isfinite(v) and abs(v-round(v,2))<=1.e-8 for v in (leg,alma)):
        raise ValueError("As pernas da malha devem ter no mínimo 0,1 mm e até duas casas decimais.")
    leg,alma=round(leg,2),round(alma,2)
    validar_espaco(solda,leg,alma,g,pad)
    m=M*1.e6/np.sqrt(2);N=N*1000.;vx*=1000;vy*=1000
    n=6
    xy,c,ring,pads,area,fillets=planta(level,leg,pad,rad,alma,geo,tipo)
    nodes=[];cells=[];nc=len(c);nn=len(xy)
    for i,z in enumerate(np.linspace(-t/2,t/2,n+1)):
        nodes.append(np.c_[xy,np.full(nn,z)])
        if i:cells.append(np.c_[c+nn*(i-1),c+nn*i])
    x,y=np.abs(xy[c].mean(1).T)
    W=((x<g.xw)&(y<g.yi))|((x<g.xf)&(y>g.yi)&(y<g.ye))
    lip=((x<g.xf)&(y>g.ye)&(y<g.ye+leg))|((x>g.xw)&(x<g.xf)&(y>g.yi-leg)&(y<g.yi))|((x>g.xw)&(x<g.xw+alma)&(y<g.yi-leg))
    reta=g.tw*(g.d-2*g.tf)+2*g.bf*g.tf
    np.testing.assert_allclose(area[W].sum(),reta,rtol=1.e-10,atol=1.e-6)
    W[fillets]=True
    nar=configs[level][3]
    expected=reta+4*g.r**2*(1.-nar*.5*np.sin(np.pi/(2*nar)))
    np.testing.assert_allclose(area[W].sum(),expected,rtol=1.e-10,atol=1.e-5)
    # Controle de conformidade da malha plana. Bordas livres somente no perímetro e nos furos.
    edges=np.sort(np.vstack([c[:,[i,(i+1)%4]] for i in range(4)]),axis=1)
    unique,counts=np.unique(edges,axis=0,return_counts=True)
    free=xy[unique[counts==1]]
    assert counts.max()==2 and len(free)==2*(len(np.unique(xy[xy[:,0]==xy[:,0].max(),1]))+len(np.unique(xy[xy[:,1]==xy[:,1].max(),0]))-2)+64

    k=configs[level][4]
    # Os níveis iniciais cobrem a perna exata. Evitar camadas coincidentes
    # em 10, 16, ... mm e encerrar a transição acima de ambas as pernas.
    superiores=[10,16,24,36,52,74,102,138,182,238,306,386,480,585,700,825,950,1075,1200]
    z0=list(np.linspace(0,alma,2*k+1))+[v for v in superiores if v>=alma+.25]
    transicao=max(16.,max(alma,leg)+4.)
    # Estende o trecho de pilar sem perder a malha local da junta. A altura de
    # aplicação muda apenas o transporte dos momentos, referidos à placa.
    passo=130.
    while H-z0[-1]>1.5*passo:
        z0.append(z0[-1]+passo)
        passo*=1.2
    zz=np.r_[[z for z in z0 if z>0 and z<H-1e-3],H]
    if zz[-1]-zz[-2]<15:zz=np.delete(zz,-2)
    # O corte global exige uma camada plana de todo o perfil, acima das soldas.
    livres = zz[:-1][zz[:-1] >= transicao]
    if not len(livres):
        raise ValueError("Falta uma camada de perfil para o corte após a solda.")
    corte_z=float(livres[0])
    prev=np.arange(nn)+n*nn;cnt=(n+1)*nn
    # A região com penetração total (PT) usa a mesma face nos dois sólidos.
    # A extensão soldada não inclui as concordâncias de laminação, nem 1 mm
    # junto à tangência da alma. No restante os nós são separados.
    pt={}
    if solda!='filetes':
        sy=xy[c,1].mean(1)
        pt={'Mesa S':np.flatnonzero(W & (sy < -g.yi)),
            'Mesa N':np.flatnonzero(W & (sy > g.yi))}
        if solda=='total':
            pt['Alma']=np.flatnonzero(W & (x < g.xw) & (y < g.ya))
        for chave, idx in pt.items():
            alvo=2*g.ya*g.tw if chave=='Alma' else g.bf*g.tf
            assert abs(area[idx].sum()-alvo)<1.e-6
    pt_nodes=np.unique(c[np.concatenate(list(pt.values()))]) if pt else np.empty(0,int)
    # Nós das raízes dos filetes serão desdobrados depois em junta.cortar.

    interface=[]
    if weld:
        x0,y0=abs(xy.T)
        root=(x0==g.xw)&(y0<=g.ya)&(solda!='total')
        if solda=='filetes':
            root|=((y0==g.yi)&(x0>=g.xi)&(x0<=ponta))|((y0==g.ye)&(x0<=ponta))
        assert not root[pt_nodes].any()
        root[pt_nodes]=True
        wa=np.bincount(c[W].ravel(),area[W].ravel(),minlength=nn)
        duplicate=np.flatnonzero((wa>0)&~root)
        nodes.append(np.c_[xy[duplicate],np.full(len(duplicate),t/2)])
        for jj in duplicate:
            interface.append((int(prev[jj]),cnt,wa[jj]));prev[jj]=cnt;cnt+=1
    for j,z in enumerate(zz):
        group=W
        sel=c[group]; ids=np.unique(sel);cur=np.full(nn,-1,int)
        cur[ids]=np.arange(len(ids))+cnt;cnt+=len(ids)
        assert np.all(prev[sel]>=0)
        cells.append(np.c_[prev[sel],cur[sel]])
        # A perna da alma é parametrizada. Ajuste de níveis nas mesas com transição suave.
        local=np.clip((abs(xy[ids,1])-g.ya)/(g.s+1.),0,1)
        offset=(leg-alma)*local*(z/alma if z<=alma else max(0,(transicao-z)/(transicao-alma)))
        nodes.append(np.c_[xy[ids],t/2+z+offset])
        prev=cur
    top=cur[c[W]]
    efile=sum(len(block) for block in cells)
    trechos=[];sup=np.empty(0,bool);gargantas=[]
    if solda!='total':
        sup=[]
        # Três quadriláteros no triângulo de pernas iguais. Refinamento isoparamétrico k por k.
        pre=np.vstack(nodes)
        reg={tuple(a.round(7)):j for j,a in enumerate(pre) if a[2]>=t/2}
        assert len(reg)==len(pre)-n*nn-len(interface)
        add=[];fcell=[]
        def node(v):
            a=tuple(v.round(7))
            if a not in reg:
                assert v[2]>t/2+1.e-6
                reg[a]=cnt+len(add);add.append(v)
            return reg[a]
        def make(nome,pos,ax,di,start,end,d):
            direction=np.eye(3)[ax]*di
            tangent=np.eye(3)[1-ax]
            lines=np.unique(xy[xy[:,ax]==pos,1-ax]);lines=lines[(lines>=start)&(lines<=end)]
            assert lines[0]==start and lines[-1]==end
            if np.linalg.det([direction,[0,0,1],tangent])<0:lines=lines[::-1]
            def posicao(l,r,z):return tangent*l+np.eye(3)[ax]*pos+direction*r+[0,0,t/2+z]
            # Dois meios filetes triangulares, três quadriláteros em cada, plano da garganta r=z.
            for alto in (False,True):
                for cd in ([(0,0),(3,0),(3,1),(1.5,1.5)],[(3,0),(6,0),(4.5,1.5),(3,1)],[(3,1),(4.5,1.5),(3,3),(1.5,1.5)]):
                    vv=np.array(cd)*d/6.
                    if alto:vv=vv[[0,3,2,1],::-1]
                    def local(i,j):
                        a,b=i/k,j/k
                        return np.array([(1-a)*(1-b),a*(1-b),a*b,(1-a)*b])@vv
                    for i in range(k):
                        for j in range(k):
                            corners=[local(i+u,j+v) for u,v in [(0,0),(1,0),(1,1),(0,1)]]
                            prevface=None
                            for l in lines:
                                face=[]
                                for r,z in corners:
                                    no=node(posicao(l,r,z))
                                    if z==0:assert n*nn<=no<(n+1)*nn
                                    if r==0 and z>0:assert (n+1)*nn<=no<cnt
                                    face.append(no)
                                if prevface is not None:
                                    fcell.append(prevface+face);sup.append(alto)
                                prevface=face
            trechos.append((nome,d))
            throat=np.array([[reg[tuple(posicao(l,r,r).round(7))] for r in np.linspace(0,d/2,2*k+1)] for l in sorted(lines)])
            gargantas.append(throat)
        for side in (-1,1):
            lab='S' if side<0 else 'N'
            if solda=='filetes':
                make('Ext'+lab,g.ye*side,1,side,-ponta,ponta,leg)
                make('Int'+lab+'D',g.yi*side,1,-side,g.xi,ponta,leg)
                make('Int'+lab+'E',g.yi*side,1,-side,-ponta,-g.xi,leg)
            make('Alma'+('D' if side>0 else 'E'),g.xw*side,0,side,-g.ya,g.ya,alma)
        sup=np.array(sup)
        nodes.append(np.array(add));cnt+=len(add);cells.append(np.array(fcell))
        v=np.linalg.det(DNS.transpose(0,2,1)@np.vstack(nodes)[np.array(fcell)][:,None])
        assert v.min()>0 and abs(v.sum()-((4*ponta+4*(ponta-g.xi))*leg*leg/2*(solda=='filetes')+g.ya*4*alma**2/2))<.00001
    weights=np.bincount(top.ravel(),area[W].ravel(),minlength=cnt)
    xyz=np.vstack(nodes+[np.c_[np.asarray(g.hastes),np.zeros(4)]])
    hexes=np.vstack(cells)
    assert len(xyz)==cnt+4 and np.all(np.unique(hexes)==np.arange(cnt))
    load=np.zeros_like(xyz)
    # Esforços referidos ao centro da espessura. Momentos físicos −Mx,−My.
    x,y=xyz[:cnt,:2].T
    z=H+t/2
    load[:cnt,0]=vx*weights/weights.sum()
    load[:cnt,1]=vy*weights/weights.sum()
    load[:cnt,2]=weights*(-N/weights.sum()+(-m+z*vy)*y/(weights@y**2)+(m+z*vx)*x/(weights@x**2))
    applied=np.r_[load.sum(0),np.cross(xyz,load).sum(0)]
    assert np.allclose(applied,[vx,vy,-N,-m,-m,0],atol=1.e-6)
    if solda!='filetes':leg=0.
    if solda=='total':alma=0.
    return Obj(**{s: v for s,v in locals().items() if s in ('caso','level','H','weld','xyz','hexes','load','applied','c','xy','ring','pads','area','t','n','nc','nn','cnt','W','lip','interface','efile','sup','trechos','gargantas','leg','alma','solda','pt','pt_nodes','weights','geo','perfil','corte_z')})
def dofs(h):return (3*h[:,:,None]+np.arange(3)).reshape(len(h),24)
def assemble(q,enh=True,escala=1.):
    h=q.hexes
    ed=dofs(h)
    # Agrupar hexaedros geometricamente iguais, sem arredondar a matriz de rigidez.
    X=q.xyz[h]; v=(X-X[:,0:1]).reshape(len(h),24)
    _,ids,ix=np.unique(v.round(8),axis=0,return_index=True,return_inverse=True)
    k,B,vol,_=element(X[ids],configs[q.level][5])
    q.idx=ix;q.vol=vol;q.ed=ed;del B
    sz=q.load.size
    K=sp.csr_matrix((sz,sz))
    for i in range(0,len(h),4000):
        I=ed[i:i+4000]
        k1=k[ix[i:i+4000]]
        if escala!=1:
            k1[np.arange(i,i+len(I))>=q.n*q.nc]*=escala
        K+=sp.coo_matrix((k1.ravel(),(np.repeat(I,24,axis=1).ravel(),np.tile(I,(1,24)).ravel())),shape=(sz,sz)).tocsr()
    q.K=(K+K.T)*.5
    return q
def triangular_spd(K,idx):
    # A matriz original e os índices COO temporários podem ser liberados antes
    # da fatoração. Mesmo triângulo inferior e mesma ordem de graus de liberdade.
    if not idx.all():
        K=K[idx][:,idx]
    co=sp.tril(K,format='coo')
    return spmatrix(co.data,co.row.astype('int64'),co.col.astype('int64'),size=co.shape)


def solveSPD(A0,b):
    # Em Linux com glibc, devolver à máquina as páginas livres da montagem.
    # A correção da solução não depende da disponibilidade de malloc_trim.
    if os.name=='posix':
        import ctypes
        try:
            liberar=ctypes.CDLL(None).malloc_trim
        except (OSError,AttributeError):
            pass
        else:
            liberar(0)
    v=matrix(np.ascontiguousarray(b));cholmod.linsolve(A0,v)
    return np.array(v).reshape(b.shape)
def connect(q,kscale=1.,le=None,braco=None,head='livre',ops=False):
    As=q.par.At;pad=q.par.pad;ta=q.par.ta
    t=q.t;Le=t+208 if le is None else le
    c=t*np.sqrt(250/(3*24))
    b,l=q.geo.B,q.geo.L
    kc=kscale*30000*(1+1/(1600/b+.3))/(1.85*np.sqrt(4*b*c+2*c*(l-c)))
    # Haste de área efetiva At. Flexibilidade lateral de viga Timoshenko com balanço braco.
    I=As**2/(4*np.pi);l=t/2 if braco is None else braco
    ka=E*As/Le;kv=1./(l**3/(3*E*I)+l/(.9*G*As))
    n=q.nn;size=q.load.size
    free=(head=='livre') and not ops
    if free:
        q.K=sp.block_diag((q.K,sp.csr_matrix((8,8))),format='csr')
        size+=8
    q.f=np.pad(q.load.ravel(),(0,size-q.load.size))
    ks=[]; rows=[];cols=[];vals=[];ground=[];links=[]
    def add(k,p):
        rows.extend([len(ks)]*len(p));cols.extend(p.keys());vals.extend(p.values());ks.append(k)
    area=np.bincount(q.c.ravel(),q.area.ravel(),minlength=n)
    for i,s in enumerate(area):add(kc*s,{3*i+2:-1.})
    ng=len(ks); hw=[];rings=[]
    for a in range(4):
        j=q.cnt+a
        sub=q.pads[a]
        ws=np.bincount(q.c[sub].ravel(),q.area[sub].ravel(),minlength=n)
        start=len(ks)
        ids=np.flatnonzero(ws)
        if head=='media':
            p={3*(i+n*q.n)+2:ws[i]/ws.sum() for i in ids};p[3*j+2]=-1.
            add(E*ws.sum()/10,p)
        else:
            for i in ids:
                p={3*(i+n*q.n)+2:1.,3*j+2:-1.}
                if free:
                    for ax,r in enumerate((q.xy[i]-q.xyz[q.cnt+a,:2])/pad):p[size-8+2*a+ax]=-r
                add(ws[i]*E/(ta+t/2),p)
                if ops:links.append((i+n*q.n,j,2,ks[-1]))
        hw.append(slice(start,len(ks)))
    nw=len(ks)
    # Furo geométrico real. A folga radial inicial é suprimida só para o vínculo.
    for a in range(4):
        j=q.cnt+a;start=len(ks)
        for i in q.ring[a]:
            normal=(q.xy[i]-q.xyz[q.cnt+a,:2])/q.par.rad
            if ops and np.min(abs(normal))>1.e-6:continue
            p={}
            for b,e in enumerate(normal):
                if abs(e)>1e-10:p[3*j+b]=e;p[3*(i+n*(q.n//2))+b]=-e
            add(2*np.pi*q.par.rad*t/len(q.ring[a])*E/q.par.db,p)
            if ops:links.append((i+n*(q.n//2),j,int(abs(normal[1])>.5),ks[-1]))
        rings.append(slice(start,len(ks)))
        ground.extend([(j,0,kv),(j,1,kv),(j,2,ka)])
    for a,b,w in q.interface:
        add((2.e6 if q.weld=='rij' else 2.e5)*w,{3*a+2:1.,3*b+2:-1.})
    springs=sp.csr_matrix((vals,(rows,cols)),shape=(len(ks),size))
    diag=np.zeros(size)
    for i,d,k in ground:diag[3*i+d]=k
    # Pequena rigidez de regularização do giro da arruela solta em perda de contato.
    if free:diag[-8:]=ka*1.e-7
    q.K=q.K+sp.diags(diag)
    q.transfer=None
    q.C=springs;q.ks=np.array(ks);q.area0=area
    q.g=Obj(**{s:v for s,v in locals().items() if s in ('ground','links','ng','nw','hw','rings','kc','ka','kv','Le','l','ops','head','free','diag')})
    return q
