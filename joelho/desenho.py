"""Prancha de conferência da ligação de topo. Todas as dimensões físicas em mm."""

from dataclasses import replace
from functools import lru_cache
from io import BytesIO
from math import atan, atan2, cos, degrees, hypot, pi, sin

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Polygon

AZUL = "#17384D"
ACO = "#A7BFCD"
ALMA = "#E5EFF3"
COTA = "#405E6C"
EIXO = "#688694"
REGUA = "#C7D7DF"
CHAPA = "#FFD998"
BORDA = "#99480B"
MESA = "#007564"
WEB = "#5751B3"
FORA = "#B83227"
L, H = 1300, 665


def _f(n):
    return f"{n:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def _transformar(x, y, k, a=0):
    """Rotação rígida da viga sobre a origem no eixo do pilar."""
    c, s = k * cos(a), k * sin(a)
    return lambda u, v: (x + c * u - s * v, y + s * u + c * v)


def _contorno(perfil):
    """Contorno da seção I, com raios de concordância tangentes."""
    r = perfil.r
    w, f, d = perfil.tw / 2, perfil.bf / 2, perfil.d / 2
    h = d - perfil.tf
    q = [(w + r * (1 - cos(t * pi / 24)), h - r * (1 - sin(t * pi / 24))) for t in range(13)]
    q += [(f, h), (f, d)]
    topo = q + [(-x, y) for x, y in reversed(q)]
    return topo + [(x, -y) for x, y in reversed(topo)]


class _Folha:
    def __init__(self):
        # As unidades do desenho coincidem com pontos tipográficos. Não usa
        # pyplot nem o backend global da interface ou das outras sessões.
        self.fig = Figure(figsize=(L / 72, H / 72), dpi=144, facecolor="white")
        self.ax = self.fig.add_axes([0, 0, 1, 1], xlim=(0, L), ylim=(0, H))
        self.ax.set_axis_off()

    def linha(self, p, q, cor=AZUL, esp=1.5, tracejado=False):
        self.ax.plot(
            *zip(p, q),
            color=cor,
            lw=esp,
            zorder=3,
            solid_capstyle="butt",
            ls=(0, (10, 4, 2, 4)) if tracejado else "-",
        )

    def pol(self, pontos, cor, borda=AZUL, esp=1.4):
        self.ax.add_patch(
            Polygon(pontos, closed=True, fc=cor, ec=borda, lw=esp, joinstyle="miter", zorder=3)
        )

    def texto(self, x, y, valor, tam=20, cor=AZUL, alin="center", negrito=False, ang=0):
        self.ax.text(
            x,
            y,
            valor,
            fontsize=tam,
            fontfamily="DejaVu Sans",
            ha=alin,
            va="center",
            color=cor,
            rotation=ang,
            zorder=5,
            fontweight="bold" if negrito else "normal",
            parse_math=False,
        )

    def cota(self, a, b, dist, legenda, fundo=False):
        """Cota paralela a AB. Distância positiva para a esquerda de AB."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = hypot(dx, dy)
        if l < 0.5:
            return
        u, v = dx / l, dy / l
        s = 1 if dist > 0 else -1

        def ponto(x, y):
            return a[0] + u * x - v * y, a[1] + v * x + u * y

        for x in (0, l):
            self.linha(ponto(x, 4 * s), ponto(x, dist + 8 * s), EIXO, 1)
            self.linha(ponto(x - 4, dist - 5), ponto(x + 4, dist + 5), COTA, 1.8)
        self.linha(ponto(-6, dist), ponto(l + 6, dist), COTA, 1.2)
        if fundo:
            r = len(legenda) * 6.3
            self.pol(
                [ponto(l / 2 + x, dist + y * s) for x, y in [(-r, 3), (r, 3), (r, 28), (-r, 28)]],
                ALMA,
                ALMA,
                0,
            )
        self.texto(*ponto(l / 2, dist + 16 * s), legenda, 19, COTA, negrito=True, ang=degrees(atan2(v, u)))

    def titulo(self, x, t, fim, sub):
        self.texto(x, H - 34, t, 23, alin="left", negrito=True)
        self.texto(fim, H - 34, sub, 18, COTA, "right")

    def legenda(self, x, y, cor, txt):
        self.linha((x, y), (x + 27, y), cor, 5)
        self.texto(x + 39, y, txt, 19, cor, "left", True)

    def png(self):
        out = BytesIO()
        FigureCanvasAgg(self.fig).print_png(out, pil_kwargs={"optimize": True})
        return out.getvalue()


def _elevacao(f, p, a):
    v, col = p.viga, p.pilar
    f.titulo(18, "Elevação", 478, f"i = {_f(p.i)} %   ·   {_f(degrees(a))}°")
    # O balanço parte da interseção do eixo do pilar com a face inferior.
    largura = col.d / cos(a)
    base = max(v.d, largura)
    esq = -largura / 2 - 0.51 * base
    limite = largura / 2 + 0.96 * base
    direita = min(limite, p.balanco)
    interromper = p.balanco > limite
    fim = max(direita, largura / 2)
    altura = max(0.62 * base, 0.5 * abs(p.i / 100) * col.d + 0.29 * base)
    tr = _transformar(0, 0, 1, a)
    pontos = [tr(x, y) for x in (esq, fim) for y in (0, v.d)]
    pontos += [(-col.d / 2, -altura), (col.d / 2, -altura)]
    xs, ys = zip(*pontos)
    k = min(430 / (max(xs) - min(xs)), 312 / (max(ys) - min(ys)))
    x0 = 248 - k * (min(xs) + max(xs)) / 2
    y0 = 382 - k * (min(ys) + max(ys)) / 2
    q = _transformar(x0, y0, k, a)
    z = _transformar(x0, y0, k)
    t = p.i / 100
    h = col.d / 2

    def pilar(u, w, cor):
        f.pol([z(u, -altura), z(w, -altura), z(w, w * t), z(u, u * t)], cor)

    pilar(-h, h, "#F4F8FA")
    for x in (-h, h - col.tf):
        pilar(x, x + col.tf, ACO)
    f.linha(z(0, -altura - 5 / k), z(0, 0), EIXO, 1.2, True)

    def ret(u, w, inf, sup, cor, borda=AZUL):
        f.pol([q(u, inf), q(w, inf), q(w, sup), q(u, sup)], cor, borda)

    ret(esq, direita, 0, v.d, ALMA)
    ret(esq, direita, 0, v.tf, ACO)
    ret(esq, direita, v.d - v.tf, v.d, ACO)
    # Chapa perpendicular à viga. Faces externas alinhadas com as faces
    # externas das mesas do pilar no corte inclinado.
    if p.enrijecer:
        for u in (-largura / 2, largura / 2 - p.t):
            fora = u + p.t > direita + 1e-8
            ret(u, u + p.t, v.tf, v.d - v.tf, "#FFE3DE" if fora else CHAPA, FORA if fora else BORDA)
    f.linha(q(esq - 8 / k, v.d / 2), q(direita + 8 / k, v.d / 2), EIXO, 1, True)
    f.linha(q(0, 0), q(0, v.d), EIXO, 1, True)
    # No alçado, destacar as projeções dos trechos soldados, sem atribuir
    # cordão contínuo ao raio de concordância entre mesa e alma.
    for x in (-h, h):
        f.linha(q(x / cos(a), 0), q((x - col.tf * (1 if x > 0 else -1)) / cos(a), 0), MESA, 4)
    reta = (h - col.tf - col.r) / cos(a)
    f.linha(q(-reta, 0), q(reta, 0), WEB, 3.5)
    if direita < largura / 2:
        f.linha(q(direita, 0), q(largura / 2, 0), FORA, 4)
    # Interrupções de desenho nos trechos sem extremidade visível.
    for x in [esq] + ([direita - 0.2 * base] if interromper else []):
        if x == esq:
            f.linha(q(x, -10 / k), q(x, v.d + 10 / k), AZUL, 2)
        else:
            for j in (-1, 1):
                f.linha(q(x + 5 * j / k, 0), q(x + 5 * j / k, v.d), "white", 11)
                f.linha(q(x + 5 * j / k, -7 / k), q(x + 5 * j / k, v.d + 7 / k), AZUL, 1.5)
    f.linha(z(-h - 10 / k, -altura), z(h + 10 / k, -altura), AZUL, 2)
    f.cota(q(0, v.d), q(direita, v.d), 22, "B = " + _f(p.balanco))
    f.cota(z(-h, -altura), z(h, -altura), -24, "d = " + _f(col.d))
    entre = largura - p.t
    if p.enrijecer and (entre - p.t) * k > 113 and (v.d - 2 * v.tf) * k > 110 and direita >= largura / 2:
        f.cota(
            q(-entre / 2, v.d - v.tf), q(entre / 2, v.d - v.tf), -0.2 * (v.d - 2 * v.tf) * k, _f(entre), True
        )
    f.texto(18, 133, "Viga", 19, COTA, "left")
    f.texto(108, 133, v.nome.replace(" x ", " × "), 20, AZUL, "left", True)
    f.texto(18, 96, "Pilar", 19, COTA, "left")
    f.texto(108, 96, col.nome.replace(" x ", " × "), 20, AZUL, "left", True)
    if direita < largura / 2:
        f.texto(18, 59, "Balanço insuficiente para o pilar", 18, FORA, "left", True)
    elif p.balanco < largura / 2 + p.dm:
        f.texto(18, 59, "Balanço insuficiente para o filete", 18, FORA, "left", True)
    elif interromper:
        f.texto(18, 59, "Balanço com interrupção gráfica", 18, COTA, "left")
    else:
        f.texto(18, 59, "B medido na inclinação da viga", 18, COTA, "left")


def _transversal(f, p):
    v = p.viga
    f.titulo(514, "Seção da viga", 856, "4 chapas" if p.enrijecer else "Sem chapas")
    h, w, d = v.d / 2 - v.tf, v.tw / 2, v.d / 2
    b = v.bf / 2
    limite = max(b, w + p.b) if p.enrijecer else b
    k = min(229 / (2 * limite), 310 / v.d)
    q = _transformar(684, 380, k)
    f.pol([q(x, y) for x, y in _contorno(v)], ACO)
    f.linha(q(0, -d - 10 / k), q(0, d + 10 / k), EIXO, 1, True)
    if p.enrijecer:
        recorte = min(p.c, p.b, h)
        for s in (-1, 1):
            # Os dois recortes liberam a concordância do perfil laminado.
            cantos = [(0, -h + recorte), (recorte, -h), (p.b, -h), (p.b, h), (recorte, h), (0, h - recorte)]
            f.pol([q(s * (w + x), y) for x, y in cantos], CHAPA, BORDA)
            f.linha(q(s * w, -h + recorte), q(s * w, h - recorte), BORDA, 3)
            for y in (-h, h):
                f.linha(q(s * (w + recorte), y), q(s * (w + p.b), y), BORDA, 3)
        f.cota(q(w, -h), q(w + p.b, -h), -22 - v.tf * k, "b = " + _f(p.b))
        f.legenda(514, 133, BORDA, f"CH {_f(p.t)}   ·   {_f(p.b)} × {_f(2 * h)}")
        invalido = p.c >= min(h, p.b) or p.c < v.r
        f.texto(514, 96, f"Recorte {_f(p.c)} × {_f(p.c)} a 45°", 19, FORA if invalido else COTA, "left")
        if invalido:
            f.texto(514, 59, "Rever recortes da chapa", 18, FORA, "left", True)
        elif w + p.b > b:
            f.texto(514, 59, "Chapa além da mesa", 18, FORA, "left", True)
        else:
            f.texto(514, 59, f"Filete duplo de {_f(p.de)} mm", 19, COTA, "left")
    else:
        f.texto(514, 133, "Sem enrijecedores", 19, AZUL, "left", True)
        f.texto(514, 96, f"Mesas {_f(v.bf)} × {_f(v.tf)}", 19, COTA, "left")
        f.texto(514, 59, f"Alma {_f(v.tw)}   ·   Raio {_f(v.r)}", 19, COTA, "left")
    f.cota(q(-b, d), q(b, d), 22, _f(v.bf))
    f.cota(q(-b, -d), q(-b, d), 22 + k * (limite - b), _f(v.d))
    f.cota(q(b, -h), q(b, h), -22 - k * (limite - b), _f(2 * h))


def _corte(f, p, a):
    col = p.pilar
    f.titulo(894, "Soldas do pilar", 1281, "Plano de corte")
    # Planta rebatida no plano da união. Só as dimensões paralelas à viga
    # são ampliadas por sec(a). As cotas representam comprimentos reais.
    c = cos(a)
    h, b, w = col.d / 2, col.bf / 2, col.tw / 2
    u = h - col.tf
    k = min(292 * c / col.d, 285 / max(p.viga.bf, col.bf))
    q = _transformar(1073, 382, k)
    vp = p.viga.bf / 2
    for y in (-vp, vp):
        f.linha(q(-h / c - 14 / k, y), q(h / c + 14 / k, y), EIXO, 1, True)
    f.pol([q(y / c, x) for x, y in _contorno(col)], ACO)
    for s in (-1, 1):
        for x, inicio in [(s * h / c, 0), (s * u / c, w + col.r)]:
            for j in (-1, 1):
                cor = FORA if x > p.balanco else MESA
                f.linha(q(x, j * inicio), q(x, j * b), cor, 4)
                if b > vp:
                    f.linha(q(x, j * max(vp, inicio)), q(x, j * b), FORA, 4)
        reta = (u - col.r) / c
        f.linha(q(-reta, s * w), q(reta, s * w), WEB, 4)
        if reta > p.balanco:
            f.linha(q(p.balanco, s * w), q(reta, s * w), FORA, 4)
    f.cota(q(-h / c, b), q(h / c, b), 21 + k * (max(vp, b) - b), _f(2 * h / c))
    f.cota(q(h / c, -b), q(h / c, b), -26, _f(2 * b))
    f.cota(
        q(-(u - col.r) / c, -w), q((u - col.r) / c, -w), -k * (max(vp, b) - w) - 21, _f(2 * (u - col.r) / c)
    )
    f.legenda(894, 133, MESA, f"Mesas   ·   perna {_f(p.dm)} mm")
    f.legenda(894, 96, WEB, f"Alma   ·   perna {_f(p.da)} mm")
    if b > vp or h / c > p.balanco:
        f.legenda(894, 59, FORA, "Fora da mesa da viga")
    else:
        f.linha((894, 59), (921, 59), EIXO, 1, True)
        f.texto(933, 59, "Bordas da mesa da viga", 18, COTA, "left")


def desenhar(p) -> bytes:
    """Gera a mesma prancha para interface, catálogo e memória em Word."""
    # A prancha não contém identificação do projeto ou valores de ações.
    return _png(replace(p, casos=()))


@lru_cache(maxsize=8)
def _png(p):
    a = atan(p.i / 100)
    f = _Folha()
    for x in (497, 874):
        f.linha((x, 38), (x, H - 17), REGUA, 1.2)
    for y in (H - 63, 166):
        f.linha((16, y), (L - 16, y), REGUA, 1.2)
    _elevacao(f, p, a)
    _transversal(f, p)
    _corte(f, p, a)
    f.texto(L / 2, 17, "Cotas em mm   ·   Escalas independentes   ·   Cordões indicados por cor", 17, COTA)
    return f.png()
