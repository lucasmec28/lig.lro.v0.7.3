"""Verificação local da base biaxial. Dimensões em mm, esforços em kN.

Para o acervo, as trações e a chapa permanecem os resultados do MEF original.
O corte prescrito é uma triagem estática separada. Uma nova solução com caminho
explícito equilibra a ação no seu plano e usa as mesmas forças na ancoragem.
"""
from math import sqrt, hypot, pi, isfinite
from .caminho29 import repartir
from .geometria import geometria
from . import arruela29, metal29


def _haste(h, x, y, r, braco, arruela, soldada, tmax, fck):
    a, w, fy = h["raiz_mm2"], h["W_mm3"], h["fy_MPa"]
    db = r["diametro"]
    t = max(0., h["T_kN"])
    v = hypot(x, y)
    sig = 1000*(t/a+v*braco/w)
    tau = 4000*v/(3*a)
    vm = hypot(sig, sqrt(3)*tau)
    ab = pi*db**2/4
    ft = .75*ab*517/1350
    fv = .45*ab*517/1350
    u_tv = hypot(t/ft, v/fv)
    # Na solução solta, contato na placa, após acomodação. Para V oblíquo
    # usa-se a menor borda livre ortogonal como limite inferior geométrico.
    g = geometria(r.get("perfil"), r["tipo"])
    lc = min(g.B/2-g.ax, g.L/2-g.ay)-r["furo"]/2
    fc = (arruela["Vrd_N"]/1000 if soldada else min(1.2*lc,2.4*db)*r["t"]*400/1350)
    d = dict(h, Vx_kN=x, Vy_kN=y, V_kN=v, braco_mm=braco, sig_MPa=sig,
             vm_sup_MPa=vm, Ufy=sig/fy, Uel=1.1*vm/fy,
             Vlim_normal_kN=max(0., (fy/1.10-1000*t/a)*w/braco/1000),
             FtRd_kN=ft, FvRd_kN=fv, interacao=u_tv**2, FcRd_kN=fc,
             contato_em="arruela" if soldada else "placa", Ufuro=v/fc)
    d["Utransf"] = max(u_tv, d["Ufuro"])
    if soldada:
        # 6.7.2.5 por analogia. FT,1 tomada como a maior tração simultânea.
        # Impor o corte realmente atribuído a cada haste mesmo que a soma baste.
        alfa = 1.45*(r["t"]+.5*r["ta"])*517*1.10/(db*379*1.35)
        b = 1+alfa**2
        limite = 5*db**2*(.85*fck/1.4)/1000
        radical = b*fv**2-(.533*t)**2
        vs = max(0., (sqrt(max(0., radical))-alfa*.533*tmax)/b)
        vi = fv*sqrt(max(0., 1-(t/ft)**2))
        vr = min(vs, limite, vi)
        # A expressão de utilização equivalente continua definida para VRd=0.
        u_eq = hypot(b*v+alfa*.533*tmax, .533*t)/(sqrt(b)*fv)
        u = v/vr if vr > 0 else None
        d.update(alfa=alfa, Vc_kN=limite, Vs_kN=vs, Vi_kN=vi, VRd_kN=vr,
                 UVrd=u, Ueq=u_eq, Utransf=max(d["Utransf"], u if u is not None else u_eq))
    return d


def aplicar(obj, fck=25., soldada=False, perna=6.):
    """Produz uma cópia por detalhe e rigidez. Mantém os esforços originais rastreáveis."""
    r = dict(obj["resumo"])
    if "r29" in obj:
        raise ValueError("Aplique o detalhe uma única vez, sobre a solução original.")
    if type(soldada) is not bool or not 20 <= fck <= 60 or (soldada and
            (isinstance(perna, bool) or not isfinite(perna) or perna <= 0)):
        raise ValueError("Confira a opção da arruela, o fck e a perna do filete.")
    if r["ct"] or abs(r["Cw"]) > 1.e-9:
        raise ValueError("O detalhe exige transferência integral pelas soldas do perfil.")
    nome = "soldada" if soldada else "solta"
    acoplado = bool(r.get("caminho"))
    z = (r["t"]+r["ta"])/2 if soldada else 0.
    if acoplado and (r["caminho"] != nome or r["z_corte_mm"] != z):
        raise ValueError("Mudou o caminho do corte. Recalcule o MEF para este detalhe.")
    if acoplado:
        controle = r["controle_corte"]
        for tipo,lim in (("erro_F_N",.1), ("erro_M_Nmm",20.), ("reacao_vinculos_N",.01)):
            if not 0 <= controle[tipo] < lim:
                raise ValueError("Equilíbrio do corte no MEF fora da tolerância.")
    hs = obj["hastes"]
    if {h["haste"] for h in hs} != {1,2,3,4} or any(not isfinite(h["T_kN"]) or h["T_kN"] < -1.e-6 for h in hs):
        raise ValueError("Identificação ou tração inválida nas hastes.")
    xy = [(h["x_mm"], h["y_mm"]) for h in hs]
    g = geometria(r.get("perfil"), r["tipo"])
    if set(xy) != set(g.hastes) or len(xy) != len(g.hastes):
        raise ValueError("Verifique as coordenadas das hastes do detalhe.")
    vx,vy = (0. if abs(r[k]) < 1.e-10 else r[k] for k in ("Vx","Vy"))
    v = hypot(vx,vy)
    pares = repartir(xy, (vx,vy), nome).tolist()
    df = hypot(sum(x for x,y in pares)-vx, sum(y for x,y in pares)-vy)
    mz = sum(x*b-y*a for (x,y),(a,b) in zip(xy,pares))
    if df > 1.e-7 or abs(mz)>1.e-5:
        raise ValueError("A repartição não conserva as forças e a torção.")
    braco = r["t"]/2+r["graute"]+r["diametro"]/2+z
    tmax = max(0.,max(h["T_kN"] for h in hs))
    avisos = []
    if v and not soldada:
        avisos.append("Furo alargado com arruela solta. A fileira dianteira é uma hipótese após acomodação. "
                      "Conferir deslizamento, tolerâncias e dispositivo de transferência antes do uso em projeto.")
    if soldada:
        avisos.append("Soldar as quatro arruelas superiores à chapa pelo contorno após o ajuste das hastes. "
                      "Confirmar centragem, acesso, consumível e mobilização conjunta em obra.")
    if v and not acoplado:
        avisos.append("Acervo com contato imediato nos quatro furos. Só o corte nas verificações locais foi repartido. "
                      "Recalcular pelo MEF para atualizar o contato, as trações, a chapa e as soldas do perfil.")
    arruelas, hastes = [], []
    for h, (x,y) in zip(hs, pares):
        if acoplado and hypot(x-h["Vx_kN"], y-h["Vy_kN"]) > 1.e-6:
            raise ValueError("Forças incompatíveis com o caminho de corte do MEF.")
        ar = arruela29.calcular(r, 1000*max(0., h["T_kN"]), 1000*hypot(x,y),
                                soldada=soldada, perna=perna if soldada else 6.)
        arruelas.append(dict(ar, haste=h["haste"]))
        avisos.extend(ar["avisos"])
        hastes.append(_haste(h,x,y,r,braco,ar,soldada,tmax,fck))
    grupo = sum(h["VRd_kN"] for h in hastes) if soldada else None
    if soldada and min(h["VRd_kN"] for h in hastes) <= 0:
        avisos.append("Capacidade de corte esgotada em ao menos uma haste. Rever a tração e a bitola. "
                      "Sem divisão por resistência nula e sem redistribuição para as demais.")
    m = metal29.calcular(obj)
    if soldada and any(a["U"] > 1 for a in arruelas):
        avisos.append("Arruela ou ligação local acima do limite. A divisão por quatro é apenas a demanda "
                      "da hipótese adotada e não autoriza esse detalhe.")
    if acoplado:
        status = "MEF com corte prescrito no " + ("contorno das arruelas." if soldada else "contato dos furos.")
    elif v:
        status = "Triagem do acervo. As trações e os mapas ainda usam o contato original."
    else:
        status = "Sem corte externo. A folga não condiciona esta combinação."
    meta = dict(soldada=soldada, perna=perna if soldada else None, caminho=nome,
                acoplado=acoplado, status=status, avisos=list(dict.fromkeys(avisos)),
                arruelas=arruelas, metal=m, Umetal=m["U"], Uarruela=max(a["U"] for a in arruelas),
                Utransf=max(h["Utransf"] for h in hastes), Vsd_kN=v, VRd_grupo_kN=grupo,
                Ugrupo=v/grupo if grupo else None, z_mm=z, fck=fck,
                erro_V_kN=df, erro_Mz_kNmm=abs(mz), automatico=False)
    original = dict(hastes=hs, resumo={k:r[k] for k in ("Uel","Ufy","Utv","Vmax","braco")})
    r.update(Vmax=max(h["V_kN"] for h in hastes), Uel=max(h["Uel"] for h in hastes),
             Utv=max(h["interacao"] for h in hastes), Ufy=max(h["Ufy"] for h in hastes),
             braco=braco)
    return dict(obj, resumo=r, hastes=hastes, referencia_mef=original, r29=meta)
