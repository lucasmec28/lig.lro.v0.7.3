"""Verificações de engenharia e reprodução da R11. As verificações do aço são referências
para geometria alternativa. O concreto é avaliado separadamente em ancoragem.py."""
from junta import *
from math import sqrt,pi,hypot
def hastes(q,r,fck=25.):
    par=q.par
    R=r['R']
    Ar=par.Ar;Wr=Ar**1.5/(4*sqrt(pi));fy=par.fy
    linhas=[];Tmax=max(R[:,2]);d=par.db
    for j,(x,y,z) in enumerate(R):
        V=hypot(x,y)
        sig=z/Ar+V*par.arm/Wr
        # Limite superior conservador da tensão equivalente na seção da raiz,
        # combinando máximos de cisalhamento e flexão em pontos distintos.
        tau1=4*V/(3*Ar);vm=sqrt(sig**2+3*tau1**2)
        vlim=max(0.,(fy/1.10-z/Ar)*Wr/par.arm)
        h=dict(haste=j+1,x_mm=q.xyz[-4+j,0],y_mm=q.xyz[-4+j,1],T_kN=z/1e3,Vx_kN=x/1e3,Vy_kN=y/1e3,V_kN=V/1e3,
               sig_MPa=sig,vm_sup_MPa=vm,raiz_mm2=Ar,W_mm3=Wr,braco_mm=par.arm,fy_MPa=fy,
               Ufy=sig/fy,Uel=vm*1.1/fy,Vlim_normal_kN=vlim/1e3)
        Ab=pi*d*d/4;ft=.75*Ab*par.fu/1.35;fv=.45*Ab*par.fu/1.35
        # Triagem por contato no furo, comprimentos livres aos bordos em X e Y.
        lf=q.geo.borda-par.rad
        contato=min(1.2*lf,2.4*d)*q.t*400/1.35
        h.update(Ab_mm2=Ab,FtRd_kN=ft/1e3,FvRd_kN=fv/1e3,interacao=(z/ft)**2+(V/fv)**2,
                FcRd_kN=contato/1e3,Ufuro=V/contato,folga_radial_placa=par.rad-d/2)
        if getattr(q, "caminho", None) == "soldada":
            # O corte vai à arruela. O pós-processador verifica seu próprio furo.
            h.update(Ufuro=None,FcRd_kN=None,contato_em="arruela")
        linhas.append(h)
    return linhas
def cortessolda(q,r):
    v=[];pontos=[]
    for (nome,d),ids,sl in zip(q.trechos,q.gargantas,q.ords):
        X=q.xyz[ids];le=norm(np.diff(X[:,0],axis=0),axis=1)
        s=np.r_[0,np.cumsum(le)];trib=.5*(np.r_[le,0]+np.r_[0,le])
        L=s[-1];aw=d/sqrt(2);F=r['Fs'][sl].reshape(*ids.shape,3)
        a=q.areas[sl].reshape(ids.shape);assert abs(a.sum()-L*aw)<1e-6
        orig=(X[0,0]+X[-1,-1])/2
        fr=F.sum((0,1));mr=np.cross(X-orig,F).sum((0,1))
        qn=F.sum(1)/trib[:,None]
        tr=norm(r['tr'][sl],axis=1).reshape(ids.shape)
        reg=tr>tau
        U=norm(qn,axis=1)/(tau*aw)
        lin=np.argmax(U)
        v.append(dict(cordao=nome,compr_mm=L,perna=d,garganta=aw,nos=len(tr.ravel()),acima_ref=reg.sum(),
            A_acima_pct=100*a[reg].sum()/a.sum(),salto_mm=norm(r['jump'][sl],axis=1).max(),
            pos_mm=s[lin],x_mm=X[lin,0,0],y_mm=X[lin,0,1],qrd_kN_mm=aw*tau/1000,Uq=max(U),
            Utracao=tr.max()/tau,**dict(zip(('Fx_kN','Fy_kN','Fz_kN'),fr/1e3)),
            **dict(zip(('Mx_kNmm','My_kNmm','Mz_kNmm'),mr/1e3))))
        for m,b in enumerate(s):
            pontos.append(dict(cordao=nome,s=b,x=X[m,0,0],y=X[m,0,1],Ltrib=trib[m],qx=qn[m,0]/1e3,
             qy=qn[m,1]/1e3,qz=qn[m,2]/1e3,Uq=U[m],Umax=tr[m].max()/tau))
    return v,pontos

def avaliar(q,r,escala=1.,fck=25.):
    c,x=cortessolda(q,r);h=hastes(q,r,fck)
    def val(tag,lista):return max((v[tag] for v in lista),default=None)
    e=max(c,key=lambda u:u['Uq'],default=None)
    T=val('T_kN',h)
    r8=None
    if q.caso=='T1' and q.solda=='filetes' and not configs[q.level][2]:
        r8=T/(.9*50*q.leg/sqrt(2)/25.4*(q.t/25.4)**1.5*4.448221615)
    p=q.par
    info=dict(caso=q.caso,t=q.t,d=q.leg,alma=q.alma,solda=q.solda,malha=label(q.level),recuo=configs[q.level][2],
      tipo=q.tipo,diametro=p.db,area_efetiva=p.At,braco=p.arm,arruela=2*p.pad,ta=p.ta,furo=2*p.rad,Le=p.Le,ct=q.ct,
      escala=escala,N=-q.applied[2]/1e3,Mx=-q.applied[3]/1e6,My=-q.applied[4]/1e6,Vx=q.applied[0]/1e3,Vy=q.applied[1]/1e3,
      Tmax=T,Vmax=val('V_kN',h),Ufy=val('Ufy',h),Uel=val('Uel',h),Utv=val('interacao',h),area_apoio=p.Abr,hef=p.hef,graute=p.gr,
      C=r['P'].sum()/1e3,Cw=float(r['Cw']),fechamento=float(r['fechamento']),
      max_salto=val('salto_mm',c),qsd=e and e['Uq']*e['qrd_kN_mm'],qrd=e and e['qrd_kN_mm'],s_pico=e and e['pos_mm'],cordao=e and e['cordao'],Utr=val('Utracao',c),Uq=val('Uq',c),
      n_acima=sum(a['acima_ref'] for a in c),
      n_pts=len(q.areas),n_est=len(x),DG10=r8,errF=float(r['errF']),errM=float(r['errM']),
      residuo=float(r['res']),iteracoes=int(r['it']),automatico=False)
    if q.perfil is not None:
        info["perfil"]=q.perfil
    if hasattr(q, "caminho"):
        info.update(caminho=q.caminho,z_corte_mm=q.z_corte_mm,controle_corte=q.controle29)
    # Reavaliar a lei e verificar o caminho das ações em TODOS os resultados.
    jump=r['U'][q.up]-r['U'][q.lo]
    Gk=escala*G/q.aw
    Ft=jump*Gk[:,None]
    np.testing.assert_allclose(r['Fs'],q.areas[:,None]*Ft,atol=1.e-6,rtol=1.e-8)
    pt=r.get('penetracao')
    Fsolda=r['Fs'].sum(0)
    if pt:
        Fsolda+=1.e3*np.asarray(pt['F_kN'])
    assert norm(Fsolda-[0,0,info['Cw']*1e3]-q.applied[:3])<.1
    assert norm(r['R'].sum(0)-[0,0,info['C']*1e3]-q.applied[:3])<.1
    assert info['errM']<20 and info['residuo']<1.e-7 and info['errF']<.1
    return dict(resumo=info,hastes=h,cordoes=c,estacoes=x,penetracao=pt)
def serial(x):
    if isinstance(x,np.generic):return x.item()
    if isinstance(x,np.ndarray):return x.tolist()
    raise ValueError(type(x))
