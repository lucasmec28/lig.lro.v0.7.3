"""Elevação e planta da ligação. As cotas e o contorno usam as dimensões informadas."""

from io import BytesIO

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Polygon, Rectangle

from .display_precision import display_format
from .double_cover import fin_outline
from .drawing_annotations import dimension
from .models import DIAMETERS

INK = '#20354a'
GRAY = '#cbd3da'
FIN = '#e4a154'
COVER = '#72b7bd'
WELD = '#b23f36'
PIN = '#862a76'


def _mm(x):
    return display_format(x, 'g').replace('.', ',')


def _rect(ax, x, y, width, height, color=GRAY, **kw):
    ax.add_patch(Rectangle((x, y), width, height, facecolor=color,
                           edgecolor=INK, lw=.85, **kw))


def _line(ax, x, y, color=INK, lw=.8, **kw):
    ax.plot(x, y, color=color, lw=lw, **kw)


def _dim(ax, x1, y1, x2, y2, label, side=1):
    dimension(ax, (x1, y1), (x2, y2), label, fontsize=11,
              rotation=90 if x1 == x2 else 0, color=INK,
              short_side=side, pad=1.2, lw=.75)


def _leader(ax, label, target, position, color=INK):
    ax.annotate(label, xy=target, xytext=position, ha='center', va='center',
                fontsize=11, color=color, arrowprops={'arrowstyle': '-', 'lw': .8,
                'color': color, 'shrinkA': 3., 'shrinkB': 1.})


def _panel(fig, left, title, xmin, xmax, ymax, margins):
    """Keep reserved dimension lanes constant in print points at any scale."""
    width, height = 410, 369
    l, r, top, bottom = margins
    unit = max((xmax - xmin) / (width - l - r), 2 * ymax / (height - top - bottom))
    xm = (xmin + xmax) / 2 + (r - l) * unit / 2
    ym = (top - bottom) * unit / 2
    ax = fig.add_axes([left/864, 91/504, width/864, height/504])
    ax.axis('off')
    ax.set_xlim(xm-width*unit/2, xm+width*unit/2)
    ax.set_ylim(ym-height*unit/2, ym+height*unit/2)
    ax.set_aspect('equal')
    fig.text((left+width/2)/864, 481/504, title, ha='center', va='center',
             color=INK, size=13, weight='bold')
    return ax, unit


def _elevation(fig, c, rear, far):
    b, lf, xb = c.projection, c.fin_length, c.fin_length+c.gap
    t, H, h = c.stiffener_t, c.root_height, c.hp
    start, end = c.cover_start_x, c.cover_start_x+c.cover_length
    half = max(c.beam.d/2, H/2+t, h/2)
    ax, u = _panel(fig, 10, 'ELEVAÇÃO NA ALMA DA VIGA',
                   min(start, rear), far, half, (41, 61, 42, 53))
    # Two levels, with a front and rear stiffener at each level.
    vertical = half+9*u
    _rect(ax, rear, -vertical, c.support.bf, 2*vertical, '#f0f2f4')
    _rect(ax, -c.support.tw, -vertical, c.support.tw, 2*vertical, '#a3afb9')
    for z in (-H/2-t, H/2):
        _rect(ax, 0, z, b, t)
        _rect(ax, rear, z, b, t)
    ax.add_patch(Polygon(fin_outline(c), facecolor=FIN, edgecolor=INK, lw=1))
    _rect(ax, xb, -c.beam.d/2, far-xb, c.beam.d, '#f4f6f7')
    for z in (-c.beam.d/2, c.beam.d/2-c.beam.tf):
        _rect(ax, xb, z, far-xb, c.beam.tf)
    _rect(ax, start, -h/2, c.cover_length, h, COVER)
    rows = [(i-(c.n-1)/2)*c.pitch for i in range(c.n)]
    for x in (c.fin_group_x, xb+c.edge_x):
        for y in rows:
            ax.add_patch(Circle((x, y), c.dh/2, facecolor='white', edgecolor=INK, lw=.9))
            _line(ax, [x-c.dh*.18, x+c.dh*.18], [y, y], lw=.5)
            _line(ax, [x, x], [y-c.dh*.18, y+c.dh*.18], lw=.5)
    _line(ax, [0, 0], [-H/2+c.corner_clip, H/2-c.corner_clip], WELD, 2.5)
    for y in (-H/2, H/2):
        _line(ax, [c.corner_clip, b-c.corner_clip], [y, y], WELD, 2.5)
    for x in (lf, xb):
        _line(ax, [x, x], [-h/2, h/2], ls='--', lw=.7)
    extension = f'u = {_mm(c.extension)}' if c.extension else 'u = 0 (rente)'
    _leader(ax, extension+'   ·   g = '+_mm(c.gap), (c.pin_x, h/2),
            (sum(ax.get_xlim())/2, half+27*u))
    # The height, bolt pitch and cover length use separate exterior lanes.
    for sign in (-1, 1):
        _line(ax, [rear, rear-21*u], [sign*H/2]*2, lw=.5)
        _line(ax, [end, far+44*u], [sign*h/2]*2, lw=.5)
        _line(ax, [xb+c.edge_x+c.dh/2, far+24*u], [sign*rows[-1]]*2, lw=.5)
    _dim(ax, rear-19*u, -H/2, rear-19*u, H/2, 'H = '+_mm(H))
    _dim(ax, far+42*u, -h/2, far+42*u, h/2, 'h = '+_mm(h), -1)
    label = f'{c.n-1} × {_mm(c.pitch)}' if c.n > 2 else 'p = '+_mm(c.pitch)
    _dim(ax, far+22*u, rows[0], far+22*u, rows[-1], label, 1)
    base = -vertical-18*u
    for x in (start, end):
        _line(ax, [x, x], [-h/2, base-2*u], lw=.55)
    _dim(ax, start, base, end, base, 'L tala = '+_mm(c.cover_length), -1)


def _plan(fig, c, rear, far):
    b, lf, xb = c.projection, c.fin_length, c.fin_length+c.gap
    d, tf = c.support.d, c.support.tf
    tn, tw, tt = c.fin_t, c.beam.tw, c.cover_t
    tm = max(tn, tw)
    yface = tm/2+tt
    half = max(d/2, c.beam.bf/2, yface+c.db)
    start = c.cover_start_x
    ax, u = _panel(fig, 444, 'PLANTA NO EIXO DA LIGAÇÃO', min(start, rear), far, half,
                   (10, 10, 45, 40))
    for y in (-d/2, d/2-tf):
        _rect(ax, rear, y, c.support.bf, tf)
    _rect(ax, -c.support.tw, -d/2+tf, c.support.tw, d-2*tf)
    for x0, x1 in ((0, b), (rear, -c.support.tw)):
        cc = c.corner_clip
        yl, yu = -d/2+tf, d/2-tf
        points = [(x0+cc, yl), (x1-cc, yl), (x1, yl+cc), (x1, yu-cc),
                  (x1-cc, yu), (x0+cc, yu), (x0, yu-cc), (x0, yl+cc)]
        ax.add_patch(Polygon(points, fill=False, edgecolor='#81919f', ls='--', lw=.9))
    _rect(ax, 0, -tn/2, lf, tn, FIN)
    _rect(ax, xb, -tw/2, far-xb, tw, '#a3afb9')
    for y in (-c.beam.bf/2, c.beam.bf/2):
        _line(ax, [xb, far], [y, y], '#8e9aa5', ls='--')
    for sign in (-1, 1):
        y = tm/2 if sign > 0 else -yface
        _rect(ax, start, y, c.cover_length, tt, COVER)
        if c.shim_each:
            xx, thin = (start, tn) if c.shim_side == 'nervura' else (xb, tw)
            sy = thin/2 if sign > 0 else -tm/2
            _rect(ax, xx, sy, 2*c.edge_x, c.shim_each, '#ead1ad', hatch='////')
    # Bolt, head and nut are schematic. The axes coincide with the elevation.
    for x in (c.fin_group_x, xb+c.edge_x):
        _rect(ax, x-c.db/2, -yface, c.db, 2*yface, '#8496a7')
        for y in (-yface-.65*c.db, yface):
            _rect(ax, x-.8*c.db, y, 1.6*c.db, .65*c.db, '#52687a')
        _line(ax, [x, x], [-yface-c.db, yface+c.db], lw=.65, ls='-.')
    _line(ax, [0, 0], [-tn/2-2, tn/2+2], WELD, 2.5)
    ax.plot([c.pin_x], [0], marker='+', color=PIN, ms=9, mew=1.8, zorder=5)
    # Ordered labels outside both profiles prevent intersecting leaders.
    xmid = sum(ax.get_xlim())/2
    suffix = ' (interno)' if c.fin_group_x < b else ' (transição)' if c.internal_fin_perforation else ''
    _leader(ax, 'Grupo da nervura'+suffix, (c.fin_group_x, yface+.65*c.db),
            (xmid-85*u, half+24*u))
    _leader(ax, 'Grupo da viga', (xb+c.edge_x, yface+.65*c.db), (xmid+103*u, half+24*u))
    _leader(ax, 'Rótula nominal em g/2', (c.pin_x, 0), (c.pin_x, -half-24*u), PIN)


def _legend(fig, c):
    for x, color, label in (
        (20, FIN, f'Nervura soldada · t = {_mm(c.fin_t)}'),
        (238, COVER, f'2 talas parafusadas · t = {_mm(c.cover_t)}'),
        (485, GRAY, f'4 horizontais · t = {_mm(c.stiffener_t)}'),
        (689, WELD, 'Soldas da nervura'),
    ):
        fig.add_artist(Rectangle((x/864, 63/504), 13/864, 10/504, transform=fig.transFigure,
                                 facecolor=color, edgecolor=INK, lw=.65))
        fig.text((x+18)/864, 68/504, label, va='center', color=INK, size=11)
    bolt = next((name for name, diameter in DIAMETERS.items() if diameter == c.db),
                _mm(c.db))
    fig.text(.5, 42/504,
             f'{2*c.n} parafusos Ø{bolt} · {c.n} por grupo     |     Furo Ø{_mm(c.dh)}     |     '
             f'p = {_mm(c.pitch)}     |     e = {_mm(c.edge_x)}     |     eᵥ = {_mm(c.edge_v)}'
             f'     |     Alívio c = {_mm(c.corner_clip)}',
             ha='center', va='center', color=INK, size=11)
    shims = (f'2 calços de {_mm(c.shim_each)} no lado da {c.shim_side}'
             if c.shim_each else 'Ajuste sem calços')
    fig.text(.5, 17/504, f'{shims}     |     Afastamento viga–coluna u + g = '
             f'{_mm(c.beam_column_gap)}     |     Cotas em mm', ha='center', va='center',
             size=11, color=INK)


def image_bytes(c, fmt='png'):
    with plt.rc_context({'font.family': 'DejaVu Sans', 'font.size': 11, 'svg.fonttype': 'none'}):
        fig = plt.figure(figsize=(12, 7))
        try:
            rear = -c.support.tw-c.projection
            xb = c.fin_length+c.gap
            far = xb+max(2*c.edge_x+70, c.beam.d*.5)
            _elevation(fig, c, rear, far)
            _plan(fig, c, rear, far)
            for xs, ys in [([.022, .978], [462/504]*2), ([.022, .978], [86/504]*2),
                           ([.5, .5], [100/504, 450/504])]:
                fig.add_artist(Line2D(xs, ys, transform=fig.transFigure, color='#cbd3da', lw=.8))
            _legend(fig, c)
            out = BytesIO()
            fig.savefig(out, format=fmt, dpi=170, facecolor='white')
            return out.getvalue()
        finally:
            plt.close(fig)
