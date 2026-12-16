"""W 250 × 44,8. Mapa dos filetes no plano XY e leitura longitudinal.

A planta usa a perna de cada filete e os limites tributários das estações
do modelo. O gráfico mostra patamares por extensão tributária na curva
elástica e por faixa de equilíbrio na solução estática. Nenhuma tensão
é interpolada entre estações ou de uma face para outra.
"""
from io import BytesIO
from math import cos, hypot, isclose, isfinite, pi, sin, ceil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from matplotlib import get_data_path

from .modelo.redistribuicao import NOMES

_INK, _TEAL, _RUST = "#132F41", "#006B67", "#B64D20"
_MUTED, _GRID, _BLUE = "#425F70", "#D4E1E6", "#2059A5"
_BANDS = ("#A4D4E5", "#42A2B6", "#006368", "#E5A13A", "#B5411B")


def _f(x, casas=3):
    return f"{x:.{casas}f}".replace(".", ",")


def _leitura(obj, cordao=None):
    # Em cada cordão, s aumenta em +X nas mesas e em +Y na alma.
    r = obj["resumo"]
    escolhido = r["cordao"] if cordao is None else cordao
    dados = {c["cordao"]: c for c in obj["cordoes"]}
    if escolhido not in NOMES or set(dados) != set(NOMES) or len(obj["cordoes"]) != len(NOMES):
        raise ValueError("Conjunto de filetes ou seleção incompatível com o W 250.")
    estacoes = obj["estacoes"]
    if len(estacoes) != r["n_est"]:
        raise ValueError("Conjunto incompleto de estações do MEF.")
    faixas = {}
    for nome, c in dados.items():
        e = [v for v in estacoes if v["cordao"] == nome]
        L = c["compr_mm"]
        if (len(e) < 2 or abs(e[0]["s"]) > 1e-7 or abs(e[-1]["s"]-L) > 1e-6
                or abs(max(v["Uq"] for v in e) - c["Uq"]) > 1e-7):
            raise ValueError(f"Extensão ou pico inconsistente em {nome}.")
        limites = [0.] + [(a["s"]+b["s"])/2 for a, b in zip(e, e[1:])] + [L]
        dx, dy = (0, 1) if nome.startswith("Alma") else (1, 0)
        for j, v in enumerate(e):
            if (not isfinite(v["Uq"]) or v["Uq"] < 0
                    or (j and v["s"] <= e[j-1]["s"])
                    or abs(limites[j+1]-limites[j]-v["Ltrib"]) > 1e-6
                    or abs(e[0]["x"]+dx*v["s"]-v["x"]) > 1e-6
                    or abs(e[0]["y"]+dy*v["s"]-v["y"]) > 1e-6):
                raise ValueError(f"Faixa tributária inconsistente em {nome}.")
        faixas[nome] = (e, limites)
    detalhe = next(c for c in obj["redistribuicao"]["cordoes"] if c["cordao"] == escolhido)
    ur = [hypot(*v)/detalhe["qRd"] for v in detalhe["q_xyz_kN_mm"]]
    if (not ur or len(ur) != detalhe["n"] or not all(map(isfinite, ur))
            or not isclose(max(ur), detalhe["Ulinha"], abs_tol=1e-7)
            or abs(detalhe["L_mm"]-dados[escolhido]["compr_mm"]) > 1e-6):
        raise ValueError("Distribuição por comprimento inconsistente.")
    return dados, faixas, detalhe, ur


class _Tela:
    """Primitivas com resolução interna dupla e fontes locais à chamada."""
    def __init__(self):
        self.im = Image.new("RGB", (3400, 1720), "white")
        self.d = ImageDraw.Draw(self.im)
        self.fontes = {}

    def texto(self, x, y, t, sz=28, cor=_INK, negrito=False, ancora="mm"):
        key = sz, negrito
        if key not in self.fontes:
            base = Path(get_data_path())/"fonts"/"ttf"
            fonte = "DejaVuSans-Bold.ttf" if negrito else "DejaVuSans.ttf"
            self.fontes[key] = ImageFont.truetype(str(base/fonte), sz*2)
        self.d.text((x*2, y*2), t, fill=cor, font=self.fontes[key], anchor=ancora)

    def linha(self, pts, cor=_GRID, esp=2):
        self.d.line([(2*x, 2*y) for x, y in pts], cor, round(esp*2), joint="curve")

    def ret(self, x, y, u, v, cor, raio=0):
        self.d.rounded_rectangle((x*2, y*2, u*2, v*2), radius=raio*2, fill=cor)

    def ponto(self, x, y, r, cor):
        self.d.ellipse(((x-r)*2, (y-r)*2, (x+r)*2, (y+r)*2), cor)

    def png(self):
        buf = BytesIO()
        self.im.resize((1700, 860), Image.Resampling.LANCZOS).save(
            buf, "PNG", compress_level=3, dpi=(250, 250))
        return buf.getvalue()


def _planta(t, dados, faixas, escolhido):
    t.texto(310, 45, "Filetes em planta", 35, _INK, True)
    t.texto(310, 88, "Máximo elástico de cada cordão", 27, _MUTED)
    def xy(x, y):
        return 310+1.75*x, 428-1.75*y

    # Contorno nominal da seção, incluindo as quatro concordâncias de raio 10.
    lado = [(74,133), (74,120)]
    lado += [(13.8-10*sin(i*pi/40), 110+10*cos(i*pi/40)) for i in range(21)]
    lado += [(x,-y) for x,y in reversed(lado)]
    contorno = lado + [(-x,y) for x,y in reversed(lado)]
    t.d.polygon([(2*u,2*v) for u,v in (xy(x,y) for x,y in contorno)], "#E4EBF0")
    t.linha([xy(x,y) for x,y in contorno+[contorno[0]]], "#8AA3B2")
    for nome, (est, bordas) in faixas.items():
        d = dados[nome]["perna"]
        x, y = est[0]["x"], est[0]["y"]
        if nome.startswith("Alma"):
            tx, ty = 0, 1
            nx, ny = (1 if x>0 else -1), 0
        else:
            tx, ty = 1, 0
            nx, ny = 0, (1 if y>0 else -1)*(1 if nome.startswith("Ext") else -1)
        for e, a, b in zip(est, bordas, bordas[1:]):
            p, q = xy(x+tx*a, y+ty*a)
            u, v = xy(x+tx*b+nx*d, y+ty*b+ny*d)
            cor = _BANDS[min(4,int(e["Uq"]*4))]
            t.ret(min(p,u), min(q,v), max(p,u), max(q,v), cor)
    # As identificações mantêm os nomes usados nas tabelas da memória.
    for nome, c in dados.items():
        sel = nome == escolhido
        cor = _RUST if c["Uq"] >= 1 else _INK
        if nome.startswith("Ext"):
            norte = nome == "ExtN"
            y = 139 if norte else 717
            t.linha([(310,y+(23 if norte else -23)),(310,xy(0,(133+c["perna"])*(1 if norte else -1))[1])], _MUTED)
            if sel:
                t.ret(174,y-24,446,y+24,_INK,10)
            t.texto(310, y, nome+"   "+_f(c["Uq"]), 29, "white" if sel else cor, True)
            continue
        sinal = 1 if nome.endswith("D") else -1
        cx = 310+226*sinal
        if nome.startswith("Int"):
            sy = 1 if nome[3]=="N" else -1
            cy = 428-147*sy
            tgt = xy(sinal*45, sy*(120-c["perna"]))
            caminho = [(cx-sinal*67,cy),(tgt[0],cy),tgt]
        else:
            cy = 428
            caminho = [(cx-sinal*67,cy),xy(sinal*(3.8+c["perna"]),0)]
        t.linha(caminho, "#77909E")
        if sel:
            t.ret(cx-68,cy-42,cx+68,cy+42,_INK,10)
        t.texto(cx,cy-17,nome,27,"white" if sel else _MUTED,True)
        t.texto(cx,cy+17,_f(c["Uq"]),29,"white" if sel else cor,True)

    # Eixos positivos e escala fixa, inclusive para solicitações muito pequenas.
    t.linha([(500,138),(500,192),(557,192)], _MUTED, 3)
    t.linha([(491,150),(500,137),(509,150)], _MUTED, 3)
    t.linha([(545,183),(558,192),(545,201)], _MUTED, 3)
    t.texto(500,116,"+Y",23,_MUTED,True)
    t.texto(583,192,"+X",23,_MUTED,True)
    for i, cor in enumerate(_BANDS):
        x = 42+i*108
        t.ret(x,773,x+107,794,cor)
        t.texto(x,821,_f(.25*i,2),24,_MUTED)
    t.texto(582,821,"≥ 1",24,_RUST,True,"rm")


def _grafico(t, faixas, detalhe, ur, red):
    nome = detalhe["cordao"]
    est, limites = faixas[nome]
    pico = max(est, key=lambda e:e["Uq"])
    u = pico["Uq"]
    L = detalhe["L_mm"]
    t.texto(674, 45, f"{nome}   /   Índice por comprimento", 35, _INK, True, "lm")
    t.texto(674, 90, "qSd / qRd     •     extensão tributária de cada estação do MEF", 27, _MUTED, False, "lm")
    for x,cor,label in [(680,_BLUE,"Elástico"),(946,_TEAL,"Redistribuído"),(1330,_RUST,"Limite de 1,00")]:
        t.linha([(x,158),(x+55,158)],cor,5)
        if cor == _BLUE:
            t.ponto(x+27,158,7,cor)
        t.texto(x+72,158,label,28,cor,True,"lm")

    left, right = 758, 1648
    bottom, top = 558, 223
    passo = max(.25,ceil(max(u,max(ur))*4/6)/4)
    ymax = max(1.25,ceil(max(u,max(ur))*1.07/passo)*passo)
    def xx(s):
        return left+(right-left)*s/L
    def yy(v):
        return bottom-(bottom-top)*v/ymax
    for j in range(round(ymax/passo)+1):
        v = j*passo
        t.linha([(left,yy(v)),(right,yy(v))])
        t.texto(left-18,yy(v),_f(v,2),26,_MUTED,False,"rm")
    for j in range(5):
        s = L*j/4
        t.linha([(xx(s),top),(xx(s),bottom)],_GRID,1)
        t.texto(xx(s),bottom+34,_f(s,1),26,_MUTED)
    t.linha([(left,top),(left,bottom),(right,bottom)],"#92AAB5",2)
    for x in range(left,right,28):
        t.linha([(x,yy(1.)),(min(x+17,right),yy(1.))],_RUST,4)
    def curva(valores, bordas, cor):
        pontos = [(xx(s),yy(v)) for i,v in enumerate(valores) for s in bordas[i:i+2]]
        t.linha(pontos,cor,5)
    curva([e["Uq"] for e in est], limites, _BLUE)
    curva(ur, [L*j/len(ur) for j in range(len(ur)+1)], _TEAL)
    for e in est:
        t.ponto(xx(e["s"]),yy(e["Uq"]),5,_BLUE)
    for raio,cor in [(13,"white"),(10,_BLUE),(4,"white")]:
        t.ponto(xx(pico["s"]),yy(u),raio,cor)
    sentido = "+Y" if nome.startswith("Alma") else "+X"
    t.texto(1203,644,f"Distância ao início do cordão em {sentido} (mm)",27,_INK)
    t.ret(668,694,1674,842,"#F0F5F7",12)
    mid = [838,1171,1504]
    for x,label,value,cor in zip(
        mid,("Pico elástico","Pico redistribuído","qRd (kN/mm)"),
        (u,max(ur),detalhe["qRd"]),(_BLUE,_TEAL,_INK)
    ):
        t.texto(x,724,label,26,_MUTED)
        t.texto(x,769,_f(value),36,cor,True)
    t.texto(1171,815,
            f"Pico elástico em s = {_f(pico['s'],2)} mm   •   "
            f"U estático máximo de {_f(red['Usup'])} em {red['cordao']}",
            25, _RUST if red['Usup']>=1 else _MUTED)


def figura(obj, anc, cordao=None):
    """PNG dos oito filetes. Seleção padrão pelo maior índice linear elástico."""
    dados, faixas, detalhe, ur = _leitura(obj, cordao)
    t = _Tela()
    _planta(t, dados, faixas, detalhe["cordao"])
    t.linha([(630,18),(630,842)])
    _grafico(t, faixas, detalhe, ur, obj["redistribuicao"])
    return t.png()
