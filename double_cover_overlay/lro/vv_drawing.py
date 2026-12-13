"""Duas talas a 90° entre vigas. Geometria em mm, textos e margens em pontos."""

from io import BytesIO
from math import cos, pi, sin

from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Polygon, Rectangle

from .double_cover_drawing import (
    COVER,
    FIN,
    INK,
    WELD,
    _dim,
    _leader,
    _line,
    _mm,
    _panel,
    _rect,
)
from .models import DIAMETERS

STIFF = '#baa9d1'
STIFF_WELD = '#693e85'
PROJECTION = '#72869a'
STEEL = '#a3afb9'


def _span(ax, left, right, y1, y2, level, label, unit, side):
    """Linha de cota horizontal com chamadas independentes das peças."""
    for x, origin in ((left, y1), (right, y2)):
        _line(ax, [x, x], [origin, level+side*2*unit], lw=.55)
    _dim(ax, left, level, right, level, label, side)


def _beam_edge(xb, far, half, depth, length, radius, sign):
    """Contorno da ponta da apoiada, com arco tangente à face do recorte."""
    if depth <= 0 or length <= 0:
        return [(xb, sign*half), (far, sign*half)]
    end = xb+length
    y = half-depth
    r = max(0., min(radius, depth, length))
    points = [(xb, sign*y)]
    if r:
        for i in range(17):
            a = pi/2*i/16
            points.append((end-r+r*sin(a), sign*(y+r-r*cos(a))))
    else:
        points.append((end, sign*y))
    return points+[(end, sign*half), (far, sign*half)]


def _principal(ax, c, rear, top):
    s = c.support
    bottom = top-s.d
    _rect(ax, -s.tw, bottom+s.tf, s.tw, s.d-2*s.tf, STEEL)
    for y in (top-s.tf, bottom):
        _rect(ax, rear, y, s.bf, s.tf)
    if c.stiffener_t > 0:
        # Recortes junto à concordância da alma. Folga na borda livre.
        left, right = rear+c.clearance, -s.tw
        low, high = bottom+s.tf, top-s.tf
        if left < right:
            a = min(c.corner_clip, right-left, (high-low)/2)
            points = [(left, low), (right-a, low), (right, low+a),
                      (right, high-a), (right-a, high), (left, high)]
            ax.add_patch(Polygon(points, facecolor=STIFF, edgecolor=INK, lw=.85))
            if c.weld_stiffener_column > 0:
                _line(ax, [right, right], [low+a, high-a], STIFF_WELD, 2.4,
                      solid_capstyle='butt')
                for y in (low, high):
                    _line(ax, [left, right-a], [y, y], STIFF_WELD, 2.4,
                          solid_capstyle='butt')


def _elevation(fig, c, rear, far):
    # Coordenadas locais: origem à meia altura da apoiada, ordenada para cima.
    # Na convenção de entrada, y cresce para baixo desde o topo da principal.
    d = c.beam.d/2
    top = c.offset+d
    bottom = top-c.support.d
    h = c.hp/2
    lf, xb = c.fin_length, c.fin_length+c.gap
    start, stop = lf-2*c.edge_x, xb+2*c.edge_x
    high, low = max(top, d, h), min(bottom, -d, -h)
    ax, u = _panel(fig, 10, 'ELEVAÇÃO · PRINCIPAL EM CORTE',
                   min(start, rear), far, (high-low)/2, (41, 62, 65, 46))
    ax.set_ylim(*(v+(high+low)/2 for v in ax.get_ylim()))
    _principal(ax, c, rear, top)
    _rect(ax, 0, -h, lf, c.hp, FIN)
    _line(ax, [0, 0], [-h, h], WELD, 2.7, solid_capstyle='butt')
    upper = _beam_edge(xb, far, d, c.cope_top, c.cope_length, c.cope_r, 1)
    lower = _beam_edge(xb, far, d, c.cope_bottom, c.cope_length, c.cope_r, -1)
    ax.add_patch(Polygon(upper+lower[::-1], facecolor='#f4f6f7', edgecolor=INK, lw=1))
    for y, cut in ((d-c.beam.tf, c.cope_top), (-d, c.cope_bottom)):
        x = xb+c.cope_length if cut > 0 else xb
        _rect(ax, x, y, far-x, c.beam.tf)
    _rect(ax, start, -h, c.cover_length, c.hp, COVER)
    for x in (lf, xb):
        _line(ax, [x, x], [-h, h], ls='--', lw=.7)
    outer = (c.n-1)*c.pitch/2
    for x in (lf-c.edge_x, xb+c.edge_x):
        for i in range(c.n):
            y = i*c.pitch-outer
            ax.add_patch(Circle((x, y), c.dh/2, facecolor='white', edgecolor=INK, lw=.9))
            mark = c.dh*.18
            _line(ax, [x-mark, x+mark], [y, y], lw=.5)
            _line(ax, [x, x], [y-mark, y+mark], lw=.5)
    # Três faixas de cotas verticais, separadas das chamadas horizontais.
    for y in (top, bottom):
        _line(ax, [rear, rear-21*u], [y, y], lw=.5)
    _dim(ax, rear-19*u, bottom, rear-19*u, top, 'd = '+_mm(c.support.d))
    for sign in (-1, 1):
        _line(ax, [stop, far+44*u], [sign*h]*2, lw=.5)
        _line(ax, [xb+c.edge_x+c.dh/2, far+24*u], [sign*outer]*2, lw=.5)
    _dim(ax, far+42*u, -h, far+42*u, h, 'h = '+_mm(c.hp), -1)
    label = f'{c.n-1} × {_mm(c.pitch)}' if c.n > 2 else 'p = '+_mm(c.pitch)
    _dim(ax, far+22*u, -outer, far+22*u, outer, label)
    # A cota de recorte acompanha a mesa recortada, inclusive no caso inferior isolado.
    side = -1 if c.cope_bottom and not c.cope_top else 1
    yt = high+18*u if side == 1 else low-18*u
    yl = low-18*u if side == 1 else high+18*u
    if (c.cope_top or c.cope_bottom) and c.cope_length > 0:
        cut = c.cope_top if side == 1 else c.cope_bottom
        _span(ax, xb, xb+c.cope_length, side*(d-cut), side*d, yt,
              'L recorte = '+_mm(c.cope_length), u, side)
    else:
        _span(ax, lf, xb, h, d, yt, 'Folga g = '+_mm(c.gap), u, 1)
    _span(ax, start, stop, -side*h, -side*h, yl,
          'L tala = '+_mm(c.cover_length), u, -side)


def _plan(fig, c, rear, far):
    s, b = c.support, c.beam
    lf, xb = c.fin_length, c.fin_length+c.gap
    start = lf-2*c.edge_x
    tn, tw, tt = c.fin_t, b.tw, c.cover_t
    tm = max(tn, tw)
    face = tm/2+tt
    half = max(b.bf*.72, face+1.6*c.db, (far-rear)*.245)
    ax, u = _panel(fig, 444, 'PLANTA · CORTE NA LIGAÇÃO',
                   min(start, rear), far, half, (10, 10, 67, 49))
    # Projeção das mesas. No recorte de uma só mesa, a outra vai até a ponta.
    _rect(ax, rear, -half, s.bf, 2*half, '#f7f9fb', ls='--')
    _rect(ax, -s.tw, -half, s.tw, 2*half, STEEL)
    cut = xb+c.cope_length
    first = cut if c.cope_top and c.cope_bottom else xb
    for sign in (-1, 1):
        _line(ax, [first, far], [sign*b.bf/2]*2, PROJECTION, ls='--')
    for x in sorted({cut if c.cope_top else xb, cut if c.cope_bottom else xb}):
        _line(ax, [x, x], [-b.bf/2, b.bf/2], PROJECTION, lw=.8, ls='--', zorder=.8)
    if c.stiffener_t > 0 and rear+c.clearance < -s.tw:
        _rect(ax, rear+c.clearance, -c.stiffener_t/2, -s.tw-rear-c.clearance,
              c.stiffener_t, STIFF)
        w = c.weld_stiffener_column
        if w > 0:
            for sign in (-1, 1):
                y = sign*c.stiffener_t/2
                points = [(-s.tw, y), (-s.tw-w, y), (-s.tw, y+sign*w)]
                ax.add_patch(Polygon(points, facecolor=STIFF_WELD,
                                     edgecolor=STIFF_WELD, lw=.9))
    _rect(ax, 0, -tn/2, lf, tn, FIN)
    _rect(ax, xb, -tw/2, far-xb, tw, STEEL)
    for sign in (-1, 1):
        # Filetes em ambas as faces da chapa. As talas são só parafusadas.
        y = sign*tn/2
        ax.add_patch(Polygon([(0, y), (c.weld_web, y), (0, y+sign*c.weld_web)],
                             facecolor=WELD, edgecolor=WELD, lw=.9))
        _rect(ax, start, tm/2 if sign > 0 else -face, c.cover_length, tt, COVER)
        if c.shim_each > 0:
            x = start if tn < tw else xb
            y = min(tn, tw)/2 if sign > 0 else -tm/2
            _rect(ax, x, y, 2*c.edge_x, c.shim_each, '#ead1ad', hatch='////')
    # Cabeças e porcas esquemáticas, eixos coincidentes nas duas vistas.
    for x in (lf-c.edge_x, xb+c.edge_x):
        _rect(ax, x-c.db/2, -face, c.db, 2*face, '#8496a7')
        for y in (-face-.65*c.db, face):
            _rect(ax, x-.8*c.db, y, 1.6*c.db, .65*c.db, '#52687a')
        _line(ax, [x, x], [-face-c.db, face+c.db], lw=.65, ls='-.')
    mid = sum(ax.get_xlim())/2
    level = half+24*u
    _leader(ax, 'Grupo da chapa', (lf-c.edge_x, face+.65*c.db), (mid-76*u, level))
    _leader(ax, 'Grupo da viga', (xb+c.edge_x, face+.65*c.db), (mid+101*u, level))
    _span(ax, 0, lf, -half, -face, -half-19*u, 'L chapa = '+_mm(lf), u, -1)


def _legend(fig, c):
    def centered(x, y, text):
        fig.text(x/864, y/504, text, ha='center', va='center', color=INK, size=11)

    centered(215, 451, f'Principal {c.support.name}   ·   Apoiada {c.beam.name}')
    note = 'Mesas em projeção tracejada'
    if c.shim_each > 0:
        side = 'chapa' if c.fin_t < c.beam.tw else 'apoiada'
        note += f'   ·   2 calços de {_mm(c.shim_each)} na {side}'
    centered(649, 451, note)
    stiff = 'Sem enrijecedor oposto'
    if c.stiffener_t > 0:
        stiff = (f'Enrijecedor oposto · t = {_mm(c.stiffener_t)}'
                 f' · alívio = {_mm(c.corner_clip)} · w = {_mm(c.weld_stiffener_column)}')
    for x, color, label in (
        (20, FIN, f'Chapa central · t = {_mm(c.fin_t)}'),
        (204, COVER, f'2 talas · t = {_mm(c.cover_t)}'),
        (342, WELD, f'2 filetes da chapa · w = {_mm(c.weld_web)}'),
        (527, STIFF if c.stiffener_t > 0 else None, stiff),
    ):
        if color:
            fig.add_artist(Rectangle((x/864, 63/504), 13/864, 10/504, transform=fig.transFigure,
                                     facecolor=color, edgecolor=INK, lw=.65))
        fig.text((x+18)/864, 68/504, label, va='center', color=INK, size=11)
    bolt = next((name for name, diameter in DIAMETERS.items() if diameter == c.db),
                _mm(c.db))
    centered(432, 42, f'{2*c.n} parafusos Ø{bolt} · {c.n} por grupo    |    '
             f'Furo Ø{_mm(c.dh)}    |    p = {_mm(c.pitch)}    |    e = {_mm(c.edge_x)}'
             f'    |    eᵥ = {_mm(c.edge_v)}    |    Folga g = {_mm(c.gap)}')
    cope = ('Recortes · superior '+_mm(c.cope_top)+' · inferior '+_mm(c.cope_bottom)
            +' · raio '+_mm(c.cope_r) if c.cope_top or c.cope_bottom else 'Sem recortes')
    centered(432, 17, f'{cope}    |    Desnível dos topos = {_mm(c.offset)}'
             ' (positivo para baixo)    |    Cotas em mm')


def image_bytes(c, fmt='png'):
    """Retorna o desenho do projeto sem alterar as dimensões de entrada."""
    with plt.rc_context({'font.family': 'DejaVu Sans', 'font.size': 11, 'svg.fonttype': 'none'}):
        fig = plt.figure(figsize=(12, 7))
        try:
            rear = -(c.support.bf+c.support.tw)/2
            length = c.cope_length if c.cope_top or c.cope_bottom else 0
            far = c.fin_length+c.gap+max(2*c.edge_x+65, length+55, c.beam.d*.45)
            _elevation(fig, c, rear, far)
            _plan(fig, c, rear, far)
            for xs, ys in [([.022, .978], [436/504]*2), ([.022, .978], [86/504]*2),
                           ([.5, .5], [100/504, 485/504])]:
                fig.add_artist(Line2D(xs, ys, transform=fig.transFigure, color='#cbd3da', lw=.8))
            _legend(fig, c)
            out = BytesIO()
            fig.savefig(out, format=fmt, dpi=170, facecolor='white')
            return out.getvalue()
        finally:
            plt.close(fig)
