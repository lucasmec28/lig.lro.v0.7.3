"""Prancha da seção I/H para entrada de dados e conferência, em mm.

A planta é uma ampliação da placa. Na locação, a origem do fuste é fixa
e o centro da placa é deslocado por (ex, ey). O corte passa pelas hastes
H2 e H1, visto de −Y para +Y. Porcas e pontas são esquemáticas.
"""
from functools import lru_cache
from math import isfinite

from .modelo.geometria import geometria
from .modelo.tracao import _PORCAS, _PONTA, IN
from .vistas import Tela, AZUL, COTA, VERDE, CINZA, COBRE, BRANCO, CLARO, fmt, _perfil

_AZ = "#395D75"
_ACO = "#ADC6D5"
_HASTE = "#7EBEB7"
_MARCA = "#D9EFEC"
_CIMENTO = "#E7EEF0"
_GRAUTE = "#F0E5CF"
_EIXO = "#829DA8"
_PERFIL = "#0D8980"
_H = 926


def _cota(c, a, b, origem, afast, valor, vertical=False, ponta=0):
    """Cotas externas com traços inclinados nas linhas de extensão."""
    def pt(x, y):
        return (y, x) if vertical else (x, y)
    sentido = 1 if afast > origem else -1
    for x in (a, b):
        c.linha([pt(x, origem), pt(x, afast+sentido*8)], _EIXO, 1)
        c.linha([pt(x-6, afast+6), pt(x+6, afast-6)], COTA, 3)
    c.linha([pt(a, afast), pt(b, afast)], COTA, 1)
    texto = fmt(valor)
    largura = 9*len(texto) + 4
    meio=(a+b)/2
    if ponta and b-a < (42 if vertical else 2*largura+10):
        # Cota de borda estreita. Posicionar o valor fora das marcas.
        inicio = a if ponta<0 else b
        meio = inicio+ponta*(24 if vertical else largura+8)
        c.linha([pt(inicio,afast),pt(meio,afast)],COTA,1)
    x, y = pt(meio, afast)
    c.ret(x-largura, y-16, x+largura, y+16, BRANCO)
    c.texto(x, y, texto, 24, COTA, bold=True)


def _eixos(c, x, y):
    c.seta(x, y, x+41, y, VERDE, 3)
    c.seta(x, y, x, y-45, VERDE, 3)
    c.texto(x+48, y, "X", 21, VERDE, "lm", True)
    c.texto(x, y-61, "Y", 21, VERDE, bold=True)


def _planta(c, geo, lado, furo, db, soldada, perna, mesa, alma, recuo, modo):
    b,l,hx,hy=geo.B,geo.L,geo.ax,geo.ay
    s = min(508/l,380/b)
    def pt(x, y):
        return (302+s*x, 419-s*y)
    x0,y0 = pt(-b/2, l/2)
    x1,y1 = pt(b/2, -l/2)
    c.ret(x0, y0, x1, y1, CLARO, AZUL, 3)
    # Plano de corte visto de baixo para cima em planta.
    y = pt(0, -hy)[1]
    for i in range(0, int(x1-x0), 24):
        c.linha([(x0+i, y), (min(x0+i+15,x1), y)], COTA, 2)
    for x, sinal in ((x0-30, 1), (x1+30, -1)):
        c.linha([(x,y), (x+30*sinal,y)], AZUL, 2)
        c.seta(x, y+25, x, y, AZUL, 3)
        c.texto(x, y+38 if y1-y>52 else y-17, "A", 22, AZUL,bold=True)
    c.pol([pt(x,y) for x,y in _perfil(geo)], AZUL)
    # As pernas são as projeções físicas dos filetes, sem retorno.
    for sinal in (-1,1):
        if modo=="filetes":
            fim = geo.xf-recuo
            c.ret(*pt(-fim, sinal*geo.ye), *pt(fim, sinal*(geo.ye+mesa)), _PERFIL)
            for q in (-1,1):
                c.ret(*pt(q*geo.xi, sinal*geo.yi), *pt(q*fim,sinal*(geo.yi-mesa)), _PERFIL)
        else:
            c.ret(*pt(-geo.xf, geo.yi*sinal), *pt(geo.xf, geo.ye*sinal), _PERFIL)
        if modo!="total":
            c.ret(*pt(sinal*geo.xw,-geo.ya), *pt(sinal*(geo.xw+alma),geo.ya), _PERFIL)
        else:
            c.ret(*pt(0, -geo.ya), *pt(sinal*geo.xw,geo.ya), _PERFIL)
    for i,(a,z) in enumerate(geo.hastes,1):
        x,y = pt(a,z)
        m = lado*s/2
        if soldada:
            w = m+perna*s
            c.ret(x-w,y-w,x+w,y+w,COBRE)
        c.ret(x-m,y-m,x+m,y+m,BRANCO,_AZ,2)
        c.circ(x,y,furo*s/2,_MARCA,_AZ,1)
        c.circ(x,y,db*s/2,VERDE)
        c.texto(x,y,str(i),max(12,min(21,int(.8*db*s))),BRANCO,bold=True)
    a = [x0, pt(-hx,0)[0], pt(hx,0)[0], x1]
    z = [y0, pt(0,hy)[1], pt(0,-hy)[1], y1]
    for i in range(3):
        _cota(c,a[i],a[i+1],y0-4,y0-45,[b/2-hx,2*hx,b/2-hx][i],ponta=i-1)
        _cota(c,z[i],z[i+1],x1+4,x1+73,[l/2-hy,2*hy,l/2-hy][i],True,ponta=i-1)
    _cota(c,x0,x1,y1+5,y1+45,b)
    _cota(c,y0,y1,x0-4,x0-66,l,True)
    _eixos(c,24,726)


def _porca(c,x,y,a,h):
    d = min(h*.2,a*.18)
    c.pol([(x-a,y+d),(x-a+d,y),(x+a-d,y),(x+a,y+d),
           (x+a,y+h-d),(x+a-d,y+h),(x-a+d,y+h),(x-a,y+h-d)],VERDE,AZUL,2)
    for k in (-1,1):
        u = x+k*a*.52
        c.linha([(u,y+d),(u,y+h-d)],_HASTE,1)


def _corte(c,geo,t,g,db,df,lado,ta,soldada,perna,hef,bx,ex,h,mesa,modo,recuo):
    # O corte é local. A vista de locação à direita exibe o fuste inteiro.
    b,hx=geo.B,geo.ax
    nut = _PORCAS[round(db/IN,8)]
    esp = nut[1]*IN
    ponta = hef+esp+_PONTA
    limite = min(ponta+54,h)
    s = min(475/(b+2*g), 543/(120+t+g+max(limite,ponta)))
    centro = 910
    topo = 432-(120+t+g+max(limite,ponta))*s/2
    placa = topo+120*s
    fundo = placa+t*s
    concreto = fundo+g*s
    apoio = concreto+hef*s
    base = concreto+limite*s
    a = b*s/2
    # Bordas reais do fuste em relação ao centro da placa.
    esquerda = max(645,centro-(bx/2+ex)*s)
    direita = min(1175,centro+(bx/2-ex)*s)
    if direita>esquerda and limite>0:
        c.ret(esquerda,concreto,direita,base,_CIMENTO)
        c.linha([(esquerda,concreto),(direita,concreto)],COTA,2)
        for x in (esquerda,direita):
            if 645<x<1175:
                c.linha([(x,concreto),(x,base)],COTA,2)
        for x in range(int(esquerda)+12,int(direita)-7,35):
            for y in range(int(concreto)+18,int(base)-6,38):
                k = x+8*((y-int(concreto))//38 % 2)
                if k+6<direita:
                    c.pol([(k,y),(k+5,y-4),(k+6,y+2)],"#B8CDD3")
        linha = [(esquerda,base),(direita,base)]
        if limite<h and direita-esquerda>66:
            m = (esquerda+direita)/2
            linha[1:1]=[(m-18,base),(m-5,base-8),(m+5,base+8),(m+18,base)]
        c.linha(linha,COTA,2)
        if base-concreto>142 and esquerda<centro-45 and centro+45<direita:
            meio = (min(base,apoio)+concreto)/2
            c.ret(centro-39,meio-14,centro+39,meio+14,_CIMENTO)
            c.texto(centro,meio,"Fuste",22,COTA,bold=True)
    # Graute a 45° até o topo do concreto.
    c.pol([(centro-a,fundo),(centro+a,fundo),(centro+a+g*s,concreto),
           (centro-a-g*s,concreto)],_GRAUTE,"#A88E61",2)
    # Pilar em vista atrás do plano de corte, com interrupção superior.
    largo = s*geo.xf
    c.pol([(centro-largo,placa),(centro-largo,topo),(centro-14,topo),
           (centro-5,topo-8),(centro+5,topo+8),(centro+14,topo),(centro+largo,topo),
           (centro+largo,placa)],_ACO,_AZ,2)
    if modo=="filetes":
        solda = (geo.xf-recuo)*s
        c.ret(centro-solda,placa-mesa*s,centro+solda,placa,_PERFIL)
    else:
        c.linha([(centro-largo,placa),(centro+largo,placa)],_PERFIL,5)
    c.ret(centro-a,placa,centro+a,fundo,_ACO,AZUL,2)
    raio = db*s/2
    an = nut[0]*IN*s/2
    hn = esp*s
    m = lado*s/2
    for i in (-1,1):
        x = centro+hx*s*i
        c.ret(x-df*s/2,placa,x+df*s/2,fundo,BRANCO,_AZ,1)
        c.ret(x-m,placa-ta*s,x+m,placa,BRANCO,AZUL,2)
        if soldada:
            for j in (-1,1):
                c.pol([(x+j*m,placa-perna*s),(x+j*m,placa),(x+j*(m+perna*s),placa)],COBRE)
        y = placa-ta*s-hn
        c.ret(x-raio,y-.36*db*s,x+raio,concreto+ponta*s,_HASTE,_AZ,2)
        for v in (y,fundo,apoio):
            _porca(c,x,v,an,hn)
        for k in (1,2,3):
            yy=y-.075*db*s*k
            c.linha([(x-raio,yy),(x+raio,yy)],_AZ,1)
    # Deslocar o rótulo de t quando a chapa fina deixar as duas cotas próximas.
    u = 1190
    for v,ref in [(placa,centro+a),(fundo,centro+a),(concreto,centro+a+g*s),(apoio,centro+hx*s+an)]:
        c.linha([(ref+4,v),(u+6,v)], _EIXO, 1)
        c.linha([(u-5,v+5),(u+5,v-5)],COTA,2)
    c.linha([(u,placa),(u,apoio)],COTA,1)
    for v,rot in [(min((fundo+concreto)/2-27,(fundo+placa)/2),"t "+fmt(t)),
                  ((concreto+fundo)/2,"g "+fmt(g)),((concreto+apoio)/2,"hef "+fmt(hef))]:
        c.texto(u+9,v,rot,19 if len(rot)>8 else 21,COTA,"lm",True)
    c.titulo(969,82,geo.nome,630,25)
    medidas = "   ·   ".join(f"{k} {fmt(getattr(geo,k),4)}" for k in ("d","bf","tw","tf","r"))
    c.titulo(969,119,medidas,640,21)


def _locacao(c,b,l,hx,hy,bx,by,ex,ey,h):
    # Ajuste em escala comum, inclusive com excentricidade ou placa fora do fuste.
    x0,x1 = min(-bx/2,ex-b/2), max(bx/2,ex+b/2)
    y0,y1 = min(-by/2,ey-l/2), max(by/2,ey+l/2)
    # Reservar espaço à direita também para cotas fracionárias do fuste.
    margem = 9*len(fmt(by))+4
    linha_y = min(1641,1693-margem)
    largura = min(228,linha_y-margem-1366)
    s = min(largura/(x1-x0),240/(y1-y0))
    xc,yc = 1356+largura/2-(x0+x1)*s/2,244+(y0+y1)*s/2
    a,z = s*bx/2,s*by/2
    c.ret(xc-a,yc-z,xc+a,yc+z,_CIMENTO,COTA,2)
    for i in range(int(xc-a),int(xc+a),15):
        c.linha([(i,yc),(min(i+8,xc+a),yc)], _EIXO,1)
    for i in range(int(yc-z),int(yc+z),15):
        c.linha([(xc,i),(xc,min(i+8,yc+z))], _EIXO,1)
    x,y = xc+s*ex,yc-s*ey
    cor = COBRE if min((bx-b)/2-abs(ex),(by-l)/2-abs(ey))<0 else VERDE
    c.ret(x-b*s/2,y-l*s/2,x+b*s/2,y+l*s/2,BRANCO,cor,3)
    for dx in [-hx,hx]:
        for dy in [-hy,hy]:
            c.circ(x+s*dx,y+s*dy,3,cor)
    c.linha([(x-7,y),(x+7,y)],cor,2)
    c.linha([(x,y-7),(x,y+7)],cor,2)
    _cota(c,xc-a,xc+a,yc-z-4,91,bx)
    _cota(c,yc-z,yc+z,xc+a+4,linha_y,by,True)
    c.texto(1427,412,f"ex {fmt(ex)}",23,AZUL,bold=True)
    c.texto(1598,412,f"ey {fmt(ey)}",23,AZUL,bold=True)
    c.texto(1511,451,f"Altura {fmt(h)}",23,COTA)


def _arruela(c,lado,ta,db,df,soldada,perna):
    c.texto(1511,536,"Arruela superior",27,AZUL,bold=True)
    # Nas bitolas menores, limitar a largura total do detalhe, incluindo o
    # filete digitado. O desenho mantém a razão entre lado, furo e solda.
    x,y=1511,665
    m=min(80., 101.*lado/(lado+2*perna)) if soldada else 80.
    if soldada:
        d = 2*m*perna/lado
        c.ret(x-m-d,y-m-d,x+m+d,y+m+d,COBRE)
    c.ret(x-m,y-m,x+m,y+m,CLARO,AZUL,2)
    # Contorno tracejado do furo alargado sob a arruela.
    raio=df*m/lado
    for ang in range(0,360,20):
        c.d.arc([2*(x-raio),2*(y-raio),2*(x+raio),2*(y+raio)],ang,ang+11,COTA,3)
    c.circ(x,y,(db+1.5)*m/lado,BRANCO,VERDE,3)
    c.linha([(x-9,y),(x+9,y)],COTA,2)
    c.linha([(x,y-9),(x,y+9)],COTA,2)
    c.texto(x,803,f"{fmt(lado)} × {fmt(lado)} × {fmt(ta)}",25,AZUL,bold=True)
    c.texto(x,846,f"Furo Ø{fmt(db+1.5,3)}",22,COTA)
    rot=f"Soldada · perna {fmt(perna)}" if soldada else "Solta"
    c.texto(x,884,rot,23,COBRE if soldada else COTA,bold=True)


@lru_cache(maxsize=6)
def _gerar(tipo,t,mesa,alma,modo,recuo,db,df,lado,ta,g,hef,bx,by,h,ex,ey,soldada,perna,secao=()):
    geo=geometria(dict(secao) if secao else None,tipo)
    b,l,hx,hy=geo.B,geo.L,geo.ax,geo.ay
    c=Tela(_H)
    c.linha([(612,22),(612,898)],CINZA)
    c.linha([(1326,22),(1326,898)],CINZA)
    c.linha([(1352,490),(1674,490)],CINZA)
    for x,txt in [(306,"Planta da placa"),(969,"Corte A–A"),(1511,"Locação no fuste")]:
        c.texto(x,41,txt,29,AZUL,bold=True)
    _planta(c,geo,lado,df,db,soldada,perna,mesa,alma,recuo,modo)
    # Entradas manuais incompletas não impedem ver a chapa e as arruelas.
    if (not all(isfinite(v) and len(fmt(v))<=8 for v in (bx,by,h,ex,ey))
            or min(bx,by,h)<=0):
        c.texto(1511,230,"Conferir dimensões",24,COBRE,bold=True)
        c.texto(1511,265,"e posição do fuste",24,COBRE,bold=True)
        bx=ex=h=0.
    else:
        _locacao(c,b,l,hx,hy,bx,by,ex,ey,h)
        if abs(ey-hy)>by/2:
            bx=0.  # O plano de corte não intercepta o fuste.
    _corte(c,geo,t,g,db,df,lado,ta,soldada,perna,hef,bx,ex,h,mesa,modo,recuo)
    _arruela(c,lado,ta,db,df,soldada,perna)
    for x0,x1 in [(24,588),(637,1303)]:
        c.ret(x0,767,x1,905,CLARO)
    c.texto(306,799,f"Chapa {fmt(b)} × {fmt(l)} × {fmt(t)}",25,AZUL,bold=True)
    c.texto(306,843,f"4 hastes Ø{fmt(db,3)}   ·   4 furos Ø{fmt(df,3)}",23,COTA)
    a="PT" if modo=="total" else fmt(alma)
    m="PT" if modo!="filetes" else fmt(mesa)
    soldas = f"Soldas   ·   Mesas {m}   /   Alma {a}"
    if recuo:
        soldas = f"Soldas · Mesas {m} / Alma {a} · Recuo {fmt(recuo)}"
    c.texto(306,882,soldas,23,VERDE,bold=True)
    c.texto(969,799,f"Embutimento efetivo {fmt(hef)}",25,AZUL,bold=True)
    c.texto(969,843,f"Chapa t = {fmt(t)}    ·    Graute g = {fmt(g)}",23,COTA)
    c.texto(969,882,"Cotas em mm   ·   Porcas esquemáticas",22,COTA)
    return c.png()


def desenhar(r,p,soldada=False,perna=None):
    """PNG da geometria atual, sem depender de solução do MEF nem de sessão."""
    modo=r.get("solda","filetes")
    return _gerar(r["tipo"],r["t"],r["d"],r.get("alma",6.),modo,r.get("recuo",0.),
                  r["diametro"],r["furo"],r["arruela"],r["ta"],r["graute"],r["hef"],
                  p["bx"],p["by"],p["h"],p.get("ex",0.),p.get("ey",0.),
                  soldada,(6. if perna is None else perna) if soldada else 0.,
                  tuple(sorted((r.get("perfil") or {}).items())))
