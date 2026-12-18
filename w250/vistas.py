"""Vistas da geometria e das resultantes. Coordenadas locais em milímetros."""
from functools import lru_cache
from io import BytesIO
from math import sin, cos, pi, hypot
from PIL import Image, ImageDraw, ImageFont
from matplotlib.font_manager import FontProperties, findfont
from .modelo.bitolas import BITOLAS
from .modelo.geometria import geometria as medidas
from .modelo.premissas import indice_solda

AZUL = "#132F41"
COTA = "#3E6678"
VERDE = "#006B67"
COBRE = "#B64D20"
CINZA = "#CEDCE1"
VERDECLARO = "#E4F3F1"
CLARO = "#F2F7F9"
BRANCO = "#FFFFFF"


def fmt(n, casas=2):
    return f"{n:.{casas}f}".rstrip("0").rstrip(",.").replace(".", ",") if casas else str(round(n))


@lru_cache(maxsize=2)
def _fonte(bold):
    return findfont(FontProperties(family="DejaVu Sans", weight="bold" if bold else "normal"))


class Tela:
    def __init__(self, altura):
        self.im = Image.new('RGB', (3400, 2*altura), BRANCO)
        self.d = ImageDraw.Draw(self.im)
        self.fontes = {}

    def texto(self,x,y,s,t=31,cor=AZUL,a="mm",bold=False):
        if (t,bold) not in self.fontes:
            self.fontes[t,bold]=ImageFont.truetype(_fonte(bold), 2*t)
        self.d.text((2*x,2*y), s, font=self.fontes[t,bold], fill=cor, anchor=a)

    def titulo(self,x,y,s,largura,t=31,a="mm"):
        """Cabeçalho ajustado para nomes de perfil manuais ou de catálogo."""
        s = " ".join(str(s).split())
        fonte=ImageFont.truetype(_fonte(True),2*t)
        while t>17 and self.d.textlength(s,font=fonte)>2*largura:
            t-=1
            fonte=ImageFont.truetype(_fonte(True),2*t)
        if self.d.textlength(s, font=fonte)>2*largura:
            while s and self.d.textlength(s+"…", font=fonte)>2*largura:
                s=s[:-1]
            s+="…"
        self.texto(x,y,s,t,AZUL,a,True)

    def linha(self,pts,cor=COTA,w=2):
        self.d.line([(2*x,2*y) for x,y in pts],cor,2*w,joint='curve')

    def pol(self,p,fill,cor=None,w=2):
        self.d.polygon([(2*x,2*y) for x,y in p],fill)
        if cor:self.linha([*p,p[0]],cor,w)

    def ret(self,x,y,a,b,fill,cor=None,w=2):
        self.pol([(x,y),(a,y),(a,b),(x,b)],fill,cor,w)

    def circ(self,x,y,raio,fill,cor=None,w=2):
        self.d.ellipse(((x-raio)*2,(y-raio)*2,(x+raio)*2,(y+raio)*2),fill,cor,w*2)

    def seta(self,x,y,u,v,cor=VERDE,w=4):
        a,b=u-x,v-y
        l=hypot(a,b)
        if l<1.e-6:return
        a,b=a/l,b/l
        self.linha([(x,y),(u-8*a,v-8*b)],cor,w)
        self.pol([(u,v),(u-18*a+8*b,v-18*b-8*a),(u-18*a-8*b,v-18*b+8*a)],cor)

    def png(self):
        out=BytesIO()
        self.im.resize((1700,self.im.height//2), Image.Resampling.LANCZOS).save(out,'PNG')
        return out.getvalue()


def _medidas(obj):
    r=obj["resumo"]
    return medidas(r.get("perfil"), r["tipo"])


def _dim(obj):
    g=_medidas(obj)
    return g.B,g.L


def _perfil(g=None):
    """Seção bruta em planta com concordâncias tangentes à mesa e à alma."""
    if g is None:
        g=medidas()
    quadrante=[(g.xw,0), (g.xw,g.yi-g.r)]
    if g.r:
        quadrante.extend((g.xw+g.r*(1-cos(i*pi/32)),g.yi-g.r*(1-sin(i*pi/32)))
                          for i in range(1,17))
    quadrante.extend([(g.xf,g.yi),(g.xf,g.ye),(0,g.ye)])
    superior=quadrante+[(-x,y) for x,y in reversed(quadrante[:-1])]
    return superior+[(x,-y) for x,y in reversed(superior[1:-1])]


def _planta(c,obj,centro,altura,numerar=True,largura=480):
    g=_medidas(obj)
    b,l=g.B,g.L
    s=min(altura/l,largura/b)
    def pt(x,y):return (centro[0]+x*s,centro[1]-y*s)
    c.ret(*pt(-b/2,l/2),*pt(b/2,-l/2),CLARO,AZUL,3)
    c.pol([pt(x,y) for x,y in _perfil(g)],AZUL)
    r=obj['resumo']
    for h in obj['hastes']:
        x,y=pt(h['x_mm'],h['y_mm'])
        a=r['arruela']*s/2
        soldada=obj.get("r29",{}).get("soldada")
        c.ret(x-a,y-a,x+a,y+a,BRANCO,COBRE if soldada else "#92AEB8",5 if soldada else 2)
        c.circ(x,y,r['furo']*s/2,"#CEE4E3",VERDE,2)
        c.circ(x,y,r['diametro']*s/2,VERDE)
        if numerar:c.texto(x,y,str(h['haste']),max(13,min(26,int(.8*r['diametro']*s))),BRANCO,bold=True)
    return pt,s


def _iso(c,obj):
    """Projeção ortográfica. Porcas e altura visível da coluna são ilustrativas."""
    r=obj['resumo']; b,l=_dim(obj);t=r['t']; g=r['graute']
    geo=_medidas(obj)
    bitola=BITOLAS[r["tipo"]]
    raio, espessura = 25.4*bitola.vertices/2, 25.4*bitola.altura
    ponta = .33*r["diametro"]
    altura=max(218.,min(365.,.6*geo.d))
    # Limites projetados do pilar, conjunto de fixação e graute.
    dist=.27*b/2+.41*l/2
    topo=min(-.27*geo.xf-.41*geo.ye-.87*(t+altura),
             -dist-.87*(t+r["ta"]+espessura+ponta))
    fundo=dist+.87*g
    s=min(760/(.84*b+.55*l),534/(fundo-topo))
    def pr(x,y,z):
        return 1270+s*(.84*x+.55*y),339+s*(.27*x-.41*y-.87*z-(topo+fundo)/2)
    def bloco(p,z0,z1,top,esq,dir,cor=AZUL):
        def face(z):return [pr(x,y,z) for x,y in p]
        lo=face(z0);hi=face(z1)
        for i in range(len(p)):
            x,y=p[i-1];u,v=p[i]
            if (u-x)*.84+(v-y)*.55>1e-8:
                c.pol([lo[i-1],lo[i],hi[i],hi[i-1]],esq if abs(u-x)>abs(v-y) else dir,cor,1)
        c.pol(hi,top,cor,2)
    def rect(x,y,a,b):
        return [(x-a,y-b),(x+a,y-b),(x+a,y+b),(x-a,y+b)]
    def disco(x,y,raio,n):
        return [(x+raio*cos(2*pi*i/n),y+raio*sin(2*pi*i/n)) for i in range(n)]
    bloco(rect(0,0,b/2,l/2),-g,0,'#E2E9EB','#DFE9EB','#C1D0D4','#78929B')
    bloco(rect(0,0,b/2,l/2),0,t,'#D5E2E9','#84A2B4','#587D92')
    def haste(h):
        x,y=h['x_mm'],h['y_mm'];a=r['arruela']/2;d=r["diametro"];z=t+r['ta']
        bloco(rect(x,y,a,a),t,z,'#F1F6F9','#BACDD6','#8EABB8')
        bloco(disco(x,y,raio,6),z,z+espessura,'#63B6AC','#087671','#005C5B')
        bloco(disco(x,y,d*.50,32),z+espessura,z+espessura+ponta,'#D0E6E4','#8CB7B8','#568687')
    for h in obj["hastes"]:
        if h['y_mm']>0:haste(h)
    # Peças da seção apresentadas por ordem de profundidade.
    centro_mesa=geo.ye-geo.tf/2
    for y in [centro_mesa,0,-centro_mesa]:
        plano=rect(0,y,geo.xf,geo.tf/2) if y else rect(0,0,geo.xw,geo.yi)
        bloco(plano,t,t+altura,'#ABC5D2','#7097AA','#416879')
    c.pol([pr(x,y,t+altura) for x,y in _perfil(geo)],'#BDD5E0',AZUL,2)
    for h in obj["hastes"]:
        if h['y_mm']<0:haste(h)


def _soldas(c,obj,pt):
    """Em planta, destaca a área em PT e a projeção das pernas dos filetes."""
    r=obj['resumo']
    modo=r.get('solda','filetes')
    filete,ptotal="#098A86","#BA5E26"
    g=_medidas(obj)
    if modo in ('mista','total'):
        for y in (-g.ye,g.yi):
            c.ret(*pt(-g.xf,y),*pt(g.xf,y+g.tf),ptotal)
    if modo=='total':
        c.ret(*pt(-g.xw,-g.ya),*pt(g.xw,g.ya),ptotal)
    for cordao in obj.get('cordoes',[]):
        nome=cordao['cordao']
        e=[v for v in obj['estacoes'] if v['cordao']==nome]
        d=cordao['perna']
        x,y=e[0]['x'],e[0]['y']
        u,v=e[-1]['x'],e[-1]['y']
        if nome.startswith('Alma'):
            u+=d if x>0 else -d
        else:
            v+=d*(1 if y>0 else -1)*(1 if nome.startswith('Ext') else -1)
        c.ret(*pt(x,y),*pt(u,v),filete)
    c.linha([(26,716),(1674,716)],CINZA)
    for x,nome,d in [(95,'Mesas',r['d']),(930,'Alma',r.get('alma',6))]:
        total=modo=='total' or (modo=='mista' and nome=='Mesas')
        valor='penetração total' if total else f'filetes de {fmt(d)} mm'
        c.ret(x,738,x+25,763,ptotal if total else filete)
        c.texto(x+44,751,f'{nome}  •  {valor}',30,AZUL,'lm',True)


def geometria(obj,anc):
    c=Tela(784);r=obj['resumo'];w,h=_dim(obj)
    c.linha([(839,25),(839,684)],CINZA)
    c.texto(26,32,'Planta da placa  •  mm',34,AZUL,'lm',True)
    c.titulo(878,32,"Montagem sobre o graute   •   "+_medidas(obj).nome,793,34,"lm")
    p,s=_planta(c,obj,(409,366),452,largura=390)
    _soldas(c,obj,p)
    x,y=p(-w/2,h/2);u,v=p(w/2,-h/2)
    hx,hy=abs(obj["hastes"][0]["x_mm"]),abs(obj["hastes"][0]["y_mm"])
    def dim(a,b,ref,k,label,vert=False):
        pt=lambda q,z:(z,q) if vert else (q,z)
        for q in (a,b):
            c.linha([pt(q,ref),pt(q,k+9*(1 if k>ref else -1))],"#8FAAB5")
            c.linha([pt(q-7,k-7),pt(q+7,k+7)],COTA,3)
        c.linha([pt(a,k),pt(b,k)])
        pos=(a+b)/2
        largura=max(42,len(fmt(label))*11)
        px,py=pt(pos,k)
        c.ret(px-largura,py-18,px+largura,py+18,BRANCO)
        c.texto(*pt(pos,k),fmt(label),30,COTA,bold=True)
    dim(x,u,y-4,y-49,w)
    dim(y,v,x-4,x-74,h,True)
    dim(p(-hx,0)[0],p(hx,0)[0],v+4,v+50,2*hx)
    dim(p(0,hy)[1],p(0,-hy)[1],u+4,u+79,2*hy,True)
    c.seta(51,408,104,408);c.seta(51,408,51,327)
    c.texto(85,442,'+X',26,VERDE,bold=True);c.texto(51,300,'+Y',26,VERDE,bold=True)
    c.texto(409,683,f"Bordas X {fmt(w/2-hx)} / Y {fmt(h/2-hy)}  •  Hastes Ø{fmt(r['diametro'],3)}  •  Furos Ø{fmt(r['furo'])}",26,COTA)
    _iso(c,obj)
    c.texto(1268,639,f"Chapa {fmt(r['t'])} mm    •    Graute {fmt(r['graute'])} mm",31,AZUL,bold=True)
    junta="soldadas" if obj.get("r29",{}).get("soldada") else "soltas"
    c.texto(1268,683,f"Arruelas {junta} {fmt(r['arruela'])} × {fmt(r['arruela'])} × {fmt(r['ta'])} mm",29,COTA)
    return c.png()


def reacoes(obj,anc):
    c=Tela(860);r=obj["resumo"];v=obj['placa']['VM'];p=anc['apoio']
    c.texto(24,44,'Pontos de controle do MEF',35,AZUL,'lm',True)
    c.texto(740,44,'Esforços nos chumbadores',35,AZUL,'lm',True)
    c.linha([(690,30),(690,820)],CINZA)
    pt,_=_planta(c,obj,(335,365),522)
    # Direção do corte entregue à fundação, sem confundir com a reação sobre a placa.
    com_corte=obj.get("r29",{}).get("Vsd_kN",0)>0
    if com_corte:
        for h in obj["hastes"]:
            if h["V_kN"] <= 0:
                continue
            x,y=pt(h["x_mm"],h["y_mm"])
            u,vx=h["Vx_kN"]/h["V_kN"],-h["Vy_kN"]/h["V_kN"]
            c.seta(x+25*u,y+25*vx,x+76*u,y+76*vx,"#194AA1",6)
    x,y=pt(v['x_mm'],v['y_mm'])
    c.circ(x,y,16,COBRE,BRANCO,3)
    centro=p['centro_mm']
    if centro is not None:
        a,b=pt(*centro)
        c.pol([(a-17,b),(a,b+17),(a+17,b),(a,b-17)],VERDE,BRANCO,3)
    c.circ(35,691,11,COBRE)
    c.texto(64,691,'Pico de von Mises linearizada',29,AZUL,'lm',True)
    def coord(xy):
        return "X "+fmt(xy[0])+" mm   •   Y "+fmt(xy[1])+" mm"
    c.texto(64,733,coord((v['x_mm'],v['y_mm'])),29,COTA,'lm')
    c.pol([(23,781),(35,769),(47,781),(35,793)],VERDE)
    c.texto(64,781,'Centro da reação de apoio' if centro else 'Sem compressão no apoio',29,AZUL,'lm',True)
    if centro:c.texto(64,823,coord(centro),29,COTA,'lm')
    legenda="kN   •   Setas azuis de corte   •   Barras de tração" if com_corte else "Forças em kN    •    Barras proporcionais à tração"
    c.texto(740,103,legenda,30,COTA,'lm')
    cols=(750,1187,1342,1497,1675)
    for x,n in zip(cols,['Haste','Tração','Vx','Vy','U haste']):
        c.texto(x,180,n,29,COTA,'lm' if x==750 else 'rm',True)
    maxi=max((h['T_kN'] for h in obj['hastes']),default=0)
    for i,h in enumerate(obj['hastes']):
        y=246+i*86;c.linha([(742,y-42),(1676,y-42)],CINZA)
        c.texto(758,y,'H'+str(h['haste']),33,AZUL,'lm',True)
        c.ret(845,y-10,1017,y+10,CLARO)
        t=h['T_kN'];k=COBRE if maxi>1.e-6 and t>=maxi-1.e-6 else VERDE
        if maxi>1.e-6 and t>0:c.ret(845,y-10,845+172*t/maxi,y+10,k)
        for j,(x,vv) in enumerate(zip(cols[1:],[t,h['Vx_kN'],h['Vy_kN'],h['Uel']])):
            c.texto(x,y,indice_solda(vv) if j==3 else fmt(vv,2),31,k if not j else AZUL,'rm',not j)
    c.ret(736,572,1682,734,VERDECLARO)
    c.texto(764,616,'Equilíbrio vertical',32,VERDE,'lm',True)
    c.texto(764,669,'C − ΣT = N',34,AZUL,'lm',True)
    c.texto(764,710,f"{fmt(r['C'],3)} − {fmt(anc['Ttotal_kN'],3)} = {fmt(r['N'],3)} kN",31,AZUL,'lm')
    c.texto(740,779,'C é a compressão no apoio. N positivo comprime.',30,COTA,'lm')
    c.texto(740,821,'U haste inclui tração, corte e flexão na raiz da rosca.',29,COTA,'lm')
    return c.png()
