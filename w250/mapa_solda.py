"""Leitura elástica da ligação do perfil à placa de base.

As faixas de filete são os intervalos tributários das estações do modelo.
Na penetração total (PT), a distribuição afim de cada parte é lida antes do
máximo transversal. A interação vem de um mesmo ponto, sem somar máximos.
O pico local da projeção Q4 aparece à parte como diagnóstico.
"""
from io import BytesIO
from math import hypot, isclose, isfinite, ceil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from matplotlib import get_data_path

from .vistas import _medidas, _perfil, fmt

_INK, _TEAL, _RUST = "#132F41", "#006B67", "#B64D20"
_MUTED, _GRID, _BLUE = "#425F70", "#D4E1E6", "#2059A5"
_BANDS = ("#A4D4E5", "#42A2B6", "#006368", "#E5A13A", "#B5411B")
_ALMA = {"AlmaE", "AlmaD"}
_MESAS = {"ExtS", "IntSD", "IntSE", "ExtN", "IntND", "IntNE"}
_PT = {"Mesa S", "Mesa N"}


def _f(x, casas=3):
    return f"{x:.{casas}f}".replace(".", ",")


def _indice(u):
    # Evitar que duas situações em lados distintos do limite apareçam iguais.
    if u != 1 and round(u, 3) == 1:
        if round(u, 6) == 1:
            return "< 1" if u < 1 else "> 1"
        return _f(u, 6)
    return _f(u)


def _cor(u):
    return _BANDS[4 if u > 1 else min(3, int(u * 4))]


def _partes(obj):
    return (obj.get("penetracao") or {}).get("partes", [])


def selecoes(obj):
    """Nomes das regiões fundidas e cordões disponíveis para a interface."""
    return [p["nome"] for p in _partes(obj)] + [c["cordao"] for c in obj.get("cordoes", [])]


def critico(obj):
    """Maior índice local ou de PT, inclusive quando nenhum ultrapassa 1."""
    itens = [(p["nome"], p["Umax"]) for p in _partes(obj)]
    itens += [(c["cordao"], c["Utracao"]) for c in obj.get("cordoes", [])]
    if not itens:
        raise ValueError("Faltam os resultados das soldas.")
    return max(itens, key=lambda x: x[1])[0]


def _leitura(obj, cordao=None):
    # Em cada cordão, s aumenta em +X nas mesas e em +Y na alma.
    r = obj["resumo"]
    escolhido = r.get("cordao") if cordao is None else cordao
    dados = {c["cordao"]: c for c in obj["cordoes"]}
    modo = r.get("solda", "filetes")
    esperados = {"filetes": _ALMA | _MESAS, "mista": _ALMA}.get(modo)
    if escolhido not in dados or set(dados) != esperados or len(obj["cordoes"]) != len(dados):
        raise ValueError("Conjunto de filetes ou seleção incompatível com a seção I/H.")
    estacoes = obj["estacoes"]
    if len(estacoes) != r["n_est"] or any(e["cordao"] not in dados for e in estacoes):
        raise ValueError("Conjunto incompleto de estações do MEF.")
    faixas = {}
    for nome, c in dados.items():
        e = [v for v in estacoes if v["cordao"] == nome]
        L = c["compr_mm"]
        if (len(e) < 2 or abs(e[0]["s"]) > 1e-7 or abs(e[-1]["s"]-L) > 1e-6
                or not isclose(max(v["Uq"] for v in e), c["Uq"], abs_tol=1e-7)
                or not isclose(max(v["Umax"] for v in e), c["Utracao"], abs_tol=1e-7)):
            raise ValueError(f"Extensão ou pico inconsistente em {nome}.")
        limites = [0.] + [(a["s"]+b["s"])/2 for a, b in zip(e, e[1:])] + [L]
        dx, dy = (0, 1) if nome.startswith("Alma") else (1, 0)
        for j, v in enumerate(e):
            if (not all(isfinite(v[k]) for k in ("Uq", "Umax", "s", "x", "y", "Ltrib"))
                    or v["Uq"] < 0 or v["Umax"] < v["Uq"]-1e-7
                    or (j and v["s"] <= e[j-1]["s"])
                    or abs(limites[j+1]-limites[j]-v["Ltrib"]) > 1e-6
                    or abs(e[0]["x"]+dx*v["s"]-v["x"]) > 1e-6
                    or abs(e[0]["y"]+dy*v["s"]-v["y"]) > 1e-6):
                raise ValueError(f"Faixa tributária inconsistente em {nome}.")
        faixas[nome] = (e, limites)
    # Mantém o formato usado para a curva linear. Todos os valores são elásticos.
    detalhe = dict(dados[escolhido], Ulinha=dados[escolhido]["Uq"])
    return dados, faixas, detalhe, [v["Uq"] for v in faixas[escolhido][0]]


def _faixas_pt(parte):
    """Máximos transversais independentes para uma mesma posição longitudinal."""
    alma = parte["nome"] == "Alma"
    L = parte["comprimento_mm"]
    if not isfinite(L) or L<=0:
        raise ValueError("Extensão inválida para a região fundida.")
    est = parte["estacoes"]
    if not est:
        raise ValueError("As estações da penetração total não estão disponíveis.")
    grupos = {}
    for ponto in est:
        x, y = ponto["x_mm"], ponto["y_mm"]
        s = (y if alma else x) + L / 2
        u = ponto["Umax"]
        un = ponto["Un"] if "Un" in ponto else abs(ponto["sigma_MPa"])/(250./1.1)
        uv = ponto["Uv"] if "Uv" in ponto else abs(ponto["tau_MPa"])/(.6*250./1.1)
        if (not all(map(isfinite, (x, y, u, un, uv))) or min(u, un, uv) < 0
                or not isclose(hypot(un, uv), u, abs_tol=1e-7)):
            raise ValueError("Índices locais inválidos na penetração total.")
        g = grupos.setdefault(round(s, 7), dict(s=s, Un=0., Uv=0., Umax=0.))
        for k, v in [("Un", un), ("Uv", uv), ("Umax", u)]:
            g[k] = max(g[k], v)
    e = sorted(grupos.values(), key=lambda a: a["s"])
    if (len(e) < 2 or abs(e[0]["s"]) > 1e-6 or abs(e[-1]["s"]-L) > 1e-6 or
            any(not isclose(max(a[k] for a in e), parte[k], abs_tol=1e-7)
                for k in ("Un", "Uv", "Umax"))):
        raise ValueError("Extensão ou máximos incompatíveis com a seção fundida.")
    return e, [0.] + [(a["s"]+b["s"])/2 for a, b in zip(e, e[1:])] + [L]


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


def _planta(t, dados, faixas, escolhido, partes, geo):
    """Faixas por comprimento ao lado do perfil nos filetes e sobre a seção na PT."""
    t.texto(310, 45, "Soldas em planta", 35, _INK, True)
    legenda = "Máximos de Uloc" if not partes else (
        "Máximos de Uloc e da PT afim" if dados else "Máximos da interação afim")
    t.texto(310, 88, legenda, 27, _MUTED)

    perna = max((v["perna"] for n,v in dados.items() if n.startswith("Ext")),default=0.)
    escala = min(251/(geo.ye+perna), 143/geo.xf)
    def xy(x, y):
        return 310 + escala*x, 428 - escala*y

    contorno = _perfil(geo)
    t.d.polygon([(2*u, 2*v) for u, v in (xy(x, y) for x, y in contorno)], "#E4EBF0")
    t.linha([xy(x, y) for x, y in contorno+[contorno[0]]], "#8AA3B2")

    for nome, (est, bordas) in faixas.items():
        if nome in partes:
            # A cor cobre somente a face ligada. A espessura é desenhada em escala.
            if nome == "Alma":
                x, y, tx, ty, nx, ny, d = -geo.xw, -geo.ya, 0, 1, 1, 0, geo.tw
            else:
                x, y, tx, ty, nx, ny, d = -geo.xf, geo.yi if nome=="Mesa N" else -geo.ye, 1, 0, 0, 1, geo.tf
        else:
            d = dados[nome]["perna"]
            x, y = est[0]["x"], est[0]["y"]
            if nome in _ALMA:
                tx, ty, nx, ny = 0, 1, (1 if x>0 else -1), 0
            else:
                tx, ty, nx, ny = 1, 0, 0, (1 if y>0 else -1)*(1 if nome.startswith("Ext") else -1)
        for e, a, b in zip(est, bordas, bordas[1:]):
            p, q = xy(x+tx*a, y+ty*a)
            u, v = xy(x+tx*b+nx*d, y+ty*b+ny*d)
            t.ret(min(p, u), min(q, v), max(p, u), max(q, v), _cor(e["Umax"]))

    for nome, (est, _) in faixas.items():
        sel = nome == escolhido
        u = max(p["Umax"] for p in est)
        cor = _RUST if u > 1 else _INK
        if nome.startswith(("Ext", "Mesa")):
            norte = nome.endswith("N")
            y = 139 if norte else 717
            h = geo.ye + (dados[nome]["perna"] if nome in dados else 0)
            t.linha([(310, y+(23 if norte else -23)), (310, xy(0, h if norte else -h)[1])], _MUTED)
            if sel:
                t.ret(144, y-24, 476, y+24, _INK, 10)
            texto = ("PT · " if nome in partes else "") + nome + "   " + _indice(u)
            t.texto(310, y, texto, 25 if len(texto)>17 else 29, "white" if sel else cor, True)
            continue
        sinal = 1 if nome.endswith("D") else -1
        cx = 310 + 226*sinal
        if nome.startswith("Int"):
            sy = 1 if nome[3] == "N" else -1
            cy = 428 - 147*sy
            xmeio = (est[0]["x"]+est[-1]["x"])/2
            tgt = xy(xmeio, sy*(geo.yi-dados[nome]["perna"]))
            yref = 428-sy*min(147, max(0, abs(tgt[1]-428)-15))
            caminho = [(cx-sinal*67, cy), (cx-sinal*75, yref), (tgt[0], yref), tgt]
        else:
            cy = 428
            h = geo.xw + (dados[nome]["perna"] if nome in dados else 0)
            caminho = [(cx-sinal*67, cy), xy(sinal*h, 0)]
        t.linha(caminho, "#77909E")
        if sel:
            t.ret(cx-72, cy-42, cx+72, cy+42, _INK, 10)
        t.texto(cx, cy-17, "PT · Alma" if nome == "Alma" else nome,
                24 if nome == "Alma" else 27, "white" if sel else _MUTED, True)
        t.texto(cx, cy+17, _indice(u), 22 if len(_indice(u))>6 else 29, "white" if sel else cor, True)

    if escolhido in partes:
        p = partes[escolhido]
        x, y = xy(p["x_mm"], p["y_mm"])
    else:
        p = max(faixas[escolhido][0], key=lambda a: a["Umax"])
        x, y = xy(p["x"], p["y"])
    for raio, cor in [(10, "white"), (8, _INK), (4, "white")]:
        t.ponto(x, y, raio, cor)

    t.linha([(520, 138), (520, 192), (574, 192)], _MUTED, 3)
    t.linha([(511, 150), (520, 137), (529, 150)], _MUTED, 3)
    t.linha([(562, 183), (575, 192), (562, 201)], _MUTED, 3)
    t.texto(520, 116, "+Y", 23, _MUTED, True)
    t.texto(601, 192, "+X", 23, _MUTED, True)
    for i, cor in enumerate(_BANDS):
        x = 42 + i*108
        t.ret(x, 773, x+107, 794, cor)
        if i < 4:
            t.texto(x, 821, _f(.25*i, 2), 24, _MUTED)
    t.texto(438, 821, "1,00", 24, _MUTED, False, "lm")
    t.texto(582, 821, "> 1", 24, _RUST, True, "rm")


def _grafico(t, escolhido, faixas, dados, partes):
    est, limites = faixas[escolhido]
    L = limites[-1]
    pico = max(est, key=lambda e:e["Umax"])
    pt = escolhido in partes
    alma = escolhido.startswith("Alma")
    if pt:
        p = partes[escolhido]
        s_crit = (p["y_mm"] if alma else p["x_mm"]) + L/2
        pico = min(est, key=lambda e: abs(e["s"]-s_crit))
        if (not isclose(pico["s"], s_crit, abs_tol=1e-6)
                or not isclose(pico["Umax"], p["Umax"], abs_tol=1e-7)):
            raise ValueError("Posição do máximo afim incompatível com as estações.")
        titulo = "Penetração total"
        subtitulo = "Distribuição afim por parte da seção   •   máximos por estação"
        curvas = [("Un", _BLUE, "Normal"), ("Uv", "#79619B", "Corte"), ("Umax", _TEAL, "Interação")]
        destaques = [("Máx. normal", _indice(p["Un"]), _BLUE),
                     ("Máx. corte", _indice(p["Uv"]), "#79619B"),
                     ("Interação", _indice(p["Umax"]), _TEAL)]
        rodape = f"Máximo afim em X = {_f(p['x_mm'], 2)} mm   •   Y = {_f(p['y_mm'], 2)} mm"
    else:
        c = dados[escolhido]
        titulo = f"Filete de {fmt(c['perna'], 3)} mm"
        subtitulo = "Índices elásticos por estação ao longo do cordão"
        curvas = [("Uq", _BLUE, "Uq por comprimento"), ("Umax", _TEAL, "Uloc na garganta")]
        destaques = [("Pico de Uq", _indice(c["Uq"]), _BLUE),
                     ("Pico de Uloc", _indice(c["Utracao"]), _TEAL),
                     ("qRd (kN/mm)", _f(c["qrd_kN_mm"]), _INK)]
        rodape = (f"Pico de Uq em s = {_f(c['pos_mm'], 2)} mm   •   "
                  f"Uloc em s = {_f(pico['s'], 2)} mm")
    t.texto(674, 45, escolhido+"   /   "+titulo, 35, _INK, True, "lm")
    t.texto(674, 90, subtitulo, 27, _MUTED, False, "lm")
    for x, (_, cor, label) in zip([674, 903, 1082, 1370] if pt else [674, 1084, 1452],
                                  curvas + [(None, _RUST, "Ref. 1,00")]):
        t.linha([(x,158), (x+43,158)], cor, 5)
        if cor == _TEAL:
            t.ponto(x+21, 158, 7, cor)
        t.texto(x+55, 158, label, 27, cor, True, "lm")

    left, right = 768, 1648
    bottom, top = 558, 223
    u = pico["Umax"]
    passo = max(.25, ceil(u*4/6)/4)
    ymax = max(1.25, ceil(u*1.07/passo)*passo)
    def xx(s):
        return left + (right-left)*s/L
    def yy(v):
        return bottom - (bottom-top)*v/ymax
    for j in range(round(ymax/passo)+1):
        v = j*passo
        t.linha([(left, yy(v)), (right, yy(v))])
        t.texto(left-18, yy(v), _f(v, 2), 26, _MUTED, False, "rm")
    for j in range(5):
        s = L*j/4
        t.linha([(xx(s), top), (xx(s), bottom)], _GRID, 1)
        t.texto(xx(s), bottom+34, _f(s, 1), 26, _MUTED)
    t.linha([(left, top), (left, bottom), (right, bottom)], "#92AAB5", 2)
    for x in range(left, right, 28):
        t.linha([(x, yy(1.)), (min(x+17, right), yy(1.))], _RUST, 4)
    for chave, cor, _ in curvas:
        if pt:
            pontos = [(xx(e["s"]), yy(e[chave])) for e in est]
        else:
            pontos = [(xx(s), yy(e[chave])) for i, e in enumerate(est) for s in limites[i:i+2]]
        t.linha(pontos, cor, 4 if chave=="Umax" else 5)
    for e in est:
        t.ponto(xx(e["s"]), yy(e["Umax"]), 4, _TEAL)
    for raio, cor in [(13, "white"), (10, _TEAL), (4, "white")]:
        t.ponto(xx(pico["s"]), yy(u), raio, cor)
    sentido = "+Y" if alma else "+X"
    nome = "da região fundida" if pt else "do cordão"
    t.texto(1203, 644, f"Distância ao início {nome} em {sentido} (mm)", 27, _INK)
    local = pt and p.get("U_pico_pt") is not None
    t.ret(668, 678 if local else 694, 1674, 842, "#F0F5F7", 12)
    for x, (label, value, cor) in zip([838, 1171, 1504], destaques):
        t.texto(x, 702 if local else 724, label, 26, _MUTED)
        t.texto(x, 741 if local else 769, value, 36, cor, True)
    t.texto(1171, 783 if local else 815, rodape, 25, _RUST if u > 1 else _MUTED)
    if local:
        texto = (f"Pico local Q4 (diagnóstico)   {_indice(p['U_pico_pt'])}   •   "
                 f"X = {_f(p['x_pico_pt_mm'], 2)} mm   •   Y = {_f(p['y_pico_pt_mm'], 2)} mm")
        t.texto(1171, 818, texto, 23, _MUTED)


def figura(obj, anc, cordao=None):
    """Mapa PNG dos filetes e das regiões de solda com penetração total."""
    escolhido = critico(obj) if cordao is None else cordao
    modo = obj["resumo"].get("solda", "filetes")
    partes = {p["nome"]: p for p in _partes(obj)}
    esperadas = {"filetes": set(), "mista": _PT, "total": _PT | {"Alma"}}
    if (escolhido not in selecoes(obj) or set(partes) != esperadas.get(modo)
            or len(partes) != len(_partes(obj))):
        raise ValueError("Seleção ou região de solda incompatível com a seção I/H.")
    if modo == "total":
        if obj.get("cordoes") or obj.get("estacoes"):
            raise ValueError("O modo de penetração total não admite filetes.")
        dados, faixas = {}, {}
    else:
        dados, faixas, _, _ = _leitura(obj, "AlmaE" if escolhido in partes else escolhido)
    geo = _medidas(obj)
    for nome, p in partes.items():
        if not isclose(p["comprimento_mm"], 2*geo.ya if nome=="Alma" else geo.bf, abs_tol=1.e-6):
            raise ValueError("Comprimento fundido incompatível com o perfil.")
        faixas[nome] = _faixas_pt(p)
    t = _Tela()
    _planta(t, dados, faixas, escolhido, partes, geo)
    t.linha([(630, 18), (630, 842)])
    _grafico(t, escolhido, faixas, dados, partes)
    return t.png()
