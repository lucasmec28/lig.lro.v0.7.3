"""Redução exata por reflexão nas duas direções, só para ações centradas."""
import numpy as np
import scipy.sparse as sp
def simetria(q):
    assert q.caso in ('T1','C1') and q.g.free
    sign=np.ones_like(q.xyz)
    sign[:,:2]=np.sign(q.xyz[:,:2])
    key=np.abs(q.xyz.round(7));key[:,2]=q.xyz[:,2].round(7)
    # A marca identifica nós coincidentes de lados distintos do contato e centros de haste.
    tag=np.zeros(len(key));tag[[j for i,j,h in q.interface]]=1
    tag[-4:]=2
    tag[q.up]=3
    key,ix,n=np.unique(np.c_[key,tag],axis=0,return_inverse=True,return_counts=True)
    assert np.all(n==np.prod(1+(key[:,:2]>0),axis=1)),(len(n),n.max())
    col=np.r_[(ix[:,None]*3+np.arange(3)).ravel(),3*len(key)+np.arange(8)%2]
    val=np.r_[sign.ravel(),sign[-4:,:2].ravel()]
    row=np.where(val!=0)[0]
    _,ids=np.unique(col[row],return_inverse=True)
    return sp.csr_matrix((val[row],(row,ids)),shape=(len(val),ids.max()+1))

def meia(q,ax):
    """Simetria em uma direção X ou Y. Inclui os giros das quatro arruelas."""
    sign=np.ones_like(q.xyz);sign[:,ax]=np.sign(q.xyz[:,ax])
    xyz=q.xyz.round(7);xyz[:,ax]=np.abs(xyz[:,ax])
    tag=np.zeros(len(xyz));tag[[j for i,j,h in q.interface]]=1
    tag[-4:]=2;tag[q.up]=3
    key,ix,n=np.unique(np.c_[xyz,tag],axis=0,return_inverse=True,return_counts=True)
    assert np.all(n==1+(key[:,ax]>0))
    col=np.r_[(ix[:,None]*3+np.arange(3)).ravel(),(3*len(key)+ix[-4:,None]*2+np.arange(2)).ravel()]
    val=np.r_[sign.ravel(),sign[-4:,:2].ravel()]
    row=np.where(val!=0)[0]
    _,ids=np.unique(col[row],return_inverse=True)
    return sp.csr_matrix((val[row],(row,ids)),shape=(len(val),ids.max()+1))
