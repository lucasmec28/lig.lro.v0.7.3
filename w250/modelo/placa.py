"""R11. Integração de tensões reais ao longo da espessura da placa e traçado de índices.
Não substitui a avaliação de mecanismos plásticos, de esmagamento ou do concreto."""
from junta import *
def leitura_placa(q,out,vm_por_elemento=None):
    all_=[]
    for i in range(0,q.nc,100):
        ids=np.arange(i,min(i+100,q.nc))
        ind=q.hexes[(ids[:,None]+np.arange(q.n)*q.nc).ravel()]
        X=q.xyz[ind]
        _,B,det,_=element(X,configs[q.level][5])
        u=out['U'][ind].reshape(-1,24)
        # Esforços em pontos de Gauss com as mesmas coordenadas em planta.
        P=(NS@X).reshape(len(ids),q.n*2,4,3)
        assert np.max(np.ptp(P[:,:,:,:2],axis=1))<1e-7
        S=((D@B)@u[:,None,:,None]).reshape(len(ids),q.n*2,4,6)
        W=det.reshape(len(ids),q.n*2,4)
        W=W/W.sum(1)[:,None,:];Z=P[:,:,:,2]
        assert np.max(abs(np.sum(W*Z,axis=1)))<1e-6
        mem=np.einsum('bzp,bzpk->bpk',W,S)
        f=6./q.t*np.einsum('bzp,bzp,bzpk->bpk',W,Z,S)
        sig=mem[:,:,None,:]+f[:,:,None,:]*np.array([-1,1])[None,None,:,None]
        def v(s):
            x,y,_,a,*b=np.moveaxis(s,-1,0)
            return np.sqrt(x*x+y*y-x*y+3*a*a)
        U=v(sig)/(250/1.1);Um=v(mem)/(250/1.1)
        if vm_por_elemento is not None:
            vm_por_elemento.append(U.max(axis=(1,2)))
        shear=norm(mem[:,:,[4,5]],axis=2)/(.6*250/1.1)
        def dado(u):
            ii,jj=np.unravel_index(u.argmax(),u.shape)
            x,y=P[ii,0,jj,:2]
            return dict(indice=u.max(),x_mm=x,y_mm=y,dist_haste_mm=np.min(norm(q.xyz[-4:,:2]-[x,y],axis=1)))
        dists=norm(P[:,0,:,None,:2]-q.xyz[-4:,:2],axis=-1).min(-1)
        all_.append(dict(VM=dado(U.max(2)),VM_mem=dado(Um),V=dado(shear),
            VM_ate_10mm_do_furo=dado(np.where(dists<q.par.rad+10,U.max(2),0.)),
            VM_no_restante=dado(np.where(dists>=q.par.rad+10,U.max(2),0.))))
    return {k:max((i[k] for i in all_),key=lambda z:z['indice']) for k in all_[0]}
