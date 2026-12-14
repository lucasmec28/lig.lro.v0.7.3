"""Mapas do contato unilateral da placa. Coordenadas e deslocamentos em mm."""

from io import BytesIO

import numpy as np
from matplotlib import patheffects as pe
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.patches import Polygon, Rectangle
from matplotlib.tri import Triangulation

_INK = "#15354b"
_DIM = "#455d70"
_ZERO = "#eff3f6"
_PRESSURE = ("#a3e0e9", "#44adcc", "#1474ac", "#083365")
_OPENING = ("#ffe6a5", "#ffb154", "#e36530", "#902544")


def _number(v):
    if v == 0:
        return "0"
    if abs(v) < 0.001 or abs(v) >= 10000:
        return f"{v:.2e}".replace(".", ",")
    return f"{v:.{4 if abs(v) < 0.1 else 3 if abs(v) < 1 else 2}f}".replace(".", ",")


def _mesh(coords, cells):
    # Quatro triângulos por quadrilátero, ligados ao centro isoparamétrico.
    # Uma triangulação livre preencheria os furos e cortaria os seus contornos.
    xy = np.vstack((coords, coords[cells].mean(axis=1)))
    middle = np.repeat(np.arange(len(coords), len(xy)), 4)
    faces = np.column_stack((cells.ravel(), np.roll(cells, -1, axis=1).ravel(), middle))
    return Triangulation(*xy.T, triangles=faces)


def _profile(ax, p):
    x, y, w = p.bf / 2, p.d / 2, p.tw / 2
    h = y - p.tf
    points = [
        (-x, y),
        (x, y),
        (x, h),
        (w, h),
        (w, -h),
        (x, -h),
        (x, -y),
        (-x, -y),
        (-x, -h),
        (-w, -h),
        (-w, h),
        (-x, h),
    ]
    edge = Polygon(points, closed=True, fc="none", ec=_INK, lw=1.1, zorder=4)
    edge.set_path_effects([pe.withStroke(linewidth=2.6, foreground="white")])
    ax.add_patch(edge)


def _axis(ax, b, p, anchors):
    x, y = b.width / 2, b.length / 2
    ax.set(xlim=(-x, x), ylim=(-y, y), aspect="equal", facecolor="white")
    for axis, half in ((ax.xaxis, x), (ax.yaxis, y)):
        ticks = [-half, 0, half]
        labels = [f"{a:g}".replace(".", ",").replace("-", "−") for a in ticks]
        axis.set_ticks(ticks, labels=labels)
    ax.tick_params(labelsize=10, colors=_DIM, length=3, pad=4)
    ax.set_xlabel("x (mm)", color=_DIM, size=10, labelpad=2)
    ax.set_ylabel("y (mm)", color=_DIM, size=10, labelpad=1)
    for spine in ax.spines.values():
        spine.set_color(_INK)
        spine.set_linewidth(0.8)
    ax.axhline(0, ls=(0, (4, 3)), c=_DIM, lw=0.6, alpha=0.6, zorder=3)
    ax.axvline(0, ls=(0, (4, 3)), c=_DIM, lw=0.6, alpha=0.6, zorder=3)
    _profile(ax, p)
    for i, (a, h) in enumerate(anchors, 1):
        # Deslocar a identificação apenas para hastes muito próximas entre si.
        crowded = abs(a) < 0.23 * max(x, y) or abs(h) < 0.17 * max(x, y)
        if crowded:
            tx, ty = np.sign(a) * 0.35 * x, np.sign(h) * 0.39 * y
        else:
            tx, ty = a, h
        ax.annotate(
            f"H{i}",
            xy=(a, h),
            xytext=(tx, ty),
            ha="center",
            va="center",
            fontsize=10,
            weight="bold",
            color=_INK,
            zorder=5,
            bbox=dict(boxstyle="round,pad=0.16", fc="white", ec=_INK, lw=0.85),
            arrowprops=dict(arrowstyle="->", color=_INK, lw=1.0) if crowded else None,
        )


def _scale(fig, mid, cmap, high, empty):
    if high <= 0:
        fig.text(mid, 0.179, empty, size=11, ha="center", va="center", color=_DIM)
        return
    bar = fig.add_axes((mid - 0.165, 0.201, 0.33, 0.019))
    bar.imshow(np.linspace(0.0, 1.0, 256)[None, :], aspect="auto", cmap=cmap)
    bar.set_axis_off()
    for t in (0.0, 0.5, 1.0):
        fig.text(
            mid + (t - 0.5) * 0.33,
            0.179,
            _number(high * t),
            color=_DIM,
            size=10.5,
            va="center",
            ha="center",
        )


def contact_map(case):
    """PNG com os dois campos e as trações da mesma malha de placa flexível."""
    b, p, flex = case["base"], case["profile"], case["flex"]
    field = flex["field"]
    coords = np.asarray(field["coords"], dtype=float)
    cells = np.asarray(field["cells"], dtype=int)
    disp = np.asarray(field["disp"], dtype=float)
    pressure = np.asarray(field["pressure"], dtype=float)
    mesh = _mesh(coords, cells)
    # Interpolar a grandeza com sinal antes de cortar na linha w = 0.
    # Assim a zona de abertura e a de compressão têm a mesma fronteira.
    qp = pressure + b.kc * np.minimum(0.0, disp)
    fig = Figure(figsize=(10, 6.25), facecolor="white")
    try:
        for mid, title, colors, values, empty in (
            (
                0.26,
                "Pressão no graute (MPa)",
                _PRESSURE,
                qp,
                "Sem compressão no graute",
            ),
            (0.75, "Levantamento (mm)", _OPENING, -disp, "Sem levantamento da placa"),
        ):
            fig.text(
                mid,
                0.953,
                title,
                ha="center",
                va="center",
                color=_INK,
                fontsize=13,
                weight="bold",
            )
            ax = fig.add_axes((mid - 0.172, 0.336, 0.344, 0.553))
            cmap = LinearSegmentedColormap.from_list("map", colors)
            high = float(np.maximum(0, values.max()))
            if high > 0:
                z = np.r_[values, values[cells].mean(axis=1)]
                cmap.set_under(_ZERO)
                ax.tricontourf(
                    mesh, z, levels=np.linspace(0, high, 81), cmap=cmap, extend="min"
                )
            else:
                ax.add_collection(
                    PolyCollection(
                        coords[cells],
                        facecolors=_ZERO,
                        edgecolors="none",
                        antialiaseds=False,
                    )
                )
            _axis(ax, b, p, field["anchors"])
            _scale(fig, mid, cmap, high, empty)
            if high > 0 and values.min() <= 0:
                label = "Cinza · pressão nula" if mid < 0.5 else "Cinza · abertura nula"
                fig.text(
                    mid, 0.910, label, color=_DIM, size=9.5, ha="center", va="center"
                )
        fig.add_artist(
            Rectangle(
                (0.025, 0.017),
                0.95,
                0.106,
                transform=fig.transFigure,
                facecolor=_ZERO,
                ec="none",
            )
        )
        fig.text(
            0.043,
            0.07,
            "Tração nas hastes",
            weight="bold",
            size=11.5,
            color=_INK,
            va="center",
        )
        for i, t in enumerate(flex["tensions"]):
            pos = 0.252 + 0.179 * i
            fig.text(
                pos, 0.07, f"H{i+1}", color=_INK, weight="bold", size=11, va="center"
            )
            fig.text(
                pos + 0.04,
                0.07,
                _number(t / 1000.0) + " kN",
                color=_DIM,
                va="center",
                size=11,
            )
        buf = BytesIO()
        fig.savefig(buf, format="png", dpi=175)
        return buf.getvalue()
    finally:
        fig.clear()


def draw_contact(ax, field, color):
    """A mesma fronteira de abertura dos mapas no desenho cotado e no SVG."""
    cells, w = field["cells"], field["disp"]
    if w.max() > 0:
        mesh = _mesh(field["coords"], cells)
        z = np.r_[w, w[cells].mean(axis=1)]
        ax.tricontourf(mesh, z, levels=[0, w.max()], colors=[color], zorder=1.1)
