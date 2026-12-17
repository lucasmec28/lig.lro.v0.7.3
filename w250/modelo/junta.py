"""R27. Continuidade na penetração total e junta elástica na garganta dos filetes. Modelo estático em N e mm."""
import os
for _k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):os.environ[_k]='1'
from solidos import *
from simetria import simetria,meia
from numpy.linalg import norm
from scipy.spatial import cKDTree
tau=0.6*485/1.35
def detalhes(tipo,t,hef=400.,ancora_curta=False):
    # UNC. Referências de rosca Portland Bolt e área de apoio heavy hex DG1 tabela 4-2.
    db,At,Ar,Abr,ta,gr,pad,rad={
        'D32':(31.75,.969,.890,2.24,9.5,60.,37.5,25.),
        'D38':(38.10,1.405,1.294,3.12,12.5,60.,37.5,25.),
        'D44':(44.45,1.90,1.74,4.14,12.5,70.,50.,30.)}[tipo]
    return Obj(db=db,pad=pad,rad=rad,ta=ta,At=At*645.16,Ar=Ar*645.16,Abr=Abr*645.16,
        gr=gr,hef=hef,soldada=False,fy=379.,fu=517.,arm=t/2+gr+db/2,
        Le=t+ta+gr+(min(hef,180.) if ancora_curta else hef))
def cortar(q):
    """Duplicar superfície média inclinada, incluindo a raiz, sem união paralela."""
    w=[];a=[];k=[];ords=[]
    for (tag,d),h in zip(q.trechos,q.gargantas):
        X=q.xyz[h]
        L=norm(np.diff(X[:,0],axis=0),axis=1)
        B=norm(np.diff(X[0],axis=0),axis=1)
        assert abs(B.sum()-d/np.sqrt(2))<1e-6
        def trib(x):return .5*(np.r_[x,0]+np.r_[0,x])
        A=trib(L)[:,None]*trib(B)[None,:]
        assert abs(A.sum()-L.sum()*B.sum())<1e-6
        ords.append(slice(len(a),len(a)+h.size))
        w.extend(h.ravel());a.extend(A.ravel());k.extend([B.sum()]*h.size)
    lo=np.array(w,int);up=np.arange(q.cnt,q.cnt+len(w),dtype=int)
    assert len(set(lo))==len(lo)
    q.xyz=np.vstack([q.xyz[:-4],q.xyz[lo],q.xyz[-4:]])
    q.load=np.vstack([q.load[:-4],np.zeros((len(w),3)),q.load[-4:]])
    q.cnt+=len(w)
    n=q.nc*q.n
    alto=np.r_[np.zeros(n,bool),np.ones(q.efile-n,bool),q.sup]
    ids=np.arange(len(q.xyz))
    ids[lo]=up
    q.hexes[alto]=ids[q.hexes[alto]]
    # Este é o único caminho rígido em paralelo aos filetes.
    comuns=np.intersect1d(q.hexes[alto],q.hexes[~alto])
    assert np.array_equal(comuns,q.n*q.nn+q.pt_nodes)
    q.lo=lo;q.up=up;q.aw=np.array(k);q.areas=np.array(a);q.ords=ords
def montar(c,t,d,i,tipo,ct,acoes=None,hef=400.,ancora_curta=False,alma=6.,solda='filetes',perfil=None):
    p=detalhes(tipo,t,hef,ancora_curta)
    q=mesh(c,i,t,d,pad=p.pad,rad=p.rad,alma=alma,solda=solda,perfil=perfil)
    q.par=p;q.tipo=tipo
    if acoes is not None:
        N,Mx,My,Vx,Vy=acoes
        w=q.weights
        x,y=q.xyz[:q.cnt,:2].T
        z=q.H+q.t/2
        q.load[:q.cnt,0]=1000*Vx*w/w.sum()
        q.load[:q.cnt,1]=1000*Vy*w/w.sum()
        q.load[:q.cnt,2]=w*(-1000*N/w.sum()+(z*Vy*1e3-Mx*1e6)*y/(w@(y*y))+(z*Vx*1e3+My*1e6)*x/(w@(x*x)))
        q.applied=np.r_[q.load.sum(axis=0),np.cross(q.xyz,q.load).sum(axis=0)]
        np.testing.assert_allclose(q.applied,[Vx*1.e3,Vy*1.e3,-N*1.e3,-Mx*1.e6,-My*1.e6,0.],atol=1.e-5)
    cortar(q);assemble(q);connect(q,braco=p.arm,le=p.Le)
    if q.interface and not ct:q.ks[-len(q.interface):]=0.
    q.ct=ct
    row=np.arange(3*len(q.lo))
    def indices(u):return (u[:,None]*3+np.arange(3)).ravel()
    q.D=sp.csr_matrix((np.r_[np.ones(len(row)),-np.ones(len(row))],(np.r_[row,row],np.r_[indices(q.up),indices(q.lo)])),shape=(len(row),len(q.f)))
    return q

def resolver(q,escala=1.,inicio=None,log=False,k=None):
    # k em N/mm³, apoio unilateral com pesos tributários. None reproduz o apoio rígido.
    if k is not None and not (np.isfinite(k) and k > 0):
        raise ValueError('A rigidez por unidade de área deve ser finita e positiva.')
    n=q.nn;base=3*np.arange(n)+2
    T=simetria(q) if q.caso!='B' else sp.eye(len(q.f),format='csr')
    if hasattr(q,'espelho'): T=meia(q,q.espelho)
    if hasattr(q, "caminho"):
        from caminho29 import vinculos, conferir
        fixos=vinculos(q)
        # Pinos de referência sem participação no equilíbrio horizontal.
        livres=np.ones(T.shape[1],bool)
        livres[T[fixos].indices]=False
        T=T[:,livres]
    K=(T.T@(q.K@T)).tocsr();D=(q.D@T).tocsr();C=(q.C[n:]@T).tocsr()
    F=T.T@q.f;kk=q.ks[n:]
    area=q.areas;g=escala*G/q.aw
    a=np.full(n,q.caso!='T1',bool);b=np.ones(len(kk),bool)
    if inicio is not None and len(inicio)>=q.g.nw+sum(k.stop-k.start for k in q.g.rings):
        # As superfícies não soldadas podem mudar de tamanho entre variantes.
        # Só a hipótese inicial de contato da base, arruelas e furos é transferida.
        a=inicio[:n].copy()
        memoria=len(kk) if len(inicio)==len(q.ks) else len(kk)-len(q.interface)
        b[:memoria]=inicio[n:n+memoria]
    if q.caso!='B':
        # Uma estimativa inicial vinda de outra malha pode perder a simetria.
        _,ind=np.unique(np.abs(q.xy).round(7),axis=0,return_inverse=True)
        a=np.bincount(ind,weights=a)[ind]>0
    if hasattr(q,'espelho'):
        _,ind=np.unique(T[base].indices,return_inverse=True)
        a=np.bincount(ind,weights=a)[ind]>0
    Kel=K+D.T@sp.diags(np.repeat(area*g,3))@D if len(area) else K
    del K
    if k is not None:
        assert np.all(q.area0>0.)
        Gbase=q.C[:n]@T
        ks=k*q.area0
    u=np.zeros_like(F)
    for it in range(1,65):
        ini=time.time()
        Ht=Kel+C.T@sp.diags(kk*b)@C
        f=F
        idx=np.ones(len(F),bool)
        if k is None:
            idx[T[base[a]].indices]=False
        else:
            Ht=Ht+Gbase.T@sp.diags(ks*a)@Gbase
        v=np.zeros_like(F)
        inferior=triangular_spd(Ht,idx)
        del Ht
        v[idx]=solveSPD(inferior,f[idx])
        del inferior
        # Apoio deformável. Em iterações prolongadas, limitar o passo se a
        # tentativa ultrapassa o mínimo de energia ao abrir/fechar contatos.
        # O apoio rígido usa restrições exatas e segue o algoritmo original.
        if k is not None and it > 8:
            from passo_contato import passo
            alfa=passo(u,v,Kel,F,((C,kk),(Gbase,ks)))
            if log:print("passo",alfa,flush=True)
            if alfa<1.:
                v=u+alfa*(v-u)
        u=v
        d=T@u;gap=q.C[n:]@d;uz=d[base]
        jump=(q.D@d).reshape(-1,3)
        tr=jump*g[:,None];r=norm(tr,axis=1)
        ft=area[:,None]*tr
        fcon=kk*np.maximum(gap,0)
        eq=q.K@d+q.D.T@ft.ravel()+q.C[n:].T@fcon-q.f
        if k is None:
            P=np.where(a,eq[base],0.)
            an=np.where(a,P>=-1.e-5,uz< -1.e-11)
        else:
            P=ks*np.maximum(-uz,0.)
            an=np.where(abs(ks*uz)>1.e-7,uz<0.,a)
        bn=np.where(abs(kk*gap)>1.e-5,gap>=0.,b)
        res=eq.copy();res[base]-=np.maximum(P,0.)
        err=norm(res)/norm(q.f)
        if log:print(it,round(time.time()-ini,2),'s',np.sum(a!=an),np.sum(b!=bn),np.sum(r>tau),'excedem',round(r.max(initial=0)/tau,3),'res %.2g'%err,flush=True)
        if err<1e-7 and np.array_equal(an,a) and np.array_equal(bn,b):break
        if np.array_equal(an,a) and np.array_equal(bn,b): raise ArithmeticError('Resíduo incompatível com equilíbrio')
        a=an;b=bn
    else:raise ValueError('Sem convergência da junta')
    P=np.maximum(P,0.)
    U=d[:q.load.size].reshape(-1,3)
    R=U[-4:]*[q.g.kv,q.g.kv,q.g.ka]
    if hasattr(q, "caminho"):
        conferir(q,R,P,res,fixos)
    assert np.min(R[:,2])>-1.e-3 and np.min(fcon)>=0
    if k is None:
        assert min(uz)>-1.e-10 and np.max(abs(P*uz))<1e-6
    else:
        np.testing.assert_allclose(P/q.area0,k*np.maximum(-uz,0.),rtol=1.e-9,atol=1.e-9)
        assert np.all(P[uz>=0]==0)
        np.testing.assert_allclose(P,eq[base],rtol=1.e-7,atol=1.e-4)
    assert norm(R.sum(0)-q.applied[:3]-[0,0,P.sum()])<.1
    pres=fcon[len(fcon)-len(q.interface):]
    Fw=ft.sum(0);Mw=np.cross(q.xyz[q.lo],ft).sum(0)
    pt=None
    if q.pt:
        from penetracao import avaliar_penetracao
        pt=avaliar_penetracao(q,U)
        Fw+=np.asarray(pt['F_kN'])*1.e3
        Mw+=np.asarray(pt['M_kNm'])*1.e6
    iw=np.array([j for i,j,a in q.interface],int)
    Mcon=np.cross(q.xyz[iw],np.column_stack((np.zeros((len(iw),2)),pres))).sum(0)
    errF=norm(Fw-[0.,0.,pres.sum()]-q.applied[:3]);errM=norm(Mw-Mcon-q.applied[3:])
    assert errF<.1 and errM<20,(errF,errM)
    return dict(U=U,u=d,R=R,P=P,force=np.r_[P,fcon],active=np.r_[a,b],res=err,it=it,Fs=ft,
        tr=tr,jump=jump,penetracao=pt,
        errF=errF,errM=errM,Cw=pres.sum()/1000,fechamento=gap[len(gap)-len(iw):].max(initial=0.))
