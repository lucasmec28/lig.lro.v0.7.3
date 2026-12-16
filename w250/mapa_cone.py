"""Planta das projeções de tração na profundidade efetiva de cálculo.

O motor fornece os grupos e as resistências. Aqui a planta é particionada
pelas arestas dos quadrados e do fuste para representar cada área uma vez.
As áreas estão em mm² e usam as coordenadas reais, antes da escala gráfica.
"""
from io import BytesIO
from math import fsum, isclose
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from matplotlib import get_data_path

from .modelo.premissas import indice_solda


_TINTA = "#132F41"
_AZUL = "#315566"
_VERDE = "#006B67"
_LARANJA = "#B64D20"
_FORA = "#FDE8CE"
_BRANCO = "#FFFFFF"
_PALETA = ("#F0F4F7", "#CFE9E6", "#7DC9BF", "#2D988C", "#006B67")
_FONTES = Path(get_data_path()) / "fonts" / "ttf"


def _fmt(x, n=0):
    return f"{x:,.{n}f}".translate(str.maketrans(".,", ",."))


def _mm(x):
    return _fmt(x, 0 if float(x).is_integer() else 1)


def _geometria(obj, anc, subgrupo=False):
    p = anc["painel"]
    grupo = p["critico"] if subgrupo else p["grupo"]
    ids = set(grupo["hastes"]) if grupo else set()
    hastes = [(h["haste"], h["x_mm"] + p["ex"], h["y_mm"] + p["ey"])
              for h in obj["hastes"]]
    bx, by = p["bx"]/2, p["by"]/2
    raio = 1.5*grupo["hef_calc_mm"] if grupo else 0.
    quadrados = [(x-raio, x+raio, y-raio, y+raio) for j,x,y in hastes if j in ids]
    xs = sorted({-bx, bx, *(v for q in quadrados for v in q[:2])})
    ys = sorted({-by, by, *(v for q in quadrados for v in q[2:])})
    partes = []
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(ys, ys[1:]):
            n = sum(x0 <= a and b <= x1 and y0 <= c and d <= y1
                    for x0, x1, y0, y1 in quadrados)
            if n:
                partes.append((a, b, c, d, n, -bx <= a and b <= bx and -by <= c and d <= by))
    if grupo:
        areas = [(n, ok, (b-a)*(d-c)) for a,b,c,d,n,ok in partes]
        verificacoes = (
            (fsum(z*n for n,_,z in areas), grupo["n"]*grupo["ANco_mm2"]),
            (fsum(z for _,_,z in areas), grupo["uniao_livre_mm2"]),
            (fsum(z for _,ok,z in areas if ok), grupo["ANc_mm2"]),
        )
        if not all(isclose(x, y, rel_tol=1e-8, abs_tol=1e-4) for x,y in verificacoes):
            raise ValueError("A planta dos cones diverge das áreas calculadas.")
    return grupo, hastes, quadrados, partes


def figura(obj, anc, subgrupo=False):
    """PNG em planta do grupo principal, ou da triagem crítica com subgrupo=True."""
    g, hastes, quad, partes = _geometria(obj, anc, subgrupo)
    p = anc["painel"]
    extra = g and set(g["hastes"]) != set(p["grupo"]["hastes"])
    bx, by = p["bx"]/2, p["by"]/2
    ids = set(g["hastes"]) if g else set()
    img = Image.new("RGB", (1716, 880), _BRANCO)
    draw = ImageDraw.Draw(img)
    fonts = {}

    def texto(x, y, s, size=30, cor=_TINTA, bold=False, alin="l", largura=None):
        while True:
            chave = (size, bold)
            if chave not in fonts:
                arquivo = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
                fonts[chave] = ImageFont.truetype(str(_FONTES / arquivo), size)
            ft = fonts[chave]
            if not largura or draw.textlength(s, font=ft) <= largura or size <= 16:
                break
            size -= 1
        draw.text((x, y), s, fill=cor, font=ft, anchor=alin+"m")

    def linha(x0, y0, x1, y1, cor=_TINTA, esp=3):
        draw.line((x0,y0,x1,y1), fill=cor, width=esp)

    def hachura(a,b,c,d):
        draw.rectangle((a,b,c,d), fill=_FORA)
        for soma in range(14*((a+b+13)//14), c+d, 14):
            u, v = max(a, soma-d), min(c, soma-b)
            if u < v:
                linha(u, soma-u, v, soma-v, _LARANJA, 2)

    # Leitura em relação ao centro do fuste, +Y para cima.
    # Em fustes extensos, manter todas as hastes e projeções na janela.
    xx = [x for _,x,_ in hastes] + [t for q in quad for t in q[:2]]
    yy = [y for _,_,y in hastes] + [t for q in quad for t in q[2:]]
    def janela(v, limite):
        a, b = min(v), max(v)
        return min(a, max(-limite,a-660)), max(b, min(limite,b+660))
    x0,x1 = janela(xx,bx)
    y0,y1 = janela(yy,by)
    parcial = x0 > -bx or x1 < bx or y0 > -by or y1 < by
    escala = min(648/(x1-x0), 590/(y1-y0))
    def x(t):
        return round(491 + (t - (x0+x1)/2)*escala)
    def y(t):
        return round(393 - (t - (y0+y1)/2)*escala)

    texto(21, 38, "Cones de arrancamento", 38, _TINTA, True)
    texto(844, 39, "PLANTA PARCIAL" if parcial else "PLANTA", 26, _VERDE, True, "r")
    linha(21, 72, 844, 72, "#AABFC7", 2)
    draw.rectangle((x(max(-bx,x0)), y(min(by,y1)), x(min(bx,x1)), y(max(-by,y0))),
                   fill=_PALETA[0])
    for a,b,c,d,n,ok in partes:
        r = (x(a),y(d),x(b),y(c))
        if r[0] == r[2] or r[1] == r[3]:
            continue
        if ok:
            draw.rectangle(r, fill=_PALETA[n])
        else:
            hachura(*r)
    for a,b,c,d in quad:
        draw.rectangle((x(a), y(d), x(b), y(c)),outline="#3B7D7A", width=2)
    # Só traçar a borda se corresponder ao limite físico, mesmo com recorte da vista.
    for a in (-bx, bx):
        if x0 <= a <= x1:
            linha(x(a),y(min(by,y1)),x(a),y(max(-by,y0)),_TINTA,6)
    for b in (-by, by):
        if y0 <= b <= y1:
            linha(x(max(-bx,x0)),y(b),x(min(bx,x1)),y(b),_TINTA,6)

    sep = min(max(abs(u-u1), abs(v-v1)) for j,u,v in hastes
              for j1,u1,v1 in hastes if j1 != j)
    raio = min(26, max(14, int(.44 * escala * sep)))
    for j,u,v in hastes:
        ativo = j in ids
        px,py = x(u),y(v)
        cor = _TINTA if ativo else "#667E8B"
        draw.ellipse((px-raio,py-raio,px+raio,py+raio), fill=cor if ativo else _BRANCO,
                     outline=_BRANCO if ativo else cor,width=3)
        texto(px,py-1,str(j),min(raio+4,30),_BRANCO if ativo else cor,True,"m")

    # Orientação e escala gráfica da planta.
    linha(45,182,45,256)
    linha(45,256,117,256)
    draw.polygon(((45,170),(36,193),(54,193)),fill=_TINTA)
    draw.polygon(((130,256),(107,247),(107,265)),fill=_TINTA)
    texto(44,142,"+Y",25,_TINTA,True,"m")
    texto(107,288,"+X",25,_TINTA,True,"m")
    ref = max(t for t in (25,50,100,200,250,500,1000) if escala*t <= 116)
    linha(19,637,19+round(ref*escala),637,_TINTA,5)
    for px in [19,19+round(ref*escala)]:
        linha(px,626,px,646,_TINTA,4)
    texto(19,674,f"{ref} mm",24,_TINTA,True)
    texto(21,737,"Fuste em planta",28,_AZUL)
    texto(844,737,f"{_mm(2*bx)} × {_mm(2*by)} mm",31,_TINTA,True,"r",563)
    linha(21,770,844,770,"#AABFC7",2)
    if g:
        texto(21,820,"Áreas por ponto",27,_AZUL)
        for i in range(1,5):
            l = 260 + (i-1)*64
            draw.rectangle((l,797,l+56,843),fill=_PALETA[i])
            texto(l+28,819,str(i),28,_TINTA if i<3 else _BRANCO,True,"m")
        hachura(532,799,586,842)
        texto(602,820,"Fora do fuste",28,_LARANJA,True)
    else:
        texto(21,820,"Hastes sem tração • sem projeção ativa",29,_AZUL)
    linha(884,10,884,865,"#D1DEE2",2)
    lx, rx = 927, 1693
    def item(y0,nome,val,forte=False,cor=_TINTA):
        texto(lx,y0,nome,30,_TINTA if forte else _AZUL,forte,"l",458)
        texto(rx,y0,val,31,cor,True,"r",295)

    if not g:
        texto(lx,42,"Sem tração nas hastes",37,_TINTA,True)
        linha(lx,75,rx,75,"#AABFC7",2)
        texto(lx,133,"Não há grupo ativo para a análise do cone.",30,_AZUL)
        item(227,"Altura do fuste",_mm(p["h"])+" mm")
        item(291,"Embutimento efetivo",_mm(p["hef"])+" mm")
        for i,(j,_,_) in enumerate(hastes):
            item(420+66*i, f"Tração na haste {j}", "0,00 kN")
    else:
        titulo = "Triagem adicional" if extra else "Grupo principal"
        texto(lx,39,titulo,36,_LARANJA if extra else _TINTA,True)
        texto(rx,40,("Hastes " if len(ids)>1 else "Haste ")+" · ".join(map(str, sorted(ids))),
              29,_TINTA,True,"r",375)
        linha(lx,72,rx,72,"#AABFC7",2)
        item(119,"Embutimento efetivo",_mm(g["hef_mm"])+" mm")
        item(177,"Profundidade de cálculo h′",_mm(g["hef_calc_mm"])+" mm")
        item(235,"Lado por haste • 3h′",_mm(3*g["hef_calc_mm"])+" mm")
        soma = g["n"]*g["ANco_mm2"]
        livre, final = g["uniao_livre_mm2"], g["ANc_mm2"]
        texto(lx,314,"COMPOSIÇÃO DA ÁREA",27,_VERDE,True)
        texto(rx,314,"mm²",28,_VERDE,True,"r")
        linha(lx,343,rx,343,"#AABFC7",2)
        item(385,"Soma das projeções",_fmt(soma))
        for yp, nome, perda in ((442,"Sobreposições",soma-livre),(499,"Recorte nas bordas",livre-final)):
            item(yp,nome,("− " if perda>=.5 else "")+_fmt(max(0.,perda)),False,_LARANJA if perda>=.5 else _AZUL)
        draw.rectangle((lx-10,539,rx+10,605),fill="#E7F4F1")
        item(572,"Área útil projetada",_fmt(final),True,_VERDE)
        item(661,"Tração nas hastes",_fmt(g["T_kN"],2)+" kN")
        item(719,"Resistência do cone",_fmt(g["phi_Ncb_kN"],2)+" kN")
        linha(lx,770,rx,770,"#AABFC7",2)
        texto(lx,820,"Índice da triagem" if extra else "Índice do grupo",34,_TINTA,True)
        texto(rx,820,indice_solda(g["U"]),45,_LARANJA if g["U"]>1 else _TINTA,True,"r",330)
    buffer = BytesIO()
    img.save(buffer, "PNG", dpi=(250,250), compress_level=3)
    return buffer.getvalue()
