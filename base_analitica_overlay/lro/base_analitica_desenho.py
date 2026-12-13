"""Pranchas esquemáticas com faixas de cotagem reservadas, em coordenadas de papel."""
import io
import math
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont
from matplotlib.font_manager import FontProperties, findfont

from .base_analitica import checks, fmt

INK="#203541"; TEAL="#18666a"; LIGHT="#c1dfd7"; DIM="#38596a"; WHITE="#ffffff"
@lru_cache(maxsize=16)
def font(size,bold=False):
    return ImageFont.truetype(findfont(FontProperties(family="DejaVu Sans",weight="bold" if bold else "normal")),size)

def drawing(s):
    c,p,r,pr,a=s["c"],s["p"],s["r"],s["profile"],s["anchor"]
    img=Image.new("RGB",(1500,890),WHITE)
    g=ImageDraw.Draw(img)
    def label(x,y,txt,size=19,color=INK,bold=False,anchor="mm"):
        g.text((x,y),txt,font=font(size,bold),fill=color,anchor=anchor)
    def line(x0,y0,x1,y1,color=DIM,width=2):
        g.line((x0,y0,x1,y1),fill=color,width=width)
    def hdim(x0,x1,y,edge,text):
        for x in (x0,x1):
            line(x,edge,x,y+5,"#9baeb5",1);line(x-4,y+4,x+4,y-4)
        line(x0,y,x1,y);label((x0+x1)/2,y-15,text,17,DIM)
    def vdim(y0,y1,x,edge,text,side=-1):
        for y in (y0,y1):
            line(edge,y,x+5*side,y,"#9baeb5",1);line(x-4,y+4,x+4,y-4)
        line(x,y0,x,y1)
        # Rotated text stays in its dedicated vertical lane.
        box=font(17).getbbox(text);sz=box[2]-box[0]+12
        layer=Image.new("RGBA",(sz,30),(255,255,255,245))
        ImageDraw.Draw(layer).text((sz/2,15),text,font=font(17),fill=DIM,anchor="mm")
        layer=layer.rotate(90,expand=True)
        img.paste(layer,(round(x+side*12-layer.width/2),round((y0+y1-layer.height)/2)),layer)
    def rect(x0,y0,x1,y1,fill,outline=INK,width=2):
        g.rectangle((min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1)),fill=fill,outline=outline,width=width)
    label(36,35,"Placa de base W com duas chapas laterais",29,INK,True,"lm")
    label(1464,35,"Dimensões em mm",19,DIM,False,"rm")
    line(36,67,1464,67,TEAL,3)
    label(50,101,"Planta da placa",22,TEAL,True,"lm")
    label(837,101,"Elevação longitudinal",22,TEAL,True,"lm")
    line(787,92,787,745,"#d3dedf",2)
    # Physical dimensions in the plan, dimension text and extension lines in surrounding margins.
    k=min(490/p["B"],410/p["L"])
    X=lambda x:432+x*k
    Y=lambda y:381-y*k
    b,l=p["B"]/2,p["L"]/2
    x0,x1,y0,y1=X(-b),X(b),Y(l),Y(-l)
    rect(x0,y0,x1,y1,"#f5f7f7")
    if len(r["poly"])>=3:
        g.polygon([(X(x),Y(y)) for x,y in r["poly"]],fill=LIGHT)
    rect(x0,y0,x1,y1,None,INK,3)
    def strip(xa,xb,ya,yb,fill):
        rect(X(xa),Y(yb),X(xb),Y(ya),fill,INK,1)
    ds=p["d"]/2;bf=p["bf"]/2
    strip(-pr["tw"]/2,pr["tw"]/2,-ds,ds,"#526976")
    for ya in (-ds,ds-pr["tf"]):
        strip(-bf,bf,ya,ya+pr["tf"],"#526976")
    for xa in (-bf-p["ts"],bf):
        strip(xa,xa+p["ts"],-l,l,TEAL)
    for i,obj in enumerate(r["rods"],1):
        x,y=X(obj["x"]),Y(obj["y"]);rr=p["hole"]*k/2
        g.ellipse((x-rr,y-rr,x+rr,y+rr),fill=WHITE,outline=INK,width=2)
        dx,dy=s["offsets"][i-1]
        x-=dx*k
        y+=dy*k
        wr=a["washer"]*k/2
        rect(x-wr,y-wr,x+wr,y+wr,None,"#76888f",1)
        dot=p["db"]*k/2
        g.ellipse((x-dot,y-dot,x+dot,y+dot),fill="#8c9ca3",outline=INK,width=1)
        label(x,y,str(i),max(10,min(16,int(2*dot))),WHITE,True)
    hdim(x0,x1,y1+90,y1,"B = "+fmt(p["B"],1))
    hdim(X(-p["ax"]),X(p["ax"]),y1+42,y1,fmt(2*p["ax"],1)+" entre eixos")
    vdim(y0,y1,x0-85,x0,"L = "+fmt(p["L"],1))
    vdim(Y(p["ay"]),Y(-p["ay"]),x0-38,x0,fmt(2*p["ay"],1)+" entre eixos")
    label(434,y0-20,"+y",17,DIM);label(x1+22,380,"+x",17,DIM)
    label(55,707,"Verde-claro: contato comprimido  •  Verde-escuro: chapas laterais",15,TEAL,False,"lm")
    label(55,732,f"{c['n']} hastes Ø {c['bolt']}  ·  furo Ø {fmt(p['hole'],1)}  ·  folga radial {fmt(r['contact']['gap'],3)}",17,INK,False,"lm")
    # Longitudinal section is a projection. The anchorage beneath it is broken in height.
    sx=min(395/p["L"],160/max(c["h"],1)); cx=1144; top=366
    left,right=cx-l*sx,cx+l*sx
    t_draw=max(7,min(28,c["tp"]*sx)); bot=top+t_draw
    h_draw=c["h"]*sx; flange=ds*sx
    gr=max(24,min(52,s["grout"]*sx))
    end=bot+gr
    rect(877,end,1390,559,"#e0e4e4","#89989e")
    g.polygon([(left,bot),(right,bot),(min(1390,right+gr),end),(max(877,left-gr),end)],fill="#d8c6a3",outline="#9b896a")
    rect(left,top,right,bot,"#66848e")
    rect(cx-flange,top-186,cx+flange,top,"#ecf1f2","#5e707a")
    flat=c["flat"]*sx
    contour=[(left,top),(left,top-flat),(cx-flange-flat,top-h_draw),
             (cx+flange+flat,top-h_draw),(right,top-flat),(right,top)]
    g.polygon(contour,fill="#bfd6d5",outline=TEAL,width=2)
    for xx in (cx-flange,cx+flange):line(xx,top-h_draw,xx,top,TEAL,4)
    hdim(cx-flange,cx+flange,top-207,top-186,"d = "+fmt(p["d"],1))
    vdim(top-h_draw,top,1443,right,"H = "+fmt(c["h"],1),1)
    for station in sorted({rod["y"] for rod in r["rods"]}):
        x=cx+station*sx
        rodw=max(4,min(10,p["db"]*sx*.5))
        rect(x-rodw,top-32,x+rodw,539,"#75828b")
        rect(x-rodw*2.25,top-9,x+rodw*2.25,top-1,"#87999d")
        rect(x-rodw*1.6,top-23,x+rodw*1.6,top-9,"#8c979c")
        rect(x-rodw*1.6,bot,x+rodw*1.6,bot+12,"#8c979c")
        rect(x-rodw*1.9,514,x+rodw*1.9,530,"#8c979c")
    vdim(end,514,854,877,"h ef = "+fmt(c["hef"],1))
    # The break is wholly inside concrete, clear of the dimension lanes.
    g.line([(879,464),(1000,464),(1011,452),(1022,475),(1034,464),(1388,464)],fill=WHITE,width=7)
    label(841,594,f"Placa t = {fmt(c['tp'],1)}   ·   Graute = {fmt(s['grout'],1)}",18,INK,False,"lm")
    label(841,628,f"Lateral t = {fmt(c['ts'],1)}   ·   Perfil {pr['name']}",18,INK,False,"lm")
    label(841,662,f"Arruela {fmt(a['washer'],0)} × {fmt(a['washer'],0)} × {fmt(a['washer_t'],1)}",18,INK,False,"lm")
    label(841,707,"Projeção esquemática com interrupção na ancoragem.",16,DIM,False,"lm")
    label(841,733,"H na face da mesa. Trechos retos do chanfro: "+fmt(c["flat"],1)+" mm.",16,DIM,False,"lm")
    name,_,_,_,ix=max((w for w in checks(s) if w[-1] is not None),key=lambda w:w[-1])
    rect(35,777,1464,852,"#f1f4f4","#bfcacc",1)
    label(55,800,"Maior índice parcial  "+fmt(ix,3)+"   ·   "+name,22,"#9a3c2c" if ix>1 else INK,True,"lm")
    label(55,832,"Ligação em validação. O índice considera as verificações calculadas nesta combinação.",17,DIM,False,"lm")
    out=io.BytesIO();img.save(out,format="PNG",optimize=True)
    return out.getvalue()
